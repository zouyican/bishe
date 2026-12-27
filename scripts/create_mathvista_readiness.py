"""Create a local, no-model-call readiness package for a MathVista dataset."""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import textwrap
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from vme.schema import load_dataset
from vme.storage import file_hash, write_json


def _font(size: int, bold: bool = False):
    candidates = ([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\arialbd.ttf"] if bold
                  else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arial.ttf"])
    for candidate in candidates:
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _contact_sheets(items: list[dict], dataset: Path, out: Path, page_size: int = 50):
    thumb_w, thumb_h = 166, 118
    cell_w, cell_h = 190, 166
    cols = 5
    title_h = 48
    rows = (page_size + cols - 1) // cols
    title_font, label_font, text_font = _font(22, True), _font(13, True), _font(12)
    outputs = []
    for page_no, start in enumerate(range(0, len(items), page_size), 1):
        page_items = items[start:start+page_size]
        canvas = Image.new("RGB", (cols*cell_w+32, title_h+rows*cell_h+24), "#eef2f7")
        draw = ImageDraw.Draw(canvas)
        draw.text((16, 12), f"MathVista candidate images {start+1}-{start+len(page_items)} / {len(items)}",
                  fill="#17233c", font=title_font)
        for j, item in enumerate(page_items):
            x = 16 + (j % cols)*cell_w
            y = title_h + (j // cols)*cell_h
            draw.rounded_rectangle((x, y, x+cell_w-10, y+cell_h-8), radius=8,
                                   fill="white", outline="#c9d2df", width=1)
            image_path = dataset.parent/item["image"]
            with Image.open(image_path) as source:
                thumb = ImageOps.contain(ImageOps.exif_transpose(source).convert("RGB"), (thumb_w, thumb_h))
            paste_x = x+(cell_w-10-thumb.width)//2
            paste_y = y+5+(thumb_h-thumb.height)//2
            canvas.paste(thumb, (paste_x, paste_y))
            md = item.get("provenance", {}).get("source_metadata", {})
            source_label = md.get("source", "unknown")
            context = md.get("context", "unknown")
            draw.text((x+7, y+thumb_h+8), item["id"], fill="#14213d", font=label_font)
            draw.text((x+7, y+thumb_h+27), f"{source_label} | {context}"[:31], fill="#43536c", font=text_font)
            question = " ".join(item["question"].split())
            lines = textwrap.wrap(question, width=28)[:2]
            for line_no, line in enumerate(lines):
                draw.text((x+7, y+thumb_h+45+line_no*15), line, fill="#263247", font=text_font)
        target = out/f"contact-sheet-{page_no:02d}.jpg"
        canvas.save(target, format="JPEG", quality=88, optimize=True)
        outputs.append({"path": target.name, "sha256": file_hash(target), "first_row": start+1,
                        "last_row": start+len(page_items), "n_items": len(page_items)})
    return outputs


def build(dataset: Path, audit_dir: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    items = load_dataset(dataset)
    sources = collections.Counter()
    contexts = collections.Counter()
    languages = collections.Counter()
    choice_counts = collections.Counter()
    answers = collections.Counter()
    image_hash_groups = collections.defaultdict(list)
    question_choice_groups = collections.defaultdict(list)
    image_rows = []
    inventory_path = out/"item-inventory.csv"
    fields = ["item_id", "source_component", "image_context", "language", "question_text",
              "choices", "official_answer_content", "choice_count", "image_path", "image_sha256",
              "question_condition_review_status"]
    with inventory_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in items:
            md = item.get("provenance", {}).get("source_metadata", {})
            source, context, language = md.get("source", "unknown"), md.get("context", "unknown"), md.get("language", "unknown")
            path = dataset.parent/item["image"]
            digest = file_hash(path)
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                rgb = ImageOps.exif_transpose(image).convert("RGB")
                uniform = all(lo == hi for lo, hi in rgb.getextrema())
                width, height = rgb.size
            sources[source] += 1
            contexts[context] += 1
            languages[language] += 1
            choice_counts[len(item["choices"])] += 1
            answers[item["choices"][item["answer"]]] += 1
            image_hash_groups[digest].append(item["id"])
            question_key = " ".join(item["question"].split())
            question_choice_groups[hashlib.sha256(json.dumps([question_key,item["choices"]],ensure_ascii=False,
                                                              sort_keys=True).encode()).hexdigest()].append(item["id"])
            image_rows.append({"item_id":item["id"],"width":width,"height":height,
                               "uniform_image":uniform,"sha256":digest})
            writer.writerow({"item_id":item["id"],"source_component":source,"image_context":context,
                             "language":language,"question_text":item["question"],
                             "choices":" | ".join(item["choices"]),
                             "official_answer_content":item["choices"][item["answer"]],
                             "choice_count":len(item["choices"]),"image_path":item["image"],
                             "image_sha256":digest,"question_condition_review_status":"not independently reviewed"})
    duplicate_images = [ids for ids in image_hash_groups.values() if len(ids)>1]
    duplicate_inputs = [ids for ids in question_choice_groups.values() if len(ids)>1]
    audit_summary_path = audit_dir/"baseline-summary.json"
    audit = json.loads(audit_summary_path.read_text(encoding="utf-8")) if audit_summary_path.is_file() else {}
    sheets = _contact_sheets(items, dataset, out)
    report = {
        "created_at_utc":datetime.now(timezone.utc).isoformat(),
        "dataset_path":str(dataset.resolve()),"dataset_sha256":file_hash(dataset),"n_items":len(items),
        "candidate_set_status":"prepared candidate set; no independent text sufficiency labels assigned",
        "source_counts":dict(sorted(sources.items())),"context_counts":dict(sorted(contexts.items())),
        "language_counts":dict(sorted(languages.items())),"choice_count_distribution":dict(sorted(choice_counts.items())),
        "uniform_random_option_accuracy_expectation":sum(1/len(item["choices"]) for item in items)/len(items),
        "image_count":len(image_rows),"invalid_image_count":0,"uniform_image_count":sum(r["uniform_image"] for r in image_rows),
        "image_dimensions_min":{"width":min(r["width"] for r in image_rows),"height":min(r["height"] for r in image_rows)},
        "image_dimensions_max":{"width":max(r["width"] for r in image_rows),"height":max(r["height"] for r in image_rows)},
        "exact_duplicate_question_choice_groups":duplicate_inputs,
        "identical_image_groups":duplicate_images,
        "blank_input_duplicate_groups":audit.get("duplicate_blank_input_groups",[]),
        "numeric_option_baseline_eligible":audit.get("numeric_eligible"),
        "image_required_labels_filled":sum(item.get("image_required") is not None for item in items),
        "mathvista_950_present":any(item["id"]=="mathvista-950" for item in items),
        "inventory_path":inventory_path.name,"inventory_sha256":file_hash(inventory_path),
        "contact_sheets":sheets,"model_calls":0,
    }
    write_json(out/"readiness.json",report)
    md = ["# MathVista 293 题全量数据检查", "", "该目录用于用户运行前检查数据，不是论文结论。没有在此生成任何模型请求。", "",
          f"- 题目数：{len(items)}", f"- 数据文件 SHA-256：`{report['dataset_sha256']}`",
          f"- 图片：{len(image_rows)} 张，均可解码；纯色图片 {report['uniform_image_count']} 张。",
          f"- 选项数分布：`{dict(sorted(choice_counts.items()))}`",
          f"- 按各题选项数计算的均匀随机猜测正确率期望：{report['uniform_random_option_accuracy_expectation']:.2%}",
          f"- 来源分布：`{dict(sorted(sources.items()))}`",
          f"- 图像上下文分布：`{dict(sorted(contexts.items()))}`",
          f"- 完全重复的题干+选项组：{duplicate_inputs}",
          f"- 完全相同图像组：{duplicate_images}",
          f"- 空白输入重复组：{audit.get('duplicate_blank_input_groups', [])}",
          f"- 严格纯数字排序规则适用题数：{audit.get('numeric_eligible')}",
          "- `image_required` 仍未知。",
          "- MathVista 950 保留官方标签口径，后续另报排除勘误视图。",
          "- 完全相同图像组来自同一 FunctionQA 曲线供多道问题使用，应按同一图像簇解释统计，不能默认各题完全独立。",
          "", "## 检查入口", "", "- `item-inventory.csv`：题目、选项、参考答案、来源和图片哈希。",
          "- `contact-sheet-01.jpg` 至 `contact-sheet-06.jpg`：按题目 ID 查看全部图片缩略图。",
          "- `readiness.json`：机器可读清单和校验结果。"]
    (out/"README.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    return report


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--dataset",type=Path,required=True)
    parser.add_argument("--audit-dir",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    result=build(args.dataset,args.audit_dir,args.out)
    print(json.dumps({k:result[k] for k in ("n_items","source_counts","context_counts","choice_count_distribution",
                                            "uniform_image_count","exact_duplicate_question_choice_groups",
                                            "identical_image_groups","numeric_option_baseline_eligible","model_calls")},
                     ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
