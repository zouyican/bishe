from __future__ import annotations

import csv
import html
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from .planning import verify_plan
from .storage import read_jsonl, write_json


def wilson(k: int, n: int):
    if not n:
        return None, None
    z = 1.95996398454
    p, z2 = k/n, z*z
    center = (p+z2/(2*n))/(1+z2/n)
    half = z*math.sqrt(p*(1-p)/n+z2/(4*n*n))/(1+z2/n)
    return center-half, center+half


def paired_bootstrap(values: list[int], seed=2027, repeats=2000):
    if not values:
        return None, None
    rng, n = random.Random(seed), len(values)
    samples = sorted(sum(values[rng.randrange(n)] for _ in values)/n*100 for _ in range(repeats))
    return samples[int(.025*repeats)], samples[min(repeats-1, int(.975*repeats))]


def csv_write(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8-sig")
        return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def variant(t: dict):
    return "original_permuted" if t["permutation"] else t["condition"]


def report(out: Path):
    manifest, trials = verify_plan(out)
    all_results = read_jsonl(out/"results.jsonl")
    latest = {r["trial_id"]:r for r in all_results}
    joined = [{**t, **latest.get(t["trial_id"], {"status": "pending", "correct": None})} for t in trials]
    base = {t["item_id"]:t for t in joined if t["condition"] == "original" and t["permutation"] == 0}
    groups = defaultdict(list)
    for t in joined:
        for dim in ("all", "dataset", "topic", "difficulty", "question_type", "image_required"):
            value = "all" if dim == "all" else str(t.get(dim, "unknown"))
            groups[(dim, value, variant(t))].append(t)
    accuracy = []
    for (dim, value, condition), rows in sorted(groups.items()):
        completed = [r for r in rows if r["status"] == "ok"]
        n = len(completed)
        k = sum(r["correct"] for r in completed)
        lo, hi = wilson(k, n) if condition != "original_permuted" else (None, None)
        accuracy.append({"dimension": dim, "value": value, "variant": condition,
            "planned": len(rows), "completed": n, "n_items": len({r["item_id"] for r in rows}),
            "api_errors": sum(r["status"] == "error" for r in rows),
            "pending": sum(r["status"] == "pending" for r in rows),
            "invalid_answers": sum(r.get("predicted_index") is None for r in completed),
            "correct": k, "accuracy": k/n if n else None, "ci95_low": lo, "ci95_high": hi})
    paired = []
    for condition in ("no_image", "blank", "shuffled", "counterfactual"):
        targets = {t["item_id"]:t for t in joined if t["condition"] == condition and t["item_id"] in base}
        for dim in ("all", "dataset", "topic", "difficulty", "image_required"):
            values = ["all"] if dim == "all" else sorted({str(t.get(dim, "unknown")) for t in targets.values()})
            for value in values:
                selected = [t for t in targets.values() if dim == "all" or str(t.get(dim, "unknown")) == value]
                pairs = [(base[t["item_id"]], t) for t in selected
                         if base[t["item_id"]]["status"] == "ok" and t["status"] == "ok"]
                n = len(pairs)
                deltas = [int(a["correct"])-int(b["correct"]) for a, b in pairs]
                lo, hi = paired_bootstrap(deltas, manifest["seed"])
                paired.append({"dimension": dim, "value": value, "condition": condition,
                    "planned_pairs": len(selected), "completed_pairs": n,
                    "original_accuracy": sum(a["correct"] for a,b in pairs)/n if n else None,
                    "condition_accuracy": sum(b["correct"] for a,b in pairs)/n if n else None,
                    "drop_pp": sum(deltas)/n*100 if n else None,
                    "drop_ci95_low_pp": lo, "drop_ci95_high_pp": hi,
                    "correct_to_wrong": sum(a["correct"] and not b["correct"] for a,b in pairs),
                    "wrong_to_correct": sum(not a["correct"] and b["correct"] for a,b in pairs)})
    cf_pairs = [(base[t["item_id"]],t) for t in joined if t["condition"] == "counterfactual"
                and t["status"] == "ok" and base[t["item_id"]]["status"] == "ok"]
    original_correct_cf = [(a,b) for a,b in cf_pairs if a["correct"]]
    def old_rate(pairs):
        return sum(b.get("predicted_content") == b["old_correct_content"] for a,b in pairs)/len(pairs) if pairs else None
    permutation_rows = []
    for uid, b in base.items():
        perm = [t for t in joined if t["item_id"] == uid and t["permutation"] > 0]
        usable = [t for t in perm if t["status"] == "ok"]
        comparable = [t for t in usable if t.get("predicted_content") is not None and
                      b["status"] == "ok" and b.get("predicted_content") is not None]
        permutation_rows.append({"item_id": uid, "planned_permutations": len(perm),
            "completed_permutations": len(usable), "valid_comparisons": len(comparable),
            "content_consistency": sum(t["predicted_content"] == b["predicted_content"] for t in comparable)/len(comparable) if comparable else None,
            "permuted_accuracy": sum(t["correct"] for t in usable)/len(usable) if usable else None,
            "all_permutations_valid": len(comparable) == len(perm) and bool(perm)})
    positions = []
    for condition in sorted({variant(t) for t in joined}):
        rows = [t for t in joined if variant(t) == condition and t["status"] == "ok"]
        valid = [t for t in rows if t.get("predicted_index") is not None]
        counts = Counter(t["predicted_index"] for t in valid)
        # Gold frequencies on exactly the same valid-response subset, not a presumed 25% baseline.
        gold = Counter(t["correct_index"] for t in valid)
        for i in range(max((len(t["choices"]) for t in joined), default=4)):
            positions.append({"variant": condition, "letter": chr(65+i), "valid_n": len(valid),
                "predicted_count": counts[i], "gold_count": gold[i],
                "predicted_share": counts[i]/len(valid) if valid else None,
                "gold_share": gold[i]/len(valid) if valid else None})
    cases = []
    for t in joined:
        category = None
        b = base.get(t["item_id"])
        if b is None:
            continue
        if t["status"] == "error": category = "api_error"
        elif t["status"] == "ok":
            if t.get("predicted_index") is None: category = "invalid_or_truncated_response"
            elif t["condition"] == "counterfactual" and t["predicted_content"] == t["old_correct_content"]:
                category = "old_answer_after_counterfactual"
            elif t["condition"] == "blank" and t["correct"]:
                category = "blank_correct_requires_interpretation"
            elif t["condition"] == "no_image" and t["correct"]:
                category = "no_image_correct_requires_interpretation"
            elif t["condition"] == "shuffled" and t["correct"]:
                category = "shuffled_correct_requires_interpretation"
            elif t["permutation"] and b["status"] == "ok" and t.get("predicted_content") != b.get("predicted_content"):
                category = "option_content_changed"
            elif not t["correct"]: category = "incorrect_needs_review"
        if category:
            cases.append({"category": category, "item_id": t["item_id"], "condition": t["condition"],
                "permutation": t["permutation"], "question": t["question"],
                "predicted_content": t.get("predicted_content"), "correct_content": t["correct_content"],
                "image": t["image"], "response": t.get("text"), "error": t.get("error")})
    summary = {"plan_id": manifest["plan_id"], "model": manifest["model"]["model"],
        "mock": manifest["model"]["provider"] == "mock", "synthetic_only": manifest["synthetic_only"],
        "n_items": manifest["n_items"], "planned_trials": len(joined),
        "completed_trials": sum(t["status"] == "ok" for t in joined),
        "api_errors": sum(t["status"] == "error" for t in joined),
        "pending_trials": sum(t["status"] == "pending" for t in joined),
        "counterfactual_completed_pairs": len(cf_pairs), "old_answer_rate": old_rate(cf_pairs),
        "original_correct_cf_pairs": len(original_correct_cf),
        "old_answer_rate_given_original_correct": old_rate(original_correct_cf),
        "macro_content_consistency": _mean([r["content_consistency"] for r in permutation_rows]),
        "total_attempts": len(all_results),
        "reserved_cny_this_run": sum(r.get("reserved_cny", 0) for r in all_results),
        "warnings": ["MOCK outputs do not measure any real model." if manifest["model"]["provider"] == "mock" else "Exploratory results; inspect completion and sample selection.",
            "Synthetic fixtures do not establish public-benchmark performance." if manifest["synthetic_only"] else "Convenience subset; not the official full-benchmark score.",
            "API errors/pending excluded from accuracy; invalid/truncated outputs count as wrong.",
            "Paired comparisons use completed common items. Report denominators and missingness.",
            "Bootstrap CIs assume independent item pairs; source-related/near-duplicate items can violate this.",
            "Blank-correct does not prove memorization; option frequencies alone do not prove bias.",
            "Counterfactual scores use a separate verified subset; correctness is only as reliable as verification."]}
    for usage_key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        values = [r.get("usage", {}).get(usage_key) for r in all_results]
        values = [v for v in values if isinstance(v, int)]
        summary[usage_key] = sum(values) if values else None
    summary["usage_reported_attempts"] = sum(
        isinstance(r.get("usage", {}).get("total_tokens"), int) for r in all_results)
    audit_path = out/"quality-audit.json"
    if audit_path.exists():
        from .storage import read_json
        audit = read_json(audit_path)
        summary["quality_audit"] = audit
        summary["warnings"].insert(0, audit["message"])
    if manifest["synthetic_only"]:
        summary["warnings"].append(
            "Related synthetic templates violate independent-item assumptions; confidence intervals are illustrative only.")
    reports = out/"reports"
    write_json(reports/"summary.json", summary)
    for name, rows in [("accuracy", accuracy), ("paired", paired), ("permutations", permutation_rows),
                       ("positions", positions), ("cases", cases)]:
        csv_write(reports/(name+".csv"), rows)
    csv_write(reports/"trials.csv", [{k:v for k,v in t.items() if k not in ("verification", "prompt")}
                                     for t in joined])
    from .reportview import render_report
    render_report(reports/"report.html", summary, accuracy, paired, positions, cases, joined)
    return summary


def _mean(values):
    values = [v for v in values if v is not None]
    return sum(values)/len(values) if values else None


def _html(path, summary, accuracy, paired, positions, cases):
    esc = lambda x: html.escape(str(x))
    def table(rows):
        if not rows: return "<p>No completed observations.</p>"
        keys = list(rows[0])
        return "<table><thead><tr>"+"".join(f"<th>{esc(k)}</th>" for k in keys)+"</tr></thead><tbody>"+"".join(
            "<tr>"+"".join(f"<td>{esc(round(r[k],4) if isinstance(r[k],float) else r[k])}</td>" for k in keys)+"</tr>" for r in rows)+"</tbody></table>"
    overall = [r for r in accuracy if r["dimension"] == "all"]
    bars = "".join(f'<div class="barrow"><span>{esc(r["variant"])}</span><div class="track"><div style="width:{100*(r["accuracy"] or 0):.2f}%"></div></div><b>{100*r["accuracy"]:.1f}% ({r["completed"]}/{r["planned"]})</b></div>'
                   for r in overall if r["accuracy"] is not None)
    labels = "MOCK / PIPELINE DEMO" if summary["mock"] else "EXPLORATORY EVALUATION"
    text = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Visual Math Evaluation</title><style>
body{{font:15px system-ui,sans-serif;background:#f4f7fb;color:#18233a;margin:0;padding:30px;max-width:1300px;margin:auto}}
h1{{font-size:30px}}.badge{{background:#ffe7a5;padding:8px 12px;border-radius:6px}}section{{background:white;padding:24px;border-radius:14px;margin:20px 0;overflow:auto}}
table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:9px;text-align:left;border-bottom:1px solid #e5eaf0;max-width:340px;overflow-wrap:anywhere}}th{{background:#edf3fc}}li{{margin:8px 0}}
.barrow{{display:flex;align-items:center;gap:15px;margin:16px 0}}.barrow span{{width:170px}}.track{{height:16px;background:#e9eef7;flex:1;border-radius:6px}}.track div{{background:#346be8;height:100%;border-radius:6px}}b{{min-width:135px}}
</style><p class="badge">{labels} · {'SYNTHETIC FIXTURES' if summary['synthetic_only'] else 'PUBLIC DATA SUBSET'}</p>
<h1>视觉数学配对评测</h1><p>Model: {esc(summary['model'])} · {summary['n_items']} items · {summary['completed_trials']}/{summary['planned_trials']} completed · API errors: {summary['api_errors']}</p>
<section><h2>条件准确率</h2>{bars}{table(overall)}</section>
<section><h2>同题配对下降（百分点）</h2><p>正值表示从原图到目标条件下降；区间为同题配对 bootstrap 95% 区间。</p>{table([r for r in paired if r['dimension']=='all'])}</section>
<section><h2>解释边界</h2><ul>{''.join('<li>'+esc(w)+'</li>' for w in summary['warnings'])}</ul><p>旧答案保持率：{esc(summary['old_answer_rate'])}；选项内容一致性（题目平均）：{esc(summary['macro_content_consistency'])}。</p></section>
<section><h2>选项位置分布</h2><p>gold_count 来自同一批有效输出对应的正确选项位置；这里不据此自动判定偏好。</p>{table(positions)}</section>
<section><h2>分维度准确率</h2>{table([r for r in accuracy if r['dimension']!='all'])}</section>
<section><h2>待分析案例（最多展示 50 条）</h2>{table(cases[:50])}</section>
<p>完整 CSV 与 summary.json 位于本 HTML 同级目录。Plan: {esc(summary['plan_id'])}</p></html>'''
    path.write_text(text, encoding="utf-8")

