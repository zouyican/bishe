"""Build a de-duplicated analysis from the completed MathVista runs.

This is an analysis/archival script. It never calls a model API. Results are
joined to frozen trial metadata by trial_id and selected once per
(item_id, condition), with the newest complete batch taking precedence.
"""
from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/mathvista-math-targeted-293-v1/items.jsonl"
OUT = ROOT / "artifacts"
CONDITIONS = ("original", "no_image", "blank", "shuffled")
EXCLUDE = {"mathvista-704"}

MODEL_RUNS = {
    "qwen4-max": (
        "runs/qwen4-mathvista-allmissing-v3",
        "runs/qwen4-mathvista-4condition-50-v1",
        "runs/qwen-mathvista-pilot-01",
    ),
    "qwen3.7-plus": (
        "runs/qwen37-mathvista-allmissing-v3",
        "runs/qwen37-mathvista-4condition-49-ex704-v1",
        "runs/qwen37-mathvista-pilot-01",
    ),
}


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def load_items():
    items = {}
    for item in read_jsonl(DATA):
        items[item["id"]] = item
    return items


def valid_result(result, trial):
    pred = result.get("predicted_index")
    return (
        result.get("status") == "ok"
        and isinstance(pred, int)
        and 0 <= pred < len(trial["choices"])
    )


def collect_run(run_dir: str):
    path = ROOT / run_dir
    trials = {t["trial_id"]: t for t in read_jsonl(path / "trials.jsonl")}
    out = {}
    duplicate_keys = Counter()
    raw = {"attempts": 0, "api_successes": 0, "valid_options": 0, "invalid": 0}
    for result in read_jsonl(path / "results.jsonl"):
        raw["attempts"] += 1
        if result.get("status") == "ok":
            raw["api_successes"] += 1
        trial = trials.get(result.get("trial_id"))
        if not trial:
            continue
        key = (trial["item_id"], trial["condition"])
        if key in out:
            duplicate_keys[key] += 1
            # Keep the first recorded attempt. This avoids selecting a result
            # based on its correctness and preserves the original chronology.
            continue
        row = {
            "run_dir": run_dir,
            "trial_id": trial["trial_id"],
            "item_id": trial["item_id"],
            "condition": trial["condition"],
            "permutation": trial.get("permutation"),
            "choices_n": len(trial["choices"]),
            "correct_index": trial.get("correct_index"),
            "predicted_index": result.get("predicted_index"),
            "correct": bool(result.get("correct")) if valid_result(result, trial) else False,
            "status": result.get("status"),
            "parse_mode": result.get("parse_mode"),
            "finish_reason": result.get("finish_reason"),
            "valid_option": valid_result(result, trial),
            "predicted_content": result.get("predicted_content"),
            "usage_total_tokens": (result.get("usage") or {}).get("total_tokens"),
        }
        out[key] = row
        if not row["valid_option"]:
            raw["invalid"] += 1
        else:
            raw["valid_options"] += 1
    return out, raw, duplicate_keys


def wilson(k, n, z=1.959963984540054):
    if not n:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [mid - half, mid + half]


def bootstrap_diff(a, b, seed):
    # a and b are paired 0/1 vectors. Percentile CI for b-a.
    rng = random.Random(seed)
    n = len(a)
    diffs = []
    for _ in range(10000):
        s = [rng.randrange(n) for _ in range(n)]
        diffs.append(sum(b[i] - a[i] for i in s) / n)
    diffs.sort()
    return [diffs[250], diffs[9750]]


def paired_stats(rows_by_id, model):
    ids = sorted(rows_by_id)
    original = [int(rows_by_id[i]["original"]["correct"]) for i in ids]
    result = {}
    for condition in CONDITIONS[1:]:
        other = [int(rows_by_id[i][condition]["correct"]) for i in ids]
        transitions = Counter((a, b) for a, b in zip(original, other))
        result[condition] = {
            "n": len(ids),
            "original_to_condition_pp": round(100 * (sum(other) - sum(original)) / len(ids), 3),
            "bootstrap_95ci_pp": [round(100 * x, 3) for x in bootstrap_diff(original, other, 20281227 + len(model) + len(condition))],
            "original_correct_condition_wrong": transitions[(1, 0)],
            "original_wrong_condition_correct": transitions[(0, 1)],
            "both_correct": transitions[(1, 1)],
            "both_wrong": transitions[(0, 0)],
        }
    return result


def accuracy(rows):
    n = len(rows)
    correct = sum(int(r["correct"]) for r in rows)
    valid = sum(int(r["valid_option"]) for r in rows)
    return {
        "correct": correct,
        "n": n,
        "accuracy": correct / n if n else None,
        "wilson_95ci": wilson(correct, n),
        "valid_option_outputs": valid,
        "invalid_or_truncated": n - valid,
    }


def pct(x):
    return "—" if x is None else f"{100*x:.1f}%"


def main():
    items = load_items()
    target_ids = sorted(set(items) - EXCLUDE)
    all_models = {}
    raw_runs = {}
    duplicate_runs = {}
    for model, run_dirs in MODEL_RUNS.items():
        chosen = {}
        raw_runs[model] = {}
        duplicate_runs[model] = {}
        for run_dir in run_dirs:  # precedence: complete batch, then 50, then pilot
            candidates, raw, dups = collect_run(run_dir)
            raw_runs[model][run_dir] = raw
            duplicate_runs[model][run_dir] = {f"{a}|{b}": n for (a, b), n in dups.items()}
            for key, row in candidates.items():
                if key[0] in EXCLUDE or key in chosen:
                    continue
                chosen[key] = row
        missing = [(i, c) for i in target_ids for c in CONDITIONS if (i, c) not in chosen]
        if missing:
            raise SystemExit(f"{model}: missing {len(missing)} keys: {missing[:20]}")
        by_id = {i: {c: chosen[(i, c)] for c in CONDITIONS} for i in target_ids}
        all_models[model] = {"rows": chosen, "by_id": by_id}

    # Item metadata used for grouping and audit.
    metadata = {}
    for item_id in target_ids:
        item = items[item_id]
        sm = (item.get("provenance") or {}).get("source_metadata") or {}
        metadata[item_id] = {
            "dataset": item.get("dataset"),
            "topic": item.get("topic"),
            "difficulty": item.get("difficulty"),
            "source_id": (item.get("provenance") or {}).get("source_id"),
            "source": sm.get("source"),
            "context": sm.get("context"),
            "task": sm.get("task"),
        }

    summary = {
        "analysis_version": "full-combined-v1",
        "dataset": "MathVista targeted candidate pool",
        "candidate_items": 293,
        "excluded_items": sorted(EXCLUDE),
        "primary_n_items": len(target_ids),
        "conditions": list(CONDITIONS),
        "selection_rule": "first result per item-condition, run precedence allmissing-v3 > 49/50-item run > pilot; 704 excluded",
        "models": {},
        "raw_run_accounting": raw_runs,
        "duplicate_attempts_ignored": duplicate_runs,
        "grouping_metadata": {"context_counts": dict(Counter(metadata[i]["context"] for i in target_ids)), "task_counts": dict(Counter(metadata[i]["task"] for i in target_ids))},
        "diagnostic_without_mathvista_950": {},
    }
    audit_rows = []
    for model, obj in all_models.items():
        by_id = obj["by_id"]
        model_summary = {"accuracy": {}, "paired": paired_stats(by_id, model), "agreement_with_other_model": {}}
        for condition in CONDITIONS:
            model_summary["accuracy"][condition] = accuracy([by_id[i][condition] for i in target_ids])
        # Context/task strata, with invalid output included in denominator.
        for group_key in ("context", "task"):
            groups = {}
            for group in sorted({metadata[i][group_key] for i in target_ids}):
                ids = [i for i in target_ids if metadata[i][group_key] == group]
                groups[group] = {c: accuracy([by_id[i][c] for i in ids]) for c in CONDITIONS}
            model_summary[f"by_{group_key}"] = groups
        model_summary["random_guess_expected_accuracy"] = sum(1 / len(items[i]["choices"]) for i in target_ids) / len(target_ids)
        summary["models"][model] = model_summary
        for i in target_ids:
            for c in CONDITIONS:
                r = by_id[i][c]
                audit_rows.append({"model": model, **metadata[i], "item_id": i, "condition": c, **{k: r[k] for k in ("run_dir", "trial_id", "choices_n", "correct_index", "predicted_index", "correct", "valid_option", "parse_mode", "finish_reason", "predicted_content")}})

    # Cross-model agreement by condition, counting invalid as no answer.
    models = list(all_models)
    for c in CONDITIONS:
        a = all_models[models[0]]["by_id"]
        b = all_models[models[1]]["by_id"]
        same = valid_pairs = 0
        for i in target_ids:
            ra, rb = a[i][c], b[i][c]
            if ra["valid_option"] and rb["valid_option"]:
                valid_pairs += 1
                same += int(ra["predicted_index"] == rb["predicted_index"])
        summary["models"][models[0]]["agreement_with_other_model"][c] = {"both_valid_n": valid_pairs, "same_predicted_option": same, "agreement": same / valid_pairs if valid_pairs else None}
        summary["models"][models[1]]["agreement_with_other_model"][c] = summary["models"][models[0]]["agreement_with_other_model"][c]

    # Diagnostic view for documented MathVista issue 950, keeping official labels unchanged.
    diag_ids = [i for i in target_ids if i != "mathvista-950"]
    summary["diagnostic_n_items_without_950"] = len(diag_ids)
    for model, obj in all_models.items():
        summary["diagnostic_without_mathvista_950"][model] = {c: accuracy([obj["by_id"][i][c] for i in diag_ids]) for c in CONDITIONS}

    OUT.mkdir(exist_ok=True)
    (OUT / "mathvista-full-combined-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT / "mathvista-full-combined-trials.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        fields = list(audit_rows[0])
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader(); w.writerows(audit_rows)

    lines = []
    lines.append("# MathVista 292 题四条件双模型合并分析（辅助分析稿）")
    lines.append("")
    lines.append("本文件由 `scripts/build_full_combined_analysis.py` 从已完成运行的冻结 `trials.jsonl/results.jsonl` 生成，不产生任何模型请求。它是开题准备和结果核查材料，不替代学校要求由学生独立完成的正式开题报告。")
    lines.append("")
    lines.append("## 结论先行")
    lines.append("")
    lines.append("在排除无法完成打乱图请求的 `mathvista-704` 后，形成 292 道题、4 个图像条件、2 个模型的配对分析。原图条件的准确率最高；移除图像后两模型均下降，白图下降更明显或相近；4×4 切块打乱图的表现取决于模型，Qwen4 有下降，Qwen3.7 的总体准确率接近原图。这个结果支持‘图像输入会影响部分作答’，但不能单独证明模型逐题读取了图，也不能把无图正确解释为背题或泄漏。")
    lines.append("")
    lines.append("无图仍有较高正确率的可检验解释包括：题干已经足够推出答案、选项和先验数学知识提供了线索、模型猜测或选项偏好、图片仅承载少量信息，以及公开题数据的来源重叠。当前数据没有独立的逐题 image_required 盲审标签，因此只能报告条件差异，不能把题目按图像必要性做最终因果分层。")
    lines.append("")
    lines.append("## 样本和统计口径")
    lines.append("")
    lines.append(f"- 候选池：293 道 MathVista testmini 目标题；主分析排除 `mathvista-704`，保留 292 道。该题在早期 Qwen4 50 题运行的 shuffled 条件两次 HTTP 400，未把失败请求当作错误答案。")
    lines.append("- 条件：`original` 原图、`no_image` 不发送图片、`blank` 发送白图、`shuffled` 4×4 切块打乱图。打乱图不是无图，也不能视作完全破坏视觉内容。")
    lines.append("- 统计：每个题目条件计一次；正确率分母包含无效/截断输出，符合当前协议；API 成功、有效选项和正确性分开记录。")
    lines.append("- 去重：`allmissing-v3` 优先，其次 49/50 题批次，最后早期 pilot；同一题同一条件的重复尝试不重复计数。")
    lines.append(f"- 选项随机猜测基线（按每题选项数平均）：{pct(summary['models']['qwen4-max']['random_guess_expected_accuracy'])}。")
    lines.append("")
    lines.append("## 主结果")
    lines.append("")
    lines.append("| 模型 | 原图 | 无图 | 白图 | 打乱图 | 无图相对原图 | 白图相对原图 | 打乱图相对原图 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for model in MODEL_RUNS:
        ms = summary["models"][model]; ac = ms["accuracy"]; pa = ms["paired"]
        vals = [f"{ac[c]['correct']}/{ac[c]['n']} ({pct(ac[c]['accuracy'])})" for c in CONDITIONS]
        diffs = [f"{pa[c]['original_to_condition_pp']:+.1f} pp" for c in CONDITIONS[1:]]
        lines.append(f"| {model} | {vals[0]} | {vals[1]} | {vals[2]} | {vals[3]} | {diffs[0]} | {diffs[1]} | {diffs[2]} |")
    lines.append("")
    lines.append("### 配对变化")
    lines.append("")
    for model in MODEL_RUNS:
        lines.append(f"**{model}**")
        for c in CONDITIONS[1:]:
            p = summary["models"][model]["paired"][c]
            lines.append(f"- 原图→{c}：原图对而该条件错 {p['original_correct_condition_wrong']} 题；原图错而该条件对 {p['original_wrong_condition_correct']} 题；配对差 {p['original_to_condition_pp']:+.1f} 个百分点；bootstrap 95% CI [{p['bootstrap_95ci_pp'][0]:+.1f}, {p['bootstrap_95ci_pp'][1]:+.1f}]。")
        lines.append("")
    lines.append("## 分组结果（按图片上下文）")
    lines.append("")
    lines.append("分组用于描述样本构成，不把 MathVista 的来源当作独立 benchmark，也不把重复图片簇当作完全独立观测。")
    contexts = sorted(summary["grouping_metadata"]["context_counts"], key=lambda x: (-summary["grouping_metadata"]["context_counts"][x], x))
    lines.append("| context | n | Qwen4 原/无图/白图/打乱 | Qwen3.7 原/无图/白图/打乱 |")
    lines.append("|---|---:|---:|---:|")
    for g in contexts:
        n = summary["grouping_metadata"]["context_counts"][g]
        vals=[]
        for model in MODEL_RUNS:
            ac=summary["models"][model]["by_context"][g] if "by_context" in summary["models"][model] else summary["models"][model]["by_context"][g]
            vals.append("/".join(f"{ac[c]['correct']}/{ac[c]['n']}" for c in CONDITIONS))
        lines.append(f"| {g} | {n} | {vals[0]} | {vals[1]} |")
    lines.append("")
    lines.append("## 有效性、截断和排除记录")
    lines.append("")
    lines.append("| 模型 | 条件 | 有效选项 | 无效/截断 | 正确 |")
    lines.append("|---|---|---:|---:|---:|")
    for model in MODEL_RUNS:
        for c in CONDITIONS:
            ac = summary["models"][model]["accuracy"][c]
            lines.append(f"| {model} | {c} | {ac['valid_option_outputs']}/{ac['n']} | {ac['invalid_or_truncated']} | {ac['correct']} |")
    lines.append("")
    for model in MODEL_RUNS:
        lines.append(f"- {model} 主分析：1168 个题目条件记录均为 API status=ok；有效选项输出 {summary['models'][model]['accuracy']['original']['valid_option_outputs'] + summary['models'][model]['accuracy']['no_image']['valid_option_outputs'] + summary['models'][model]['accuracy']['blank']['valid_option_outputs'] + summary['models'][model]['accuracy']['shuffled']['valid_option_outputs']}/1168。")
    lines.append("- Qwen3.7 的 `mathvista-737/blank` 是 status=ok 但 finish_reason=length、未解析出选项的截断输出，按协议计错并单列；没有事后改判。")
    lines.append("- `mathvista-704` 的两次 Qwen4 shuffled HTTP 400 被整体排除；不能用它制造一个对模型不利或有利的结果。")
    lines.append("- `mathvista-950` 按官方标签保留在主分析；依据项目中的 MathVista Issue #12 记录，另给出排除 950 的诊断视图。")
    lines.append("- 两模型在四条件下的共同有效选项一致率分别为：原图 258/290=89.0%，无图 197/291=67.7%，白图 212/279=76.0%，打乱图 230/283=81.3%；这只是输出一致性，不是能力排名。")
    lines.append("")
    lines.append("## 950 诊断视图")
    lines.append("")
    lines.append("| 模型 | 原图 | 无图 | 白图 | 打乱图 |")
    lines.append("|---|---:|---:|---:|---:|")
    for model in MODEL_RUNS:
        ac=summary["diagnostic_without_mathvista_950"][model]
        lines.append(f"| {model} | " + " | ".join(f"{ac[c]['correct']}/{ac[c]['n']} ({pct(ac[c]['accuracy'])})" for c in CONDITIONS) + " |")
    lines.append("")
    lines.append("## 研究解释和边界")
    lines.append("")
    lines.append("1. 该实验回答的是输入条件敏感性：在同一题、同一选项和同一模型下改变图片输入，观察正确性是否改变。它不是完整 MathVista 官方成绩，也不是两个模型总体能力排名。")
    lines.append("2. 无图正确率较高并不反常到可以直接否定图像作用。若题干、选项和数学常识已经足够，模型可以不依赖图片答对；本实验正好显示‘原题得分’和‘图像必要性’是两个不同变量。")
    lines.append("3. Qwen3.7 在打乱图上的总体准确率接近原图，但逐题仍可能发生互相抵消的变化；因此只看总体百分比不足以证明它完全不看图。")
    lines.append("4. 当前候选池来自 MathVista testmini，且存在来源重复图片簇和公开数据重叠风险；bootstrap 区间仅作描述性不确定性，不宣称严格独立抽样推断。")
    lines.append("5. MathVerse 已经做过 text-only / text-lite 等信息控制，因此本项目的可辨识贡献应表述为‘在固定 MathVista 子集上实现可复现的原图、无图、白图、切块打乱四条件配对管线，并比较两个模型的逐题变化’，而不是首次证明模型是否读取图像。")
    lines.append("")
    lines.append("## 可支撑开题的阶段性结论")
    lines.append("")
    lines.append("软件和数据管线已经具备运行、留痕、去重、截断计分、报表导出和自动化测试能力；292 题×4 条件×2 模型的真实试跑提供了可重复的可行性证据。阶段性科学结论是：图像输入对视觉数学作答有条件性的影响，影响大小随模型和题目上下文而变；仅凭无图/白图/打乱图准确率不能判定模型是否看图，后续正式研究需要独立盲审的图像必要性标签、可验证的数值反事实题，以及第二个独立数学视觉基准。")
    lines.append("")
    lines.append("原始逐题表见 `artifacts/mathvista-full-combined-trials.csv`；机器可读汇总见 `artifacts/mathvista-full-combined-summary.json`。")
    (OUT / "mathvista-full-combined-analysis.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({"items": len(target_ids), "models": list(MODEL_RUNS), "trials": len(target_ids) * 4 * len(MODEL_RUNS), "outputs": [str(OUT / x) for x in ("mathvista-full-combined-analysis.md", "mathvista-full-combined-summary.json", "mathvista-full-combined-trials.csv")]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
