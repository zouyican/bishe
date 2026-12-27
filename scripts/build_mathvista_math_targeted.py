"""Build a deduplicated MathVista math-targeted testmini evaluation set.

This preparation script does not call a model. It selects multiple-choice
items from locally archived official metadata and extracts the matching image
files from an official, commit-pinned GitHub source archive.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image

from vme.importers import MATHVISTA_SOURCE, _answer_index
from vme.schema import load_dataset
from vme.storage import file_hash, write_json

IMAGE_REPOSITORY = "https://github.com/mathvista/data"
IMAGE_API = "https://api.github.com/repos/mathvista/data"
IMAGE_COMMIT = "515b5a806227ff193c59bafd1b0bd17276d0a7db"
LICENSE_NOTE = (
    "MathVista testmini is documented for model development/validation and "
    "limited-resource evaluation. Dataset README states evaluation/test use "
    "is allowed and training use is prohibited. Questions/images retain their "
    "original authors' rights. Preserve per-item source metadata and do not "
    "redistribute source images without checking the relevant source terms."
)


def normalized_question_key(row: dict) -> tuple[str, tuple[str, ...]]:
    return (" ".join(str(row.get("question", "")).split()),
            tuple(str(x).strip() for x in (row.get("choices") or [])))


def select_items(metadata: dict) -> tuple[list[dict], list[dict], list[dict]]:
    all_candidates = [dict(row, pid=str(row.get("pid", key)))
                      for key, row in metadata.items()
                      if row.get("question_type") == "multi_choice"
                      and row.get("choices") and row.get("image")
                      and row.get("metadata", {}).get("category") == "math-targeted-vqa"]
    candidates, data_exclusions = [], []
    for row in all_candidates:
        reasons = []
        normalized_choices = [str(choice).strip() for choice in row.get("choices", [])]
        if len(set(normalized_choices)) != len(normalized_choices):
            reasons.append("Choice strings are not unique.")
        try:
            _answer_index(row["answer"], row["choices"])
        except (KeyError, ValueError):
            reasons.append("Official answer does not uniquely match one choice string under the exact-content mapping rule.")
        if reasons:
            data_exclusions.append({
                "pid": row["pid"],
                "reasons": reasons,
            })
        else:
            candidates.append(row)
    clusters: dict[tuple, list[dict]] = collections.defaultdict(list)
    for row in candidates:
        clusters[normalized_question_key(row)].append(row)
    selected, duplicate_clusters = [], []
    for rows in clusters.values():
        rows.sort(key=lambda r: int(r["pid"]))
        selected.append(rows[0])
        if len(rows) > 1:
            duplicate_clusters.append({
                "question_choice_duplicate_group": [r["pid"] for r in rows],
                "kept_pid": rows[0]["pid"],
                "excluded_pids": [r["pid"] for r in rows[1:]],
                "rule": "Keep the numerically smallest PID. This rule does not use model outputs or correctness.",
            })
    selected.sort(key=lambda r: int(r["pid"]))
    duplicate_clusters.sort(key=lambda x: int(x["kept_pid"]))
    return selected, duplicate_clusters, data_exclusions


def fetch_tree() -> dict[str, dict]:
    ca_file = os.environ.get("SSL_CERT_FILE")
    if not ca_file or not Path(ca_file).is_file():
        raise RuntimeError("A valid SSL_CERT_FILE is required for verified TLS access to GitHub API")
    response = requests.get(
        f"{IMAGE_API}/git/trees/{IMAGE_COMMIT}?recursive=1",
        verify=ca_file, timeout=(15, 90))
    response.raise_for_status()
    payload = response.json()
    if payload.get("truncated"):
        raise RuntimeError("GitHub tree response was truncated")
    return {entry["path"]: entry for entry in payload["tree"]}


def write_review_template(dataset_dir: Path) -> Path:
    fields = [
        "item_id", "source_component", "image_context", "reviewer_id",
        "question_explicit_conditions", "image_visual_information",
        "mathematical_reasoning_or_calculation", "solvable_from_text_without_image",
        "image_required_judgement", "answer_uniqueness", "known_erratum_or_data_issue",
        "uncertainty_or_alternative_interpretation", "evidence_reference", "reviewed_at",
    ]
    items = [json.loads(line) for line in (dataset_dir / "items.jsonl").read_text(encoding="utf-8").splitlines()]
    target = dataset_dir / "image-necessity-review.csv"
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in items:
            metadata = item["provenance"].get("source_metadata", {})
            writer.writerow({
                "item_id": item["id"],
                "source_component": metadata.get("source", "unknown"),
                "image_context": metadata.get("context", "unknown"),
            })
    return target


def build(metadata_path: Path, archive_path: Path, out: Path) -> dict:
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Output directory is not empty: {out}")
    raw = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata = raw if isinstance(raw, dict) else {str(r["pid"]): r for r in raw}
    candidates, duplicate_clusters, data_exclusions = select_items(metadata)
    if len(candidates) < 250:
        raise ValueError(f"Unexpectedly small candidate set: {len(candidates)}")

    tree = fetch_tree()
    archive_sha256 = file_hash(archive_path)
    out.mkdir(parents=True, exist_ok=True)
    images_dir = out / "images"
    images_dir.mkdir()
    dataset_rows = []
    source_counts = collections.Counter()
    context_counts = collections.Counter()

    with zipfile.ZipFile(archive_path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"Archive CRC check failed at {bad_member}")
        members = archive.namelist()
        for row in candidates:
            relative = Path(row["image"]).as_posix()
            entry = tree.get(relative)
            if not entry or entry.get("type") != "blob":
                raise ValueError(f"Pinned Git tree is missing image {relative}")
            suffix = "/" + relative
            matches = [name for name in members if name.endswith(suffix)]
            if len(matches) != 1:
                raise ValueError(f"Expected one archive member for {relative}, found {len(matches)}")
            image_bytes = archive.read(matches[0])
            if entry.get("size") != len(image_bytes):
                raise ValueError(f"Image size does not match pinned Git tree for {relative}")
            git_blob = hashlib.sha1(b"blob " + str(len(image_bytes)).encode() + b"\0" + image_bytes).hexdigest()
            if git_blob != entry["sha"]:
                raise ValueError(f"Git blob SHA mismatch for {relative}")
            with Image.open(io.BytesIO(image_bytes)) as image:
                image.verify()
            target = images_dir / Path(relative).name
            target.write_bytes(image_bytes)

            source = row.get("metadata", {}).get("source", "unknown")
            context = row.get("metadata", {}).get("context", "unknown")
            source_counts[source] += 1
            context_counts[context] += 1
            dataset_rows.append({
                "id": f"mathvista-{row['pid']}",
                "dataset": "MathVista",
                "question": row["question"],
                "choices": list(map(str, row["choices"])),
                "answer": _answer_index(row["answer"], row["choices"]),
                "image": f"images/{target.name}",
                "topic": "unknown",
                "difficulty": "unknown",
                "image_required": None,
                "provenance": {
                    "type": "public_dataset",
                    "source": MATHVISTA_SOURCE,
                    "source_id": row["pid"],
                    "split": "testmini",
                    "source_metadata": row.get("metadata", {}),
                    "metadata_sha256": file_hash(metadata_path),
                    "image_repository": IMAGE_REPOSITORY,
                    "image_repository_commit": IMAGE_COMMIT,
                    "image_git_blob_sha": git_blob,
                    "image_sha256": hashlib.sha256(image_bytes).hexdigest(),
                },
            })

    items_path = out / "items.jsonl"
    items_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in dataset_rows),
                          encoding="utf-8")
    load_dataset(items_path)
    review_template_path = write_review_template(out)
    summary = {
        "dataset": "MathVista",
        "split": "testmini",
        "purpose": "candidate evaluation data; not a hidden test set or official leaderboard submission",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "selection_rule": (
            "Include all metadata rows marked math-targeted-vqa with multi_choice, non-empty choices, and image. "
            "Deduplicate exact normalized question plus exact choices, retaining the numerically smallest PID. "
            "No model outputs or correctness were used."
        ),
        "candidate_items_before_dedup": 301,
        "items_excluded_for_answer_or_choice_integrity": data_exclusions,
        "items_after_dedup": len(dataset_rows),
        "duplicate_question_choice_clusters": duplicate_clusters,
        "source_counts": dict(sorted(source_counts.items())),
        "context_counts": dict(sorted(context_counts.items())),
        "metadata_path": str(metadata_path.resolve()),
        "metadata_sha256": file_hash(metadata_path),
        "image_repository": IMAGE_REPOSITORY,
        "image_repository_commit": IMAGE_COMMIT,
        "official_source_archive": f"https://codeload.github.com/mathvista/data/zip/{IMAGE_COMMIT}",
        "source_archive_sha256": archive_sha256,
        "source_archive_bytes": archive_path.stat().st_size,
        "items_sha256": file_hash(items_path),
        "image_necessity_review_template_sha256": file_hash(review_template_path),
        "selected_ids": [r["provenance"]["source_id"] for r in dataset_rows],
        "known_issue_950_retained": any(r["provenance"]["source_id"] == "950" for r in dataset_rows),
        "image_required_labels_filled": 0,
        "license_note": LICENSE_NOTE,
        "model_calls": 0,
    }
    write_json(out / "provenance.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.metadata, args.archive, args.out)
    print(json.dumps({k: result[k] for k in (
        "candidate_items_before_dedup", "items_after_dedup", "source_counts", "context_counts",
        "items_sha256", "source_archive_sha256", "model_calls")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
