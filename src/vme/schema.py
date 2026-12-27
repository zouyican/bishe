from __future__ import annotations

from pathlib import Path
from .storage import read_jsonl

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
REQUIRED = ("id", "dataset", "question", "choices", "answer", "image")


def validate_item(item: dict, root: Path, label: str):
    for key in REQUIRED:
        if key not in item:
            raise ValueError(f"{label}: missing {key}")
    if not isinstance(item["id"], str) or not item["id"].strip():
        raise ValueError(f"{label}: id must be a nonempty string")
    for key in ("dataset", "question", "image"):
        if not isinstance(item[key], str) or not item[key].strip():
            raise ValueError(f"{label}: {key} must be a nonempty string")
    choices = item["choices"]
    if not isinstance(choices, list) or not 2 <= len(choices) <= 26:
        raise ValueError(f"{label}: require 2..26 choices")
    if any(not isinstance(v, str) or not v.strip() for v in choices):
        raise ValueError(f"{label}: choices must be nonempty strings")
    if len(set(v.strip() for v in choices)) != len(choices):
        raise ValueError(f"{label}: duplicate choice text")
    if type(item["answer"]) is not int or not 0 <= item["answer"] < len(choices):
        raise ValueError(f"{label}: answer must be a zero-based choice index")
    if not (root / item["image"]).is_file():
        raise ValueError(f"{label}: image file not found: {item['image']}")
    if item.get("difficulty") not in (None, "unknown", "easy", "medium", "hard"):
        raise ValueError(f"{label}: unsupported difficulty")
    if item.get("image_required") not in (True, False, None):
        raise ValueError(f"{label}: image_required must be true/false/null")


def load_dataset(path: Path) -> list[dict]:
    items = read_jsonl(path)
    if not items:
        raise ValueError("Dataset is empty")
    seen = set()
    for item in items:
        validate_item(item, path.parent, str(item.get("id", "?")))
        if item["id"] in seen:
            raise ValueError(f"Duplicate item id: {item['id']}")
        seen.add(item["id"])
        cf = item.get("counterfactual")
        if cf is not None:
            if not isinstance(cf, dict):
                raise ValueError("counterfactual must be an object")
            merged = {**item, **cf}
            validate_item(merged, path.parent, item["id"] + "/counterfactual")
            verification = cf.get("verification", {})
            if verification.get("status") != "verified" or not verification.get("method"):
                raise ValueError(f"{item['id']}: counterfactual lacks verification status/method")
            if not verification.get("evidence"):
                raise ValueError(f"{item['id']}: counterfactual lacks verification evidence")
            old, new = item["choices"][item["answer"]], merged["choices"][merged["answer"]]
            if old.strip() == new.strip():
                raise ValueError(f"{item['id']}: counterfactual must change the answer content")
            if old not in merged["choices"]:
                raise ValueError(f"{item['id']}: retain old answer among counterfactual choices")
    return items

