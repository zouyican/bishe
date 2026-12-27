"""Readable, self-contained exploration report with embedded trial images."""
from __future__ import annotations

import base64
import html
from pathlib import Path

LABELS = {"original":"原图","no_image":"无图（仅文字）","blank":"白图","shuffled":"切块打乱",
          "counterfactual":"改图（新答案）","original_permuted":"原图＋选项打乱",
          "function":"函数","geometry":"几何（原数据未细分）","plane_geometry":"平面几何","solid_geometry":"立体几何",
          "easy":"简单","unknown":"未标注","True":"需要图像","None":"尚未判断"}


def esc(value):
    return html.escape(str(value))


def label(value):
    return LABELS.get(value,str(value))


def percent(value):
    return "—" if value is None else f"{value*100:.1f}%"


def table(headers, rows):
    if not rows:
        return '<p class="muted">暂无可用结果</p>'
    return '<div class="scroll"><table><thead><tr>'+''.join(
        f"<th>{esc(h)}</th>" for h in headers)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join(f"<td>{esc(c)}</td>" for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'


def render_report(path: Path, summary, accuracy, paired, positions, cases, joined):
    overall = [r for r in accuracy if r["dimension"]=="all"]
    paired_all = [r for r in paired if r["dimension"]=="all"]
    by_variant = {r["variant"]:r for r in overall}
    def accuracy_card(key):
        r = by_variant.get(key,{})
        return f'<div class="metric"><span>{esc(label(key))}</span><strong>{percent(r.get("accuracy"))}</strong><small>{r.get("correct",0)} / {r.get("completed",0)} 答对 · 计划 {r.get("planned",0)}</small></div>'
    metrics = ''.join(accuracy_card(k) for k in ("original","no_image","blank","shuffled","counterfactual","original_permuted"))
    bars = ''.join(
        f'<div class="barrow"><span>{esc(label(r["variant"]))}</span><div class="track"><i style="width:{100*(r["accuracy"] or 0):.2f}%"></i></div><b>{percent(r["accuracy"])}</b></div>'
        for r in overall)
    acc_rows = [[label(r["variant"]),f'{r["completed"]}/{r["planned"]}',r["correct"],
                 percent(r["accuracy"]),r["invalid_answers"],r["api_errors"],r["pending"]] for r in overall]
    pair_rows = [[label(r["condition"]),f'{r["completed_pairs"]}/{r["planned_pairs"]}',
                  percent(r["original_accuracy"]),percent(r["condition_accuracy"]),
                  "—" if r["drop_pp"] is None else f'{r["drop_pp"]:+.1f}',
                  "—" if r["drop_ci95_low_pp"] is None else f'[{r["drop_ci95_low_pp"]:.1f}, {r["drop_ci95_high_pp"]:.1f}]',
                  r["correct_to_wrong"],r["wrong_to_correct"]] for r in paired_all]
    topic_rows = [[label(r["value"]),label(r["variant"]),f'{r["completed"]}/{r["planned"]}',
                   percent(r["accuracy"])] for r in accuracy if r["dimension"]=="topic"]
    position_rows = [[label(r["variant"]),r["letter"],r["predicted_count"],r["gold_count"],
                      percent(r["predicted_share"]),percent(r["gold_share"])] for r in positions]
    item_cards = []
    for uid in sorted({t["item_id"] for t in joined}):
        rows = [t for t in joined if t["item_id"]==uid]
        original = next((t for t in rows if t["condition"]=="original" and not t["permutation"]), None)
        if original is None:
            continue
        panels = []
        for condition in ("original","no_image","blank","shuffled","counterfactual"):
            t = next((t for t in rows if t["condition"]==condition and not t["permutation"]),None)
            if t is None:
                continue
            image = ""
            if t["image"] is not None:
                image_path = path.parent.parent/t["image"]
                image = "data:image/png;base64,"+base64.b64encode(image_path.read_bytes()).decode("ascii")
            status = "待运行" if t["status"]=="pending" else "接口错误" if t["status"]=="error" else (
                "正确" if t["correct"] else "无效答案" if t.get("predicted_index") is None else "错误")
            tone = "pass" if t.get("correct") else "pending" if t["status"]=="pending" else "fail"
            answer = t.get("predicted_content")
            answer_display = "尚无" if answer is None else answer
            image_markup = f'<img loading="lazy" src="{image}" alt="{esc(label(condition))}">' if image else '<p class="muted">本条件仅发送题干和选项</p>'
            panels.append(f'<div class="panel"><h4>{esc(label(condition))}</h4>{image_markup}<p>正确答案：<b>{esc(t["correct_content"])}</b></p><p>模型回答：<b>{esc(answer_display)}</b> <span class="{tone}">{status}</span></p></div>')
        permutation_rows = []
        for t in sorted([t for t in rows if t["permutation"]],key=lambda t:t["permutation"]):
            answer_index = t.get("predicted_index")
            letter = chr(65+answer_index) if answer_index is not None else "—"
            state = "待运行" if t["status"]=="pending" else "接口错误" if t["status"]=="error" else "正确" if t["correct"] else "错误／无效"
            permutation_rows.append([t["permutation"]," · ".join(f"{chr(65+i)}={v}" for i,v in enumerate(t["choices"])),
                                     letter,t.get("predicted_content") or "—",state])
        choices = " · ".join(f"{chr(65+i)}. {v}" for i,v in enumerate(original["choices"]))
        item_cards.append(f'<details class="item" data-topic="{esc(original["topic"])}"><summary><span>{esc(uid)}</span><em>{esc(label(original["topic"]))}</em></summary><p>{esc(original["question"])}</p><p class="muted">{esc(choices)}</p><div class="panels">{"".join(panels)}</div><h4>选项打乱：按答案内容比较</h4>{table(["次数","实际选项顺序","模型字母","模型选择内容","结果"],permutation_rows)}</details>')
    mock = summary["mock"]
    badge = "模拟结果 · 不代表真实模型" if mock else "真实 API 作答结果"
    source = "合成诊断题 · 非公开基准成绩" if summary["synthetic_only"] else "公开数据子集 · 非完整基准成绩"
    completed = summary["completed_trials"]
    planned = summary["planned_trials"]
    token_n = summary.get("total_tokens")
    tokens_display = "供应商未提供" if token_n is None else f"{token_n:,}"
    case_rows = [[r["item_id"],label(r["condition"]),r["category"],r.get("predicted_content") or "—",r["correct_content"]] for r in cases[:50]]
    topic_options = ''.join(f'<option value="{esc(t)}">{esc(label(t))}</option>' for t in sorted({t["topic"] for t in joined}))
    css = """
    :root{--blue:#315bea;--ink:#172440;--muted:#69768d}*{box-sizing:border-box}
    body{margin:0;background:#f2f5fa;font:15px/1.65 "Segoe UI","Microsoft YaHei",sans-serif;color:var(--ink)}
    main{max-width:1380px;margin:auto;padding:35px 28px}header{background:linear-gradient(120deg,#142452,#315bea);color:#fff;padding:32px;border-radius:20px}
    header p{color:#dae5ff}h1{font-size:30px;margin:12px 0}h2{font-size:22px;margin:0 0 16px}h3{margin:0}
    .badges{display:flex;gap:10px;flex-wrap:wrap}.badge{font-size:12px;padding:4px 10px;background:#ffffff22;border-radius:30px}
    .metrics{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin:22px 0}.metric{background:white;border:1px solid #e4eaf4;border-radius:14px;padding:18px}.metric span,.metric small{display:block;color:var(--muted)}.metric strong{font-size:32px;display:block;margin:5px 0}.metric small{font-size:12px}
    section{background:white;border-radius:16px;padding:26px;margin:20px 0;border:1px solid #e4eaf4}.muted{color:var(--muted)}.note{padding:15px;background:#fff6dd;border-radius:10px}.scroll{overflow:auto}
    table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:11px;border-bottom:1px solid #e8edf5;overflow-wrap:anywhere}th{background:#f1f5fc;white-space:nowrap}
    .barrow{display:flex;gap:15px;align-items:center;margin:14px 0}.barrow>span{width:160px}.barrow b{width:65px;text-align:right}.track{flex:1;background:#edf1f8;border-radius:6px;height:18px}.track i{display:block;background:var(--blue);height:100%;border-radius:6px}
    .item{border:1px solid #dfe6f2;border-radius:12px;margin:14px 0;padding:15px}.item summary{cursor:pointer;display:flex;justify-content:space-between;gap:12px;font-weight:600}.item em{font-style:normal;color:var(--muted);font-size:13px}
    .panels{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.panel{border:1px solid #e4eaf3;border-radius:10px;padding:12px;background:#fafcff}.panel img{width:100%;height:auto;background:white}.panel h4{margin:0 0 8px}.panel p{margin:5px 0;font-size:13px}.pass{color:#078258}.fail{color:#c23141}.pending{color:#778399}
    select{padding:9px;border:1px solid #cbd6e8;border-radius:8px;font:inherit}a{color:#315bea}.downloads{display:flex;gap:18px;flex-wrap:wrap}
    @media(max-width:900px){.metrics{grid-template-columns:repeat(2,1fr)}.panels{grid-template-columns:repeat(2,1fr)}main{padding:15px}header{padding:22px}}
    @media print{body{background:white}details{break-inside:avoid}.metrics{grid-template-columns:repeat(5,1fr)}}
    """
    blank_note = "本合成集的空白图不提供确定数值所需的信息；被迫单选时答对也可能只是猜中。" if summary["synthetic_only"] else "空白图答对需结合题干信息充分性解释。"
    quality_notice = ""
    audit = summary.get("quality_audit")
    if audit:
        quality_notice = '<section style="border:2px solid #c23141"><h2>数据质量复核：原始成绩暂勿用于结论</h2><p>'+esc(audit["message"])+'</p><p>受影响题目：'+esc(", ".join(audit["affected_item_ids"]))+'</p><p>以下表格保留全部原始输出，未删题、未覆盖模型回答。查看 <a href="quality-audit.json">质量复核记录</a> 与 <a href="quality-audit.md">技术检查说明</a>。</p></section>'
    content = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>视觉数学诊断 · {esc(summary['model'])}</title><style>{css}</style></head><body><main>
    <header><div class="badges"><span class="badge">{badge}</span><span class="badge">{source}</span></div><h1>视觉数学 · 图像依赖与反事实诊断</h1>
    <p>模型：{esc(summary['model'])} ｜ {summary['n_items']} 道原题 ｜ 已完成 {completed}/{planned} 次请求 ｜ 接口错误 {summary['api_errors']}</p>
    <p>累计返回用量：{tokens_display} Token（包含已记录的重复尝试；不等于账户余额）</p></header>
    {quality_notice}<div class="metrics">{metrics}</div>
    <p class="note">{"结果尚未齐全，以下仅显示已返回请求；请完成本轮后再解读。" if completed<planned else "本轮请求已全部返回；先检查原图能力，再看配对下降、改图反应和选项一致性。"} {"这些题来自少量模板，不能当作独立、代表性的数学基准样本。" if summary['synthetic_only'] else "结论范围限于当前选取的样本。"} {blank_note}</p>
    <section><h2>① 各条件成绩</h2>{bars}{table(["条件","完成/计划","答对","准确率","无效输出","接口错误","待运行"],acc_rows)}<p class="muted">无效/截断输出计错；接口失败和待运行不进入准确率分母。选项打乱有每题多次重复，不应当作独立题目。</p></section>
    <section><h2>② 同题配对：改变图片后差多少？</h2>{table(["对照条件","完成配对/计划","原图准确率","对照准确率","下降百分点","95% 区间","对→错","错→对"],pair_rows)}<p class="muted">下降为正表示成绩降低。区间按题目配对重采样；同模板题存在相关性，此处区间仅为探索展示，不作为正式显著性结论。</p></section>
    <section><h2>③ 改图与选项稳定性</h2><p>改图仍答旧答案：<b>{percent(summary['old_answer_rate'])}</b>（共同完成 {summary['counterfactual_completed_pairs']} 对）。原题答对的子集中：<b>{percent(summary['old_answer_rate_given_original_correct'])}</b>（{summary['original_correct_cf_pairs']} 对）。</p><p>选项内容一致性（按题平均）：<b>{percent(summary['macro_content_consistency'])}</b>。一致只表示选项内容相同，不代表答案一定正确。</p></section>
    <section><h2>④ 函数、平面几何、立体几何分别如何？</h2>{table(["专题","条件","完成/计划","准确率"],topic_rows)}</section>
    <section><h2>⑤ 逐题看图、看答案</h2><p class="muted">展开一道题即可对照四种实际输入图。改图参考答案由程序精确计算；独立前沿模型复核需另行执行。</p><label>专题筛选 <select id="topic-filter"><option value="">全部专题</option>{topic_options}</select></label>{''.join(item_cards)}</section>
    <section><h2>⑥ A/B/C/D 位置分布</h2>{table(["条件","位置","模型选择次数","同批标准答案次数","模型选择比例","标准答案比例"],position_rows)}<p class="muted">频率不均匀不自动证明位置偏好，应结合正确位置分布及同题选项打乱结果。</p></section>
    <section><h2>⑦ 待解释案例（最多 50 条）</h2>{table(["题目","条件","诊断标记","模型选择","参考答案"],case_rows)}<p class="muted">这些是筛查标签，不是已经确认的错误原因；切块后数字可能仍能读取，空白图也可能偶然猜对。</p></section>
    <section><h2>数据导出与解释范围</h2><div class="downloads"><a href="accuracy.csv">准确率 CSV</a><a href="paired.csv">配对下降 CSV</a><a href="permutations.csv">选项一致性 CSV</a><a href="cases.csv">案例 CSV</a><a href="trials.csv">逐次记录 CSV</a><a href="summary.json">汇总 JSON</a></div><ul>{''.join('<li>'+esc(w)+'</li>' for w in summary['warnings'])}</ul><p class="muted">费用预留是本地估计，不是实际账单；免费额度和费用以服务商控制台为准。报告内图片已嵌入，HTML 可以单独打开；CSV 下载链接需保留同目录文件。计划 ID：{esc(summary['plan_id'])}</p></section>
    </main><script>document.getElementById('topic-filter').addEventListener('change',function(){{document.querySelectorAll('.item').forEach(el=>{{el.hidden=Boolean(this.value)&&el.dataset.topic!==this.value;}});}});</script></body></html>"""
    path.write_text(content,encoding="utf-8")

