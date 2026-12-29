"""Export verified local results as UTF-8 Markdown and a self-contained DOCX.

Uses only the standard library. No API calls and no changes to raw experiments.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts'
STEM = 'mathvista-current-results-2026-12-27'
SUMMARY_PATH = ARTIFACTS / 'mathvista-full-combined-summary.json'
CSV_PATH = ARTIFACTS / 'mathvista-full-combined-trials.csv'
MODELS = ('qwen4-max', 'qwen3.7-plus')
NAMES = {'qwen4-max': 'Qwen4-Max', 'qwen3.7-plus': 'Qwen3.7-Plus'}
CONDS = ('original', 'no_image', 'blank', 'shuffled')
CN = dict(zip(CONDS, ('原图', '无图', '白图', '打乱图')))
CONTEXT_CN = {
    'geometry diagram': '几何图', 'function plot': '函数图',
    'puzzle test': '图形谜题', 'table': '表格', 'abstract scene': '抽象场景',
    'line plot': '折线图', 'scientific figure': '科学插图',
    'bar chart': '柱状图', 'violin plot': '小提琴图',
}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def pct(v):
    return f'{100 * v:.1f}%'


def score(a):
    return f"{a['correct']}/{a['n']}（{pct(a['accuracy'])}）"


def main():
    summary = read_json(SUMMARY_PATH)
    registry = read_json(ROOT / 'docs/EXPERIMENT-REGISTRY.json')
    rows = list(csv.DictReader(CSV_PATH.open(encoding='utf-8-sig', newline='')))
    assert summary['primary_n_items'] == 292
    assert len(rows) == 2336
    assert len({(r['model'], r['item_id'], r['condition']) for r in rows}) == 2336
    assert len({r['item_id'] for r in rows}) == 292
    assert all(r['item_id'] != 'mathvista-704' for r in rows)
    for model in MODELS:
        for c in CONDS:
            matching = [r for r in rows if r['model'] == model and r['condition'] == c]
            a = summary['models'][model]['accuracy'][c]
            assert len(matching) == a['n'] == 292
            assert sum(r['correct'] == 'True' for r in matching) == a['correct']
            assert sum(r['valid_option'] == 'True' for r in matching) == a['valid_option_outputs']
    totals = registry['totals']
    assert totals['api_successes'] == totals['valid_option_outputs'] + totals['invalid_outputs']

    dataset_path = ROOT / 'data/mathvista-math-targeted-293-v1/items.jsonl'
    items = {x['id']: x for x in (json.loads(s) for s in dataset_path.read_text(encoding='utf-8').splitlines() if s)}
    ids = sorted({r['item_id'] for r in rows})
    sources = Counter(items[i]['provenance']['source_metadata']['source'] for i in ids)
    clusters = {}
    for i in ids:
        h = items[i]['provenance']['image_sha256']
        clusters.setdefault(h, []).append(i)
    repeated = [v for v in clusters.values() if len(v) > 1]

    blocks = []

    def para(text):
        blocks.append(('p', text))

    def head(text, level=1):
        blocks.append(('h', level, text))

    def bullet(text):
        blocks.append(('b', text))

    def table(headers, values):
        blocks.append(('t', headers, [[str(c) for c in row] for row in values]))

    blocks.append(('title', '视觉数学评测：当前数据与阶段性结论'))
    para('MathVista 292 题 · 四种输入条件 · Qwen4-Max / Qwen3.7-Plus')
    para('数据截止：2026 年 12 月 27 日。用途：实验结果整理、学习与导师讨论的辅助材料；并非正式开题报告或论文正文。')

    head('一、当前已经得到什么结论')
    para('在当前固定子集中，两模型原图条件均答对 261/292 题，准确率为 89.4%；移除图片后降至 67.1% 和 67.8%，下降约 22 个百分点。因此，当前协议下的图像输入对部分题目的作答结果具有明显影响，不能仅用文字输入成绩代替原图成绩。')
    para('切块打乱同样降低两模型的整体成绩：Qwen4-Max 降低 15.8 个百分点，Qwen3.7-Plus 降低 12.3 个百分点。打乱图仍保留局部图形、数字和文字，当前结果描述的是对这一具体空间扰动的敏感性，不能推广为对所有图像扰动的鲁棒性结论。')
    para('无图成绩高于按选项数计算的均匀随机猜测期望，说明均匀随机猜测不足以解释整体表现。但这不能证明每道无图答对的题都能仅凭题干唯一求解，也不能证明存在背题、泄漏或作弊。题干充分性、选项线索、数学知识、先验偏好和公开数据暴露都仍是待区分的解释。')
    para('现有成果可作为开题阶段的实验可行性与初步现象证据：已实现可运行的评测系统，并获得同一子集上的双模型配对数据。课题题目中的“多基准”和“图像反事实”仍有后续工作；当前仅完成一个公开基准的子集消融，公开题尚未执行答案随图像改变的数学反事实实验。')

    head('二、样本、条件与计分口径')
    table(['项目', '当前口径'], [
        ['数据集', 'MathVista testmini 中的 math-targeted 选择题候选子集'],
        ['候选与主分析', '候选 293 题，整体排除 mathvista-704 后主分析 292 题'],
        ['模型', 'Qwen4-Max 与 Qwen3.7-Plus；同属 Qwen 系列'],
        ['配对规模', '292 题 × 4 条件 × 2 模型 = 2336 条去重结果'],
        ['题目数量', '292 个不同题目；2336 是题目—条件—模型记录数'],
        ['评分', '匹配官方参考选项；无效格式或截断按既定协议计错'],
        ['独立图像必要性复核', '未完成；非盲辅助初审不作为最终标签'],
        ['公开题数学反事实', '尚未执行；白图、无图和切块打乱属于输入消融/扰动'],
    ])
    table(['条件', '实际输入与解释'], [
        ['原图 original', '题干、选项和原始图像。'],
        ['无图 no_image', '仅题干和选项，不发送图片。'],
        ['白图 blank', '题干、选项和白色图片；仍有图片输入。'],
        ['打乱图 shuffled', '题干、选项和 4×4 切块打乱图；保留局部信息。'],
    ])
    para('合并规则：先按 trial_id 关联冻结试验与输出，再按“模型、题目、条件”选取一次记录；补缺批次优先，其次为 49/50 题批次，最后为早期 pilot。同一批次的重复位置按既有脚本保留首条记录，不按正确性挑选。同题其他选项排列或历史重复记录不增加题目数量。')
    para('准确率 = 正确题数 ÷ 当前条件全部 292 题；差值 = 当前条件准确率 − 原图准确率，单位为百分点。API 成功只说明接口返回成功，不能等同于格式有效或解题正确。')

    head('三、总体准确率与不确定性')
    table(['模型', '原图', '无图', '白图', '打乱图'], [
        [NAMES[m], *[score(summary['models'][m]['accuracy'][c]) for c in CONDS]]
        for m in MODELS
    ])
    table(['模型', '条件', '准确率', 'Wilson 95% 区间'], [
        [NAMES[m], CN[c], pct(summary['models'][m]['accuracy'][c]['accuracy']),
         '—'.join(pct(v) for v in summary['models'][m]['accuracy'][c]['wilson_95ci'])]
        for m in MODELS for c in CONDS
    ])
    baseline = summary['models'][MODELS[0]]['random_guess_expected_accuracy']
    para(f'主分析题目的均匀随机猜测期望为 {pct(baseline)}，按每道题 1/选项数后取平均计算，并非所有题都按四选一处理。这只是简单概率参照，不是实测的文本基线或最强非视觉基线。')
    para('两模型原图总正确数相同，不代表逐题答案相同，也不足以认定总体能力相等。无图相差 2 题、白图相差 7 题、打乱图相差 10 题，均先作为该子集的描述性差异，不据此宣布某模型全面更强。')

    head('四、同题配对变化')
    table(['模型', '原图→条件', '对→错', '错→对', '差值（百分点）', '配对 bootstrap 95% 区间'], [
        [NAMES[m], CN[c], p['original_correct_condition_wrong'], p['original_wrong_condition_correct'],
         f"{p['original_to_condition_pp']:+.1f}",
         f"[{p['bootstrap_95ci_pp'][0]:+.1f}, {p['bootstrap_95ci_pp'][1]:+.1f}]"]
        for m in MODELS for c in CONDS[1:]
        for p in [summary['models'][m]['paired'][c]]
    ])
    para('例：Qwen4-Max 从原图切换到无图，73 题由对变错，8 题由错变对，净减少 65 道正确答案。Qwen3.7-Plus 对应为 70 题和 7 题，净减少 63 道正确答案。配对变化比单看两个百分数更清楚地展示了哪些正确性发生改变。')
    para('配对区间来自已有汇总中的 10000 次按题目重采样；这些区间全部位于零以下，支持该子集上的下降现象。不过样本并非独立随机抽取，且存在重复图片簇，因此不能把这些区间当作对整个 MathVista 或全部视觉数学任务的严格总体推断。')
    para('早期共同 49 题中，Qwen3.7-Plus 原图与打乱图均为 44/49。完整 292 题中则为 261/292 与 225/292，下降 12.3 个百分点。本文件采用后者；不能将小样本中“总分相同”的现象沿用为全量结论。')

    head('五、题型分组与样本构成')
    contexts = sorted(summary['grouping_metadata']['context_counts'], key=lambda g: -summary['grouping_metadata']['context_counts'][g])
    for m in MODELS:
        head(NAMES[m] + '：按图像上下文分组', 2)
        table(['图像上下文', '题数', '原图正确', '无图正确', '白图正确', '打乱正确'], [
            [CONTEXT_CN.get(g, g), summary['grouping_metadata']['context_counts'][g],
             *[summary['models'][m]['by_context'][g][c]['correct'] for c in CONDS]]
            for g in contexts
        ])
    para('表内四个条件列均为正确题数，分母是该行题数。几何图为 201/292（68.8%），因此总体分数主要受到几何题表现影响。函数图 33 题、图形谜题 21 题、表格 13 题；其余类别较少，尤其 1—3 题的小组只适合列举，不适合稳定比较。')
    para('几何图中，无图仍答对 158/201 与 155/201；函数图则分别从 31/33 降到 15/33 与 20/33；表格由 13/13、12/13 降到 4/13、6/13。这些差异提示后续应按信息承载方式分层，而不能只用一个总体分数解释图像作用。类别本身仍不能替代逐题的图像必要性标签。')
    head('组成来源分布', 2)
    table(['MathVista 内部来源', '主分析题数'], sorted(sources.items(), key=lambda kv: (-kv[1], kv[0])))
    para('这些是 MathVista 的组成来源，不是本项目已完成多个独立 benchmark 的证据。')

    head('六、接口完成、格式有效与截断')
    table(['模型', '条件', 'API 成功', '有效选项', '无效/截断', '正确'], [
        [NAMES[m], CN[c], '292/292', f"{a['valid_option_outputs']}/292", a['invalid_or_truncated'], a['correct']]
        for m in MODELS for c in CONDS for a in [summary['models'][m]['accuracy'][c]]
    ])
    para('主分析 2336 条记录均成功返回接口响应。其中 Qwen4-Max 有效选项 1166/1168，另有 2 条无效/截断；Qwen3.7-Plus 有效选项 1145/1168，另有 23 条无效/截断。全部按当前协议计错，没有删除它们来提高准确率。')
    para('Qwen3.7-Plus 的 mathvista-737/blank 曾指出图片缺少信息，随后达到输出长度上限，没有形成有效选项。它属于接口成功但截断的输出，不能事后改成正确拒答。其他无效位置与对应解析状态保留在逐题审计表中。')
    table(['最近补缺批次', 'API 成功', '有效选项', '无效/截断', '返回 Token'], [
        [NAMES[m], f"{r['api_successes']}/{r['planned_trials']}", r['valid_option_outputs'], r['invalid_outputs'], f"{r['total_tokens']:,}"]
        for m in MODELS for r in registry['runs']
        if r['run_dir'] == ('runs/qwen4-mathvista-allmissing-v3' if m == MODELS[0] else 'runs/qwen37-mathvista-allmissing-v3')
    ])
    para(f"项目全部历史登记合计：{totals['attempts']:,} 次请求尝试，{totals['api_successes']:,} 次 API 成功，{totals['valid_option_outputs']:,} 条有效选项，{totals['invalid_outputs']} 条无效/截断，{totals['total_tokens']:,} Token。这个口径还包括合成探索、连通检查及历史重复记录，不能与本次 2336 条去重主分析记录混用。Token 数量也不等于实际账单。")

    head('七、排除项、官方勘误和数据相关性')
    bullet('mathvista-704：早期 Qwen4 打乱图请求两次 HTTP 400，原因未确定。主分析对两个模型整体排除该题；该排除用于构造完整共同集合，属于技术性缺失处理，不是依据答对与否筛选。原始请求仍保留。')
    bullet('mathvista-950：按官方参考标签保留在 292 题主分析中。根据 configs/errata-mathvista.json 和官方 Issue #12，另提供排除该题后的 291 题诊断视图；没有替换官方答案。')
    table(['排除 950 的诊断视图', '原图', '无图', '白图', '打乱图'], [
        [NAMES[m], *[score(summary['diagnostic_without_mathvista_950'][m][c]) for c in CONDS]]
        for m in MODELS
    ])
    para('排除 950 后，原图到无图、白图及打乱图的整体下降方向保持一致。单道已知问题不能解释总体条件差异；但仍需要报告双口径，避免将已知标签问题掩盖在总分中。')
    para(f'主分析中发现 {len(repeated)} 组不同题目共享同一张原始图片：' + '；'.join('、'.join(v) for v in repeated) + '。保留这些题，但统计解释中承认它们可能存在相关性；没有实施图片簇 bootstrap。')

    head('八、结论可以说到哪里')
    table(['证据层次', '当前可以成立的表述'], [
        ['已经观察到', '固定子集与当前协议下，两模型移除图像、白图和打乱图条件的总准确率均低于原图。'],
        ['已经观察到', '图像条件影响大小随模型和图像上下文而变化；无图与白图不能合并理解。'],
        ['尚不能确定', '每道题是否必须读图、模型实际使用了哪条视觉证据，以及无图正确的具体原因。'],
        ['尚不能声称', '训练数据泄漏、背题、作弊、两个模型总体排名，或对完整 MathVista 的官方成绩。'],
        ['后续目标', '多个独立基准、盲审标签与数学有效的反事实子集。'],
    ])
    para('局限一：候选子集含较多几何选择题，样本结构并不代表所有数学视觉任务。局限二：两个模型来自同一系列，不能外推到其他厂商或模型家族。局限三：每题每条件只保留一次输出，没有多次独立采样，不能估计调用波动。')
    para('局限四：结果由多个历史批次补齐，部分配对输入在不同时间调用；在线模型别名、接口状态和历史配置应随冻结材料一并检查。局限五：当前输出长度限制下，截断和格式遵从会影响最终准确率，测到的是端到端表现，不能完全分离感知、推理和输出格式能力。')
    para('局限六：用户尚未完成独立的文字充分性与图像必要性复核；不能把看过模型答案后的辅助判断用于确认模型是否必须看图。局限七：消融图片不保证形成数学上有效、答案唯一的新问题，当前消融也不是已验证的数学反事实。')

    head('九、对开题准备的实际意义与下一步')
    para('工程可行性：已经具备在线 API 调用、冻结计划、断点留痕、条件输入生成、选项评分、无效输出统计、去重合并及报告导出能力。上一轮离线自动化检查记录为 49 passed；本次仅离线导出文件并核对数据，没有新增模型请求。')
    para('研究可行性：本次数据呈现了约 22 个百分点的无图下降，以及题型间不同程度的变化，足以提出可以继续检验的问题：哪些视觉信息对答案真正必要？空间布局破坏会怎样影响结果？数学有效的参数变动能否促使模型更新答案？这些是后续研究问题，不能写成已完成结论。')
    para('当前可交代的工程工作包括：区分不发图片与发送白图、同题条件配对、拆分接口成功与格式有效、保存图片哈希与来源、保留已知问题题的双口径诊断，以及让每个统计量可追溯到冻结运行。是否构成学术创新需结合文献与后续实验判断。')
    bullet('先独立复核小规模题目的文字充分性、图像必要性、答案唯一性与不确定项；复核时屏蔽模型输出。')
    bullet('为可计算的函数、几何或图表题设计改变图像数值且新答案唯一的反事实；保留生成参数和验证证据。')
    bullet('接入第二个独立视觉数学基准，先核对许可、数据版本与来源重叠，再冻结计划。')
    bullet('若要调整输出上限或允许信息不足，应提前定义统一的新协议并新建版本；现有历史分数保持原口径。')
    para('相关工作线索：MathVista（arXiv:2310.02255）、MathVerse（arXiv:2403.14624）、DynaMath（arXiv:2411.00836）。项目已有文献核查材料为 docs/RELATED-WORK-AND-METHOD-REVIEW.md。MathVerse 已做文本/视觉信息控制，因此不应声称本项目首次研究模型是否看图。以上是已有项目文献记录，本次未重新联网核查或补充引用。')

    head('十、数据追溯与文件说明')
    para('本文主表由本地机器可读汇总生成，生成前逐模型、逐条件核对 CSV 中的正确数、有效选项数、题目数量和去重唯一键。Word 与 Markdown 均从同一份段落和表格内容导出。')
    for name in [
        'artifacts/mathvista-full-combined-summary.json',
        'artifacts/mathvista-full-combined-trials.csv',
        'docs/EXPERIMENT-REGISTRY.json',
        'configs/errata-mathvista.json',
        'scripts/build_full_combined_analysis.py',
        'scripts/export_current_results_documents.py',
    ]:
        bullet(name)
    para('源运行目录（每个目录保留 manifest.json、trials.jsonl、results.jsonl）：')
    for m in MODELS:
        for p in summary['raw_run_accounting'][m]:
            bullet(p)
    para('官方问题说明：https://github.com/lupantech/MathVista/issues/12')
    para('说明：本文汇总主要统计与结论，不复制全部原始模型响应；完整 2336 条记录在逐题审计 CSV 中。原始结果、官方答案与冻结计划未修改。')

    md_parts = []
    for b in blocks:
        if b[0] == 'title':
            md_parts.append('# ' + b[1])
        elif b[0] == 'h':
            md_parts.append('#' * (b[1] + 1) + ' ' + b[2])
        elif b[0] == 'p':
            md_parts.append(b[1])
        elif b[0] == 'b':
            md_parts.append('- ' + b[1])
        elif b[0] == 't':
            def clean(t):
                return str(t).replace('|', '\\|').replace('\n', '<br>')
            md_parts.append('\n'.join([
                '| ' + ' | '.join(clean(c) for c in b[1]) + ' |',
                '| ' + ' | '.join('---' for _ in b[1]) + ' |',
                *['| ' + ' | '.join(clean(c) for c in r) + ' |' for r in b[2]],
            ]))
    md_text = '\n\n'.join(md_parts) + '\n'
    md_path = ARTIFACTS / (STEM + '.md')
    docx_path = ARTIFACTS / (STEM + '.docx')
    assert '\ufffd' not in md_text
    assert '????' not in md_text
    md_path.write_text(md_text, encoding='utf-8')
    make_docx(blocks, docx_path)

    with ZipFile(docx_path) as archive:
        assert archive.testzip() is None
        for n in archive.namelist():
            if n.endswith('.xml') or n.endswith('.rels'):
                ET.fromstring(archive.read(n))
        docroot = ET.fromstring(archive.read('word/document.xml'))
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        doc_text = ''.join(e.text or '' for e in docroot.findall('.//w:t', ns))
        for b in blocks:
            content = [b[1]] if b[0] in ('p', 'b', 'title') else ([b[2]] if b[0] == 'h' else [*b[1], *[cell for row in b[2] for cell in row]])
            assert all(s in doc_text for s in content)
        assert '\ufffd' not in doc_text
    print(json.dumps({
        'created': [str(docx_path), str(md_path)],
        'file_sizes': {p.name: p.stat().st_size for p in (docx_path, md_path)},
        'verified_records': len(rows), 'verified_items': 292,
        'tables': sum(b[0] == 't' for b in blocks),
        'docx_xml_and_content_verified': True,
    }, ensure_ascii=True, indent=2))


def make_docx(blocks, path):
    ns = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

    def run(t, bold=False):
        props = '<w:rPr><w:b/></w:rPr>' if bold else ''
        return f'<w:r>{props}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'

    def paragraph(t, style='Normal'):
        return f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>{run(t)}</w:p>'

    def xml_table(headers, values):
        width = 9800 // len(headers)
        grid = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{width}"/>' for _ in headers) + '</w:tblGrid>'
        parts = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>']
        for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            parts.append(f'<w:{k} w:val="single" w:sz="4" w:color="CDD5DF"/>')
        parts.append('</w:tblBorders><w:tblCellMar><w:top w:w="85" w:type="dxa"/><w:left w:w="90" w:type="dxa"/><w:bottom w:w="85" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar></w:tblPr>' + grid)
        for index, row in enumerate([headers, *values]):
            hdr = '<w:tblHeader/>' if index == 0 else ''
            parts.append(f'<w:tr><w:trPr>{hdr}<w:cantSplit/></w:trPr>')
            for cell in row:
                shade = '<w:shd w:fill="E8EEF7"/>' if index == 0 else ''
                parts.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/><w:vAlign w:val="center"/>{shade}</w:tcPr>')
                parts.append('<w:p><w:pPr><w:pStyle w:val="TableText"/></w:pPr>' + run(str(cell), index == 0) + '</w:p></w:tc>')
            parts.append('</w:tr>')
        parts.append('</w:tbl><w:p><w:pPr><w:spacing w:after="40"/></w:pPr></w:p>')
        return ''.join(parts)

    body = []
    for b in blocks:
        if b[0] == 'title':
            body.append(paragraph(b[1], 'Title'))
        elif b[0] == 'h':
            body.append(paragraph(b[2], 'Heading1' if b[1] == 1 else 'Heading2'))
        elif b[0] == 'p':
            body.append(paragraph(b[1]))
        elif b[0] == 'b':
            body.append(paragraph('• ' + b[1]))
        elif b[0] == 't':
            body.append(xml_table(b[1], b[2]))
    body.append('<w:sectPr><w:headerReference w:type="default" r:id="rIdHeader"/><w:footerReference w:type="default" r:id="rIdFooter"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1020" w:bottom="1134" w:left="1020" w:header="567" w:footer="567"/><w:cols w:space="720"/></w:sectPr>')
    document = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>{"".join(body)}</w:body></w:document>'
    styles = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{ns}">
 <w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="宋体"/><w:sz w:val="21"/><w:lang w:val="zh-CN" w:eastAsia="zh-CN"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/><w:widowControl/></w:pPr></w:pPrDefault></w:docDefaults>
 <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
 <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="180" w:after="240"/></w:pPr><w:rPr><w:rFonts w:eastAsia="微软雅黑"/><w:b/><w:color w:val="17365D"/><w:sz w:val="36"/></w:rPr></w:style>
 <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="260" w:after="130"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:rFonts w:eastAsia="微软雅黑"/><w:b/><w:color w:val="17365D"/><w:sz w:val="28"/></w:rPr></w:style>
 <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="180" w:after="100"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:rFonts w:eastAsia="微软雅黑"/><w:b/><w:sz w:val="24"/></w:rPr></w:style>
 <w:style w:type="paragraph" w:styleId="TableText"><w:name w:val="Table Text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="20" w:line="260" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="18"/></w:rPr></w:style>
</w:styles>'''
    types = '''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/><Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>'''
    word_rels = '''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/><Relationship Id="rIdHeader" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/><Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>'''
    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    core = f'''<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>视觉数学评测：当前数据与阶段性结论</dc:title><dc:description>基于本地冻结结果的辅助分析材料</dc:description><dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified></cp:coreProperties>'''
    app = '''<?xml version="1.0" encoding="UTF-8"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>Visual Math Eval</Application></Properties>'''
    header = f'''<?xml version="1.0" encoding="UTF-8"?><w:hdr xmlns:w="{ns}"><w:p><w:pPr><w:jc w:val="right"/></w:pPr><w:r><w:rPr><w:sz w:val="16"/><w:color w:val="666666"/></w:rPr><w:t>MathVista · 阶段性结果辅助分析 · 2026-12-27</w:t></w:r></w:p></w:hdr>'''
    footer = f'''<?xml version="1.0" encoding="UTF-8"?><w:ftr xmlns:w="{ns}"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t>第 </w:t></w:r><w:fldSimple w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple><w:r><w:t> 页</w:t></w:r></w:p></w:ftr>'''
    settings = f'''<?xml version="1.0" encoding="UTF-8"?><w:settings xmlns:w="{ns}"><w:defaultTabStop w:val="420"/><w:compat/></w:settings>'''
    with ZipFile(path, 'w', compression=ZIP_DEFLATED) as z:
        for name, content in {
            '[Content_Types].xml': types, '_rels/.rels': rels,
            'word/document.xml': document, 'word/styles.xml': styles,
            'word/_rels/document.xml.rels': word_rels,
            'word/settings.xml': settings, 'word/header1.xml': header,
            'word/footer1.xml': footer, 'docProps/core.xml': core,
            'docProps/app.xml': app,
        }.items():
            z.writestr(name, content.encode('utf-8'))


if __name__ == '__main__':
    main()
