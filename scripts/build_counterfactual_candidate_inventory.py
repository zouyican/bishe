"""Build an offline inventory for the provisional MathVista counterfactual candidates.

This script only reads the frozen candidate data and the hand-reviewed candidate
configuration. It does not modify images, call a model API, or change experiment
results.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/mathvista-math-targeted-293-v1/items.jsonl"
CONFIG = ROOT / "configs/mathvista-counterfactual-candidates-v1.json"
OUT = ROOT / "artifacts/mathvista-counterfactual-candidates-v1.csv"


def main() -> None:
    items = {
        row["id"]: row
        for row in (json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines())
        if row["id"] != "mathvista-704"
    }
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    rows = {}
    for scheme_key, scheme in (
        ("scheme_one_no_option", config["scheme_one_no_option"]),
        ("scheme_two_answer_follows_image", config["scheme_two_answer_follows_image"]),
    ):
        for candidate_type, ids in scheme["candidate_types"].items():
            for item_id in ids:
                if item_id not in items:
                    raise ValueError(f"candidate is outside the 292-item scope: {item_id}")
                key = (scheme_key, candidate_type, item_id)
                rows[key] = (scheme_key, candidate_type, item_id)

    fields = [
        "scheme",
        "candidate_type",
        "item_id",
        "source",
        "context",
        "question",
        "choices",
        "reference_choice_index",
        "image",
        "image_sha256",
        "status",
    ]
    with OUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for scheme, candidate_type, item_id in sorted(rows.values()):
            item = items[item_id]
            meta = item["provenance"]["source_metadata"]
            writer.writerow(
                {
                    "scheme": scheme,
                    "candidate_type": candidate_type,
                    "item_id": item_id,
                    "source": meta["source"],
                    "context": meta["context"],
                    "question": item["question"],
                    "choices": json.dumps(item["choices"], ensure_ascii=False),
                    "reference_choice_index": item["answer"],
                    "image": item["image"],
                    "image_sha256": item["provenance"]["image_sha256"],
                    "status": "provisional; requires mathematical and visual review",
                }
            )
    print(f"wrote {len(rows)} candidate-scheme rows to {OUT}")


if __name__ == "__main__":
    main()
