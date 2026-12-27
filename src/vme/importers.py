from __future__ import annotations

import json
import shutil
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image

from .schema import load_dataset
from .storage import fingerprint, read_json, write_json

MATHVISTA_SOURCE = "https://huggingface.co/datasets/AI4Math/MathVista"


def _answer_index(answer, choices):
    matches = [i for i, c in enumerate(choices) if str(answer).strip() == str(c).strip()]
    if len(matches) != 1:
        raise ValueError("Cannot uniquely map reference answer to choice content")
    return matches[0]


def _write_import(out: Path, items: list[dict], provenance: dict):
    if not items:
        raise ValueError("No usable multiple-choice image questions found")
    out.mkdir(parents=True, exist_ok=True)
    path = out/"items.jsonl"
    path.write_text("".join(json.dumps(x, ensure_ascii=False)+"\n" for x in items), encoding="utf-8")
    load_dataset(path)
    write_json(out/"provenance.json", provenance)
    return path


def import_mathvista(metadata: Path, images: Path, out: Path, limit=100):
    if out.exists() and any(out.iterdir()):
        raise ValueError("Import output must be empty")
    if limit <= 0:
        raise ValueError("limit must be positive")
    raw = read_json(metadata)
    if isinstance(raw, dict):
        records = [(str(k), v) for k,v in raw.items()]
    elif isinstance(raw, list):
        records = [(str(x.get("pid", i)),x) for i,x in enumerate(raw)]
    else:
        raise ValueError("Expected MathVista JSON object or array")
    items, skipped = [], []
    for key, row in records:
        if len(items) >= limit:
            break
        choices = row.get("choices")
        if row.get("question_type") not in (None, "multi_choice") or not choices:
            skipped.append({"id": key, "reason": "not_multiple_choice"})
            continue
        try:
            image_value = row.get("image")
            if not isinstance(image_value, str):
                raise ValueError("image must be a relative local filename")
            image_path = (images/image_value).resolve()
            if not image_path.is_relative_to(images.resolve()):
                raise ValueError("image must stay within image root")
            answer = _answer_index(row["answer"], choices)
            relative = "images/"+fingerprint(key)[:16]+".png"
            (out/"images").mkdir(parents=True, exist_ok=True)
            with Image.open(image_path) as im:
                im.save(out/relative, format="PNG")
            meta = row.get("metadata") or {}
            items.append({"id": "mathvista-"+key, "dataset": "MathVista", "image": relative,
                "question": row["question"], "choices": list(map(str, choices)), "answer": answer,
                "topic": meta.get("category") or row.get("task") or "unknown",
                "difficulty": "unknown", "image_required": None,
                "provenance": {"type": "public_dataset", "source": MATHVISTA_SOURCE,
                    "source_id": key, "source_metadata": meta, "importer": "mathvista_local_v1"}})
        except (KeyError, ValueError, OSError) as exc:
            skipped.append({"id": key, "reason": str(exc)})
    return _write_import(out, items, {"source": MATHVISTA_SOURCE, "metadata": str(metadata.resolve()),
        "selection": "first usable multiple-choice records up to limit; convenience subset",
        "n_imported": len(items), "skipped": skipped,
        "license": "Consult original dataset card and constituent datasets before redistribution."})


def download_mathvista(out: Path, limit=20, split="testmini", max_scan=200):
    """Optional small subset via official HF dataset-viewer API, without downloading all images."""
    if out.exists() and any(out.iterdir()):
        raise ValueError("Download output must be empty")
    if not 1 <= limit <= 200 or not 1 <= max_scan <= 1000:
        raise ValueError("Demo download limit is 1..200, scan limit 1..1000")
    if split not in ("testmini", "test"):
        raise ValueError("split must be testmini or test")
    session = requests.Session()
    token = __import__("os").environ.get("HF_TOKEN")
    headers = {"Authorization": "Bearer "+token} if token else {}
    items, skipped = [], []
    offset = 0
    try:
        while len(items) < limit and offset < max_scan:
            r = session.get("https://datasets-server.huggingface.co/rows", params={
                "dataset": "AI4Math/MathVista", "config": "default", "split": split,
                "offset": offset, "length": min(50, max_scan-offset)}, headers=headers, timeout=(15,60))
            r.raise_for_status()
            payload = r.json()
            rows = payload.get("rows", [])
            if not rows: break
            for envelope in rows:
                row = envelope["row"]
                if len(items) >= limit: break
                choices = row.get("choices")
                key = str(row.get("pid", envelope.get("row_idx")))
                if not choices or row.get("question_type") not in (None, "multi_choice"):
                    skipped.append({"id": key, "reason": "not_multiple_choice"})
                    continue
                decoded = row.get("decoded_image") or row.get("image")
                src = decoded.get("src") if isinstance(decoded, dict) else None
                if not isinstance(src, str) or urlparse(src).scheme != "https":
                    raise ValueError("Dataset-viewer image schema changed. Use local MathVista import.")
                answer = _answer_index(row["answer"], choices)
                # Never forward HF credentials to image/CDN hosts.
                image_r = session.get(src, timeout=(15,60))
                image_r.raise_for_status()
                if len(image_r.content) > 20_000_000:
                    raise ValueError("Image unexpectedly exceeds 20 MB")
                import io
                relative = "images/"+fingerprint(key)[:16]+".png"
                (out/"images").mkdir(parents=True, exist_ok=True)
                with Image.open(io.BytesIO(image_r.content)) as im:
                    im.save(out/relative, format="PNG")
                meta = row.get("metadata") or {}
                items.append({"id": "mathvista-"+key, "dataset": "MathVista", "image": relative,
                    "question": row["question"], "choices": list(map(str, choices)), "answer": answer,
                    "topic": meta.get("category") or row.get("task") or "unknown",
                    "difficulty": "unknown", "image_required": None,
                    "provenance": {"type": "public_dataset", "source": MATHVISTA_SOURCE,
                                   "source_id": key, "split": split, "source_metadata": meta}})
            offset += len(rows)
            if offset >= payload.get("num_rows_total", offset+1): break
    except requests.exceptions.RequestException as exc:
        raise ValueError(f"Public download unavailable ({type(exc).__name__}). TLS verification remains enabled. Use import-mathvista with local official files; see docs/DATA.md. Partial image files may remain; retry in a new output directory.") from None
    return _write_import(out, items, {"source": MATHVISTA_SOURCE, "split": split,
        "selection": "first usable multiple-choice records in viewer order; convenience subset",
        "scanned_rows": offset, "n_imported": len(items), "skipped": skipped,
        "license": "Consult official dataset card and constituent licenses before redistribution."})


def import_canonical(source: Path, out: Path):
    """Portable local import for any benchmark already normalized to the documented schema."""
    if out.exists() and any(out.iterdir()):
        raise ValueError("Import output must be empty")
    items = load_dataset(source)
    copied = []
    for original in items:
        item = json.loads(json.dumps(original))
        for condition, obj in [("original", item), ("counterfactual", item.get("counterfactual"))]:
            if obj is None: continue
            src = (source.parent/obj["image"]).resolve()
            dest = "images/"+fingerprint([item["id"],condition])[:20]+src.suffix.lower()
            (out/"images").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out/dest)
            obj["image"] = dest
        copied.append(item)
    return _write_import(out, copied, {"source": str(source.resolve()), "n_imported": len(copied)})

