"""Create a provenance-linked MathVista subset excluding specified item IDs."""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from vme.schema import load_dataset
from vme.storage import file_hash, write_json


def build(source: Path, out: Path, excluded: set[str], reason: str,
          include_ids: list[str] | None = None) -> dict:
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Output directory is not empty: {out}")
    source_items = load_dataset(source)
    ids = {x["id"] for x in source_items}
    unknown = excluded - ids
    if unknown:
        raise ValueError(f"Unknown excluded IDs: {sorted(unknown)}")
    if include_ids is None:
        kept = [x for x in source_items if x["id"] not in excluded]
    else:
        include = set(include_ids)
        if len(include) != len(include_ids) or not include <= ids:
            raise ValueError("Include list must contain unique IDs from the source dataset")
        kept = [x for uid in include_ids if uid not in excluded
                for x in source_items if x["id"] == uid]
    out.mkdir(parents=True)
    (out/"images").mkdir()
    for item in kept:
        image = Path(item["image"])
        src = source.parent/image
        dst = out/image
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    items_path = out/"items.jsonl"
    items_path.write_text("".join(json.dumps(x, ensure_ascii=False)+"\n" for x in kept), encoding="utf-8")
    load_dataset(items_path)
    manifest = {
        "dataset": "MathVista",
        "purpose": "paired model-comparison subset derived from the fixed 293-item candidate set",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "parent_items_path": str(source.resolve()),
        "parent_items_sha256": file_hash(source),
        "excluded_ids": sorted(excluded),
        "included_parent_ids": include_ids,
        "exclusion_reason": reason,
        "selection_rule": "Retain parent item order and all fields for every non-excluded item.",
        "n_items": len(kept),
        "selected_ids": [x["id"] for x in kept],
        "items_sha256": file_hash(items_path),
        "images_sha256": {x["id"]: file_hash(out/x["image"]) for x in kept},
        "model_calls": 0,
    }
    write_json(out/"provenance.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--exclude", nargs="+", required=True)
    parser.add_argument("--include-from-manifest", type=Path)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    include_ids = None
    if args.include_from_manifest:
        include_ids = json.loads(args.include_from_manifest.read_text(encoding="utf-8"))["selected_ids"]
    result = build(args.source, args.out, set(args.exclude), args.reason, include_ids)
    print(json.dumps({k: result[k] for k in ("n_items", "excluded_ids", "items_sha256", "model_calls")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
