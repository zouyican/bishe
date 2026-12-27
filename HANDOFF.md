# 新会话交接

更新：2026-12-27。代码首版已提交，开题技术准备中新增 MathVista 293 题候选数据版本。继续暂停模型实验。

## 30 秒了解状态

这是一个已经真实跑过的视觉数学评测原型，不是训练项目。第一阶段工程和探索完成，下一阶段先做数据/协议可靠性再扩展正式实验。

- 一个公开 benchmark：MathVista testmini 的固定 20 题（函数 8、几何 12）。
- 两模型：Qwen4-Max 与 Qwen3.7-Plus，各同题 80 次请求；同属 Qwen 系列。
- 另完成合成题 168 次探索、14 次绘图修复补测及 2 次连通检查。
- 合计 344 次真实请求，249,933 Token；343 次有效选项、1 次截断，0 接口失败。
- 本地预算台账累计预留 86 元，不是实际消费；Qwen3.7 上一轮按未折扣配置估算约 0.119136 元，不是账单。
- 当前没有待助手自动启动的新调用。源码首版已形成 Git 提交；实验材料仍需清单和哈希关联，避免误以为被 Git 忽略的数据与回包已经纳入版本归档。

2026-12-27 状态补充：Git 提交 `68d6d6f` 已与 origin/main 对齐。新增内部技术材料 `docs/OPENING-TECHNICAL-EVIDENCE.md`、`docs/BULK-EVALUATION-RESEARCH-SCOPE.md`，20 题复核表见 `docs/image-necessity-review-template.csv`。MathVista testmini 候选数据位于 `data/mathvista-math-targeted-293-v1/`，共 293 题，含来源与图像哈希，并带 293 行空白复核表。它尚未经过模型评测，image_required 仍未复核。离线 pytest 为 44 passed，数据 validate 为 293 项有效。本地 audit 中严格纯数字排序基线适用于 96 题，空白图重复输入组为 0。MathVerse 已有图表理解研究与 text-only ablation，因此不要声称该方向首次；其数据许可和图像获取仍待核查。没有真实或 mock 模型调用，实验登记未改。Git 仍忽略 data/runs/artifacts，后续须通过清单与哈希关联实验材料。

## 最少需要读的文件

1. AGENTS.md：用户约束、调用分工、学校写作要求。
2. WORKS.md：完整阶段记录、工作范围、已知问题、下一阶段顺序。
3. docs/EXPERIMENT-REGISTRY.json：机器可读实验登记快照。
4. artifacts/mathvista-model-comparison/inspection-notes.md：最近两模型结果解释。

不必把整个聊天或所有 results.jsonl 再读一遍。要分析某个具体问题时才读取相应批次、题目或配置；不要输出 .env。

## 最近结果

### 原始 20 题，官方标签口径

| 条件 | Qwen4-Max | Qwen3.7-Plus |
|---|---|---|
| 原图 | 19/20 | 19/20 |
| 空白图 | 12/20 | 13/20 |
| 切块打乱图 | 15/20 | 16/20 |
| 原图选项打乱 | 19/20 | 19/20 |

### 排除官方已知问题题 950，19 题诊断口径

| 条件 | Qwen4-Max | Qwen3.7-Plus |
|---|---|---|
| 原图 | 19/19 | 19/19 |
| 空白图 | 11/19 | 13/19 |
| 切块打乱图 | 15/19 | 16/19 |
| 原图选项打乱 | 19/19 | 19/19 |

不能据此排名总体能力，当前原图题出现天花板。两模型 80 个对应请求中 73 个答案内容相同。各自一次选项排列中内容全部保持一致，但不能外推为完全没有位置偏好。

Qwen3.7 的 mathvista-737 空白图回包先指出缺少边长，后达到 128 Token 上限，没有有效选项；保留按原协议计错，不把它事后改判正确拒答。

## 必须记住的质量问题

- 合成绘图在 y=x 角点重复端点时漏线，已经修复并补测两题；旧结果保留。
- 合成干扰项存在选第二小数字即可得 22/24 的捷径，已加入本地规则基线；旧合成题不作正式研究证据。
- MathVista 950 的题图和 positive 标签问题已在官方 Issue #12 记录，维护者说明当前版为一致性保留。不得擅自改标签；保留双口径。
- MathVista-661 与 308 的空白图输入完全相同，存在统计相关性。
- 当前 20 题的 image_required=null，尚未做独立复核；不可根据模型对错直接填标签。
- 公开题没有数学反事实测试；合成题改图不等于已经构建最终公开诊断集。

## 下一步已对齐的顺序

1. 先整理代码版本、实验登记、来源与勘误，不覆盖已执行记录。
2. 独立复核 20 题的图像必要性、题干充分性、标签和不确定项。尽量用有依据的计算与独立模型复核，模型调用仍由用户启动。
3. 明确正式输出/判分协议，特别是截断、无效输出和信息不足。改协议时新建实验，不能改历史成绩。
4. 接第二个独立公开数学基准，核对许可、参考答案和与 MathVista 的来源重叠。
5. 建设可计算、可独立复核的反事实子集，再决定正式题量与重复次数。

不要继续堆同类简单模板或为凑满旧计划补发请求；不要立即再跑一遍已完成的 160 次公开题。

## 运行与查看

- 项目：D:/Projects/visual-math-eval；PowerShell；Python .venv/Scripts/python.exe。
- 启动界面：start-dashboard.cmd；浏览器 http://127.0.0.1:8501。
- 当前通俗分析：artifacts/mathvista-model-comparison/inspection.html。
- 当前双口径表：artifacts/mathvista-model-comparison/comparison.html。
- 逐题报告：runs/qwen-mathvista-pilot-01/reports/report.html 和 runs/qwen37-mathvista-pilot-01/reports/report.html。
- 离线比较重建：vme compare；详细命令见 docs/SECOND-MODEL.md。
- Key 在本地 .env，禁止输出；通用 Key 非 Token Plan 专属 Key。
- Qwen3-VL 未执行计划已归档；不要使用旧 qwen3vl 运行命令。
- Qwen3.7 支持视觉、关闭思考，但官方价格页标免费额度为无；账号余额和当前价格以用户控制台为准。
- 不保证在线模型在 2027 年 4 月仍可用，正式批次应考虑快照与保存全部实验材料。

## 新会话的第一条建议

核对当前文件与登记是否一致，简要复述阶段和约束，然后执行用户指定的下一步。用户如果只问状态就不要自行启动新实验。
