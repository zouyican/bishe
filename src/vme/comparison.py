"""Compare frozen identical inputs under official and documented-exclusion views."""
from __future__ import annotations

import html
from pathlib import Path

from .planning import verify_plan
from .reporting import csv_write, paired_bootstrap, variant
from .storage import fingerprint, read_json, read_jsonl, write_json


def input_signature(trials, excluded_ids=()):
    # Inputs and reference mapping must agree, independent of model identity/run folder.
    fields = ("trial_id","item_id","dataset","condition","permutation","topic",
              "question","choices","option_order","correct_index","correct_content",
              "image_sha256","prompt")
    excluded_ids=set(excluded_ids)
    return fingerprint([{k:t[k] for k in fields} for t in sorted(trials,key=lambda x:x["trial_id"])
                        if t["item_id"] not in excluded_ids])


def compare_runs(run_dirs: list[Path], out: Path, errata: Path | None = None,
                 exclude_item_ids: set[str] | None = None):
    if not run_dirs:
        raise ValueError("At least one run is required")
    policy=read_json(errata) if errata else {"entries":[],"policy":"No documented exclusions supplied."}
    excluded={entry["item_id"] for entry in policy["entries"]
              if entry.get("action")=="exclude_in_diagnostic_view"}
    run_excluded=set(exclude_item_ids or ())
    if run_excluded:
        views=[("shared_items",run_excluded),
               ("shared_items_documented_exclusions",run_excluded|excluded)]
    else:
        views=[("official",set()),("documented_exclusions",excluded)]
    run_data=[]
    common_signature=None
    common_protocol=None
    for run_dir in run_dirs:
        manifest,trials=verify_plan(run_dir)
        if manifest.get("purpose"):
            raise ValueError("Review-purpose runs cannot be compared as capability evaluations")
        if policy.get("dataset") and any(t["dataset"]!=policy["dataset"] for t in trials):
            raise ValueError("Errata dataset does not match compared trials")
        signature=input_signature(trials,run_excluded)
        cfg=manifest["model"]
        protocol={"system_prompt":manifest["system_prompt"],"size":manifest["size"],"grid":manifest["grid"],
                  "temperature":cfg.get("temperature",0),"max_tokens":cfg.get("max_tokens",128),
                  "extra_body":cfg.get("extra_body",{})}
        if common_signature is not None and signature!=common_signature:
            raise ValueError("Run inputs differ; compare the same questions, image bytes, prompts and option mappings")
        if common_protocol is not None and protocol!=common_protocol:
            raise ValueError("Run prompt/decoding protocol differs; use matching configurations")
        common_signature,common_protocol=signature,protocol
        results=read_jsonl(run_dir/"results.jsonl")
        valid_ids={t["trial_id"] for t in trials}
        if any(r["trial_id"] not in valid_ids or r.get("plan_id")!=manifest["plan_id"] for r in results):
            raise ValueError("Results do not belong to the frozen run plan")
        latest={r["trial_id"]:r for r in results}
        run_data.append((run_dir,manifest,trials,latest))
    rows,pairs,consistency=[],[],[]
    for run_dir,manifest,trials,results in run_data:
        model=manifest["model"]["model"]
        for view,omit in views:
            ts=[t for t in trials if t["item_id"] not in omit]
            baseline={t["item_id"]:t for t in ts if t["condition"]=="original" and not t["permutation"]}
            for dim in ["all","topic"]:
                values=["all"] if dim=="all" else sorted({t["topic"] for t in ts})
                for value in values:
                    group=[t for t in ts if dim=="all" or t["topic"]==value]
                    for v in sorted({variant(t) for t in group}):
                        selected=[t for t in group if variant(t)==v]
                        done=[t for t in selected if results.get(t["trial_id"],{}).get("status")=="ok"]
                        correct=sum(results[t["trial_id"]]["correct"] for t in done)
                        rows.append({"run":run_dir.name,"model":model,"mock":manifest["model"]["provider"]=="mock",
                                     "view":view,"dimension":dim,"value":value,"variant":v,
                                     "planned":len(selected),"completed":len(done),"correct":correct,
                                     "invalid_answers":sum(results[t["trial_id"]].get("predicted_index") is None for t in done),
                                     "truncated_answers":sum(results[t["trial_id"]].get("parse_mode")=="truncated" for t in done),
                                     "api_errors":sum(results.get(t["trial_id"],{}).get("status")=="error" for t in selected),
                                     "pending":sum(t["trial_id"] not in results for t in selected),
                                     "accuracy":correct/len(done) if done else None})
            for cond in ("no_image","blank","shuffled","counterfactual"):
                targets=[t for t in ts if t["condition"]==cond and not t["permutation"]]
                if not targets:continue
                done=[t for t in targets if results.get(t["trial_id"],{}).get("status")=="ok" and
                      results.get(baseline[t["item_id"]]["trial_id"],{}).get("status")=="ok"]
                differences=[int(results[baseline[t["item_id"]]["trial_id"]]["correct"])-
                             int(results[t["trial_id"]]["correct"]) for t in done]
                low,high=paired_bootstrap(differences,manifest["seed"])
                pairs.append({"run":run_dir.name,"model":model,"view":view,"condition":cond,
                              "planned_pairs":len(targets),"completed_pairs":len(done),
                              "drop_pp":100*sum(differences)/len(done) if done else None,
                              "ci95_low_pp":low,"ci95_high_pp":high})
            comparisons=[t for t in ts if t["permutation"] and
                         results.get(t["trial_id"],{}).get("status")=="ok" and
                         results.get(baseline[t["item_id"]]["trial_id"],{}).get("status")=="ok" and
                         results[t["trial_id"]].get("predicted_content") is not None and
                         results[baseline[t["item_id"]]["trial_id"]].get("predicted_content") is not None]
            same=sum(results[t["trial_id"]]["predicted_content"]==
                     results[baseline[t["item_id"]]["trial_id"]]["predicted_content"] for t in comparisons)
            consistency.append({"run":run_dir.name,"model":model,"view":view,"valid_pairs":len(comparisons),
                                "content_equal_pairs":same,"pair_content_consistency":same/len(comparisons) if comparisons else None})
    result={"input_signature":common_signature,"protocol":common_protocol,
            "runs":[str(p.resolve()) for p in run_dirs],"errata":policy,
            "excluded_item_ids":sorted(excluded|run_excluded),"run_excluded_item_ids":sorted(run_excluded),
            "accuracy":rows,"paired":pairs,"option_consistency":consistency,
            "notes":["Missing API results remain pending; they are never counted as zero-accuracy model results.",
                     "Official and diagnostic scores are distinct views; exclusions are documented, not reference corrections.",
                     "Same-family models provide a model/version comparison, not independent model-family evidence.",
                     "Small, related pilot samples and duplicate blank inputs limit statistical independence."]}
    write_json(out/"comparison.json",result)
    csv_write(out/"accuracy.csv",rows)
    csv_write(out/"paired.csv",pairs)
    csv_write(out/"option-consistency.csv",consistency)
    _render(out/"comparison.html",result)
    return result


def _render(path,result):
    labels={"original":"原图","no_image":"不发送图片","blank":"白图","shuffled":"切块打乱","counterfactual":"改图",
            "shared_items":"共同样本","shared_items_documented_exclusions":"共同样本并排除已记录勘误",
            "original_permuted":"原图选项打乱","official":"官方标签口径","documented_exclusions":"排除已记录问题题目"}
    def table(headers,rows):
        return "<table><tr>"+"".join("<th>"+html.escape(h)+"</th>" for h in headers)+"</tr>"+"".join(
            "<tr>"+"".join("<td>"+html.escape(str(v))+"</td>" for v in r)+"</tr>" for r in rows)+"</table>"
    rows=[]
    for r in result["accuracy"]:
        if r["dimension"]!="all":continue
        score="待运行" if r["accuracy"] is None else f'{r["accuracy"]*100:.2f}%'
        rows.append([r["model"],labels.get(r["view"],r["view"]),labels.get(r["variant"],r["variant"]),
                     f'{r["completed"]}/{r["planned"]}',r["correct"],score,r["invalid_answers"],
                     r["truncated_answers"],r["api_errors"]])
    pair_rows=[[r["model"],labels.get(r["view"],r["view"]),labels.get(r["condition"],r["condition"]),
                f'{r["completed_pairs"]}/{r["planned_pairs"]}',"待运行" if r["drop_pp"] is None else f'{r["drop_pp"]:.2f}']
               for r in result["paired"]]
    issues="".join('<li><a href="'+html.escape(e["issue_url"],quote=True)+'">'+html.escape(e["item_id"])+'</a>：'+html.escape(e["reason"])+"</li>" for e in result["errata"]["entries"])
    text=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>固定同题模型对照</title>
    <style>body{{font:15px/1.7 system-ui,"Microsoft YaHei";max-width:1250px;margin:30px auto;padding:20px;color:#172440;background:#f3f6fc}}section{{background:white;padding:24px;border-radius:14px;margin:20px 0;overflow:auto}}table{{border-collapse:collapse;width:100%}}td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}th{{background:#edf3fc}}a{{color:#315bea}}.note{{padding:18px;background:#fff3d7}}</style>
    <h1>同一批题 · 模型对照</h1><p class="note">官方标签与问题题目排除视图同时保留。Issue 关闭不代表原始标签已修正；本页不改写标准答案。待运行不是零分。</p>
    <section><h2>成绩</h2>{table(["模型","统计口径","条件","完成/计划","正确数","准确率","无效输出","其中截断","接口错误"],rows)}<p>接口调用成功不代表答案格式有效；无效或截断输出按协议计错，接口失败不纳入准确率分母。</p></section>
    <section><h2>同题下降百分点</h2>{table(["模型","统计口径","条件","完成配对/计划","下降百分点"],pair_rows)}</section>
    <section><h2>公开问题记录</h2><ul>{issues}</ul><p>输入图片字节、题干、选项映射、系统提示词和可配置解码参数一致性已自动检查。跨 API 的内部处理不保证相同。</p></section>
    <section><h2>解释边界</h2><ul>{"".join("<li>"+html.escape(n)+"</li>" for n in result["notes"])}</ul><a href="comparison.json">完整 JSON</a> · <a href="accuracy.csv">成绩 CSV</a> · <a href="paired.csv">配对 CSV</a></section></html>"""
    path.write_text(text,encoding="utf-8")
