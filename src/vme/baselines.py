"""Image-free diagnostics. These rules are probes, never ground-truth validators."""
from __future__ import annotations

import html
import re
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

from PIL import Image, ImageOps

from .reporting import csv_write
from .schema import load_dataset
from .storage import file_hash, fingerprint, write_json


def numeric_value(text):
    # Only exact standalone numbers. Units, fractions, expressions and percentages
    # are left unsupported rather than silently changing their semantics.
    value = text.strip().replace("−", "-")
    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", value):
        return None
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def image_free_audit(dataset: Path, out: Path):
    items = load_dataset(dataset)
    rule_rows = []
    detail_rows = []
    numeric_items = []
    for t in items:
        values = [numeric_value(c) for c in t["choices"]]
        if all(v is not None for v in values) and len(set(values)) == len(values):
            numeric_items.append((t, values))
    for topic in ["all"]+sorted({t.get("topic","unknown") for t in items}):
        subset = [t for t in items if topic=="all" or t.get("topic","unknown")==topic]
        numeric = [(t,v) for t,v in numeric_items if topic=="all" or t.get("topic","unknown")==topic]
        for pos in range(max(len(t["choices"]) for t in subset)):
            applicable = [t for t in subset if pos<len(t["choices"])]
            correct = sum(t["answer"]==pos for t in applicable)
            rule_rows.append({"topic":topic,"rule":f"always_letter_{chr(65+pos)}",
                              "eligible":len(applicable),"correct":correct,
                              "accuracy":correct/len(applicable) if applicable else None})
        for rank in range(4):
            eligible = [(t,v) for t,v in numeric if rank<len(v)]
            correct = sum(v[t["answer"]]==sorted(v)[rank] for t,v in eligible)
            rule_rows.append({"topic":topic,"rule":f"numeric_rank_{rank+1}_ascending",
                              "eligible":len(eligible),"correct":correct,
                              "accuracy":correct/len(eligible) if eligible else None})
    for t,values in numeric_items:
        rank = sorted(values).index(values[t["answer"]])+1
        detail_rows.append({"item_id":t["id"],"topic":t.get("topic","unknown"),
                           "correct_letter":chr(65+t["answer"]),"correct_content":t["choices"][t["answer"]],
                           "numeric_correct_rank":rank})
    question_groups, exact_groups, image_groups = defaultdict(list),defaultdict(list),defaultdict(list)
    image_checks = []
    for t in items:
        normalized = " ".join(t["question"].split())
        question_groups[fingerprint([normalized,t["choices"]])].append(t["id"])
        ihash = file_hash(dataset.parent/t["image"])
        exact_groups[fingerprint([normalized,t["choices"],ihash])].append(t["id"])
        image_groups[ihash].append(t["id"])
        with Image.open(dataset.parent/t["image"]) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            image_checks.append({"item_id":t["id"],"width":im.width,"height":im.height,
                                 "uniform_image":all(lo == hi for lo,hi in im.getextrema())})
    result = {
        "dataset_path":str(dataset.resolve()),"dataset_sha256":file_hash(dataset),"n_items":len(items),
        "numeric_eligible":len(numeric_items),"rules":rule_rows,
        "duplicate_blank_input_groups":[g for g in question_groups.values() if len(g)>1],
        "exact_duplicate_input_groups":[g for g in exact_groups.values() if len(g)>1],
        "duplicate_image_groups":[g for g in image_groups.values() if len(g)>1],
        "image_checks":image_checks,
        "interpretation":"Descriptive image-free probes only; rules are not learned or validated on held-out samples. High rule accuracy flags potential option-content confounding; it does not identify the model's internal strategy.",
        "scope":"Question/choice duplicates are exact after whitespace normalization, not semantic near-duplicates."
    }
    write_json(out/"baseline-summary.json",result)
    csv_write(out/"baselines.csv",rule_rows)
    csv_write(out/"numeric-ranks.csv",detail_rows)
    csv_write(out/"image-checks.csv",image_checks)
    rows = "".join("<tr>"+"".join(f"<td>{html.escape(str(r[k]))}</td>" for k in
                   ["topic","rule","eligible","correct","accuracy"])+"</tr>" for r in rule_rows)
    content = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>不看图基线检查</title>
    <style>body{{font:15px/1.7 system-ui;margin:40px auto;max-width:1100px;padding:20px;background:#f5f7fb;color:#172440}}table{{width:100%;border-collapse:collapse;background:white}}td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}.note{{background:#fff1cf;padding:20px}}</style>
    <h1>不看图基线与数据检查</h1><p>样本 {len(items)}；可严格解析全部数值选项的题 {len(numeric_items)}。</p>
    <p class="note">numeric_rank_2_ascending 表示不看图，固定选择第二小数字。高分提示选项可能有捷径，不证明模型采用该规则；在当前样本挑出的最好规则不能当作独立验证结果。</p>
    <h2>规则成绩</h2><table><tr><th>专题</th><th>规则</th><th>适用数</th><th>正确数</th><th>准确率</th></tr>{rows}</table>
    <h2>空白图情况下相同的题干与选项</h2><pre>{html.escape(str(result['duplicate_blank_input_groups']))}</pre>
    <h2>完全相同的题干、选项和原图</h2><pre>{html.escape(str(result['exact_duplicate_input_groups']))}</pre>
    <p>只检查了图片能否读取、尺寸和纯色状态；不代表图中数学条件正确，也不能替代图像必要性检查。</p></html>"""
    (out/"baseline-report.html").write_text(content,encoding="utf-8")
    return result
