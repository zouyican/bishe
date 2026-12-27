"""Small provenance-preserving sample from the official MathVista GitHub image repository."""
from __future__ import annotations

import base64
import io
import json
import random
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image

from .importers import MATHVISTA_SOURCE, _answer_index
from .schema import load_dataset
from .storage import file_hash, read_json, write_json

OFFICIAL_IMAGES = "https://api.github.com/repos/mathvista/data"
STRATA = {"FunctionQA":8,"GeoQA+":4,"Geometry3K":4,"UniGeo":4}


def select_public_items(metadata: dict, seed: int = 2027):
    rng = random.Random(seed)
    selected = []
    for source,n in STRATA.items():
        candidates = [dict(row,pid=str(row.get("pid",pid))) for pid,row in metadata.items()
                      if row.get("question_type")=="multi_choice" and row.get("choices")
                      and row.get("metadata",{}).get("source")==source
                      and row.get("metadata",{}).get("split")=="testmini"
                      and row.get("metadata",{}).get("context") in ("function plot","geometry diagram")]
        candidates.sort(key=lambda r:r["pid"])
        rng.shuffle(candidates)
        if len(candidates)<n:
            raise ValueError(f"Not enough eligible {source} items: {len(candidates)} < {n}")
        selected.extend(candidates[:n])
    return selected


def _official_json(session, url):
    try:
        response = session.get(url,timeout=(15,45))
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise ValueError(f"Official GitHub download failed ({type(exc).__name__}); no TLS bypass or substitute source was used.") from None


def download_public_pilot(metadata_path: Path, out: Path, seed=2027):
    if out.exists() and any(out.iterdir()):
        raise ValueError("Public pilot output must be empty")
    metadata = read_json(metadata_path)
    selected = select_public_items(metadata,seed)
    session = requests.Session()
    # This repository is linked directly by the official MathVista visualizer.
    commit = _official_json(session,OFFICIAL_IMAGES+"/git/ref/heads/main")["object"]["sha"]
    provenance = {
        "dataset":"MathVista","split":"testmini","source":MATHVISTA_SOURCE,
        "metadata_path":str(metadata_path.resolve()),"metadata_sha256":file_hash(metadata_path),
        "image_repository":"https://github.com/mathvista/data","image_commit":commit,
        "repository_link_evidence":"https://mathvista.github.io/visualizer/explore.js",
        "selection":"Seeded stratified pilot: FunctionQA=8, GeoQA+=4, Geometry3K=4, UniGeo=4. Selected before model outputs; no score-based filtering.",
        "seed":seed,"selected_ids":[r["pid"] for r in selected],"strata":STRATA,
        "retrieved_at":datetime.now(timezone.utc).isoformat(),
        "license":"New contributions: CC BY-SA 4.0; source questions/images retain original rights; test-only use, no training. Preserve source metadata. Consult saved official README and LICENSE.",
        "warning":"One benchmark with multiple component sources, not four independent benchmarks. Small selected mathematics subset, not an official full-benchmark score.",
        "image_files":[]}
    (out/"images").mkdir(parents=True,exist_ok=True)
    write_json(out/"selection.json",provenance)
    items=[]
    for row in selected:
        relative=Path(row["image"])
        if relative.is_absolute() or ".." in relative.parts or relative.parts[0]!="images":
            raise ValueError("Unexpected image path in public metadata")
        url=OFFICIAL_IMAGES+"/contents/"+relative.as_posix()+"?ref="+commit
        obj=_official_json(session,url)
        if obj.get("encoding")!="base64" or not obj.get("content"):
            raise ValueError("GitHub Contents image missing base64 content; partial download retained")
        raw=base64.b64decode(obj["content"])
        with Image.open(io.BytesIO(raw)) as im:
            im.verify()
        target=out/relative
        target.write_bytes(raw)
        meta=row["metadata"]
        # Preserve the official contextual category, not a guessed difficulty.
        topic="function" if meta["context"]=="function plot" else "geometry"
        items.append({
            "id":"mathvista-"+row["pid"],"dataset":"MathVista","question":row["question"],
            "choices":list(map(str,row["choices"])),"answer":_answer_index(row["answer"],row["choices"]),
            "image":relative.as_posix(),"topic":topic,"difficulty":"unknown","image_required":None,
            "provenance":{"type":"public_dataset","source":MATHVISTA_SOURCE,"source_id":row["pid"],
                          "split":"testmini","source_metadata":meta,"metadata_sha256":provenance["metadata_sha256"],
                          "image_repository_commit":commit,"image_git_blob_sha":obj["sha"],
                          "image_sha256":file_hash(target),"retrieval_url":url}})
        provenance["image_files"].append({"pid":row["pid"],"image":relative.as_posix(),
                                         "git_blob_sha":obj["sha"],"sha256":file_hash(target)})
        write_json(out/"selection.json",provenance)
        print(f"Downloaded official MathVista image {len(items)}/{len(selected)}: {row['pid']}")
    dataset=out/"items.jsonl"
    dataset.write_text("".join(json.dumps(t,ensure_ascii=False)+"\n" for t in items),encoding="utf-8")
    load_dataset(dataset)
    write_json(out/"provenance.json",provenance)
    return dataset
