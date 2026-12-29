# 新会话交接

更新：2026-12-27。MathVista 293 题候选集、Qwen4 50 题试跑和 Qwen3.7 共同 49 题试跑均已完成。当前重点是解释题干充分性与视觉信息依赖边界。

## 30 秒了解状态

这是一个已经真实跑过的视觉数学评测原型，不是训练项目。第一阶段工程和探索完成，下一阶段先做数据/协议可靠性再扩展正式实验。

- 一个公开 benchmark：MathVista testmini 的固定 20 题（函数 8、几何 12）。
- 两模型：Qwen4-Max 与 Qwen3.7-Plus，各同题 80 次请求；同属 Qwen 系列。
- 另完成合成题 168 次探索、14 次绘图修复补测及 2 次连通检查。
- 累计 741 次请求尝试、739 次 API 成功、738 次有效选项、487,544 Token。历史有 1 次截断，Qwen4 新批次对 mathvista-704/shuffled 的两次 HTTP 400 尝试属于同一个 trial。
- 本地预算台账累计预留 86 元，不是实际消费；Qwen3.7 上一轮按未折扣配置估算约 0.119136 元，不是账单。
- Qwen4 50 题计划的 200 个位置中有 199 个有效回包。Qwen3.7-Plus 共同 49 题计划 196/196 成功。

2026-12-27 状态补充：新增技术材料见 `docs/OPENING-TECHNICAL-EVIDENCE.md` 和 `docs/BULK-EVALUATION-RESEARCH-SCOPE.md`。MathVista 候选数据位于 `data/mathvista-math-targeted-293-v1/`，293 题、来源/图像哈希齐全，带空白复核表但 image_required 尚未复核。离线 pytest 为 44 passed，114 个第三方弃用警告；数据 validate 有效，audit 的严格纯数字排序基线适用于 96 题、空白图重复输入组为 0。MathVerse 已有图表理解研究和 text-only 条件，不得声称该方向首次；其数据许可与图片尚未核实。两款 Qwen 已各生成 879 trial、三条件的新计划，计划 ID 与零执行数写入实验登记。当前两份计划尚不能完整执行，配置保留单批、项目累计预留和 Token 上限。历史请求仍为 344，86 元为预留金额。无真实或 mock 模型调用。代码/文档提交 `bd55c4d`、`ff46389` 在本地，尚未推送。数据/运行/来源 ZIP 被 Git 忽略。

## 最少需要读的文件

50 题试跑状态：Qwen4-Max 原计划 200 个 trial 位置有 199 个有效回包，`mathvista-704/shuffled` 两次 HTTP 400。Qwen3.7 在共同 49 题、四条件计划完成 196/196 成功输出。共同 49 题条件准确率 Qwen4 为 43/49、35/49、35/49、36/49；Qwen3.7 为 44/49、33/49、31/49、44/49（原图、无图、白图、打乱图）。共同题随机猜测期望 24.5%，无图成绩高于此基线，原因待独立逐题复核。完整比较见 `artifacts/qwen4-qwen37-common49-final/`，分析见 `artifacts/qwen37-and-common49-analysis.md`。累计 registry 为 741 attempts、739 API successes、738 valid options、487,544 tokens。数据不能推广成完整 MathVista 成绩或总体模型排名。

排除 704 后的 Qwen3.7 计划：`runs/qwen37-mathvista-4condition-49-ex704-v1`，49 题、196 trial，已全部完成。`docs/MATHVISTA-PILOT-50.md` 有共同集比较命令。无图高分分析见 `docs/NO-IMAGE-RESULTS-INTERPRETATION.md`，原 50 题按选项数计算均匀随机正确期望约 24.4%，共同 49 题约 24.5%。文字题干充分性是待复核解释，未证实记忆/泄漏。

用户要求跳过独立文字充分性复核，继续全量数据准备。293 题 schema/image/hash/baseline 检查入口见 `docs/MATHVISTA-FULL293-READINESS.md` 和 `artifacts/mathvista-full293-readiness/`。293 张图片均有效、非纯色；发现三组共用函数图，应在统计中视为相关簇。下一批两模型各 200 trial 已冻结在 `docs/MATHVISTA-NEXT50.md`，等待用户检查全量 inventory/contact sheets 并启动。

方法文献核查见 `docs/RELATED-WORK-AND-METHOD-REVIEW.md`。MathVerse 2024 已对题目文本信息与视觉信息做多版本控制，且报告有模型无图得分更高。因此当前设计仍适合作为 MathVista pilot 的图像输入消融，但不能单独叫“是否读图”的充分测量。下一步先对共同 49 题盲于模型输出复核题干/选项是否能唯一解答，再按文字充分/图像必要/不确定分类分析配对分数。还需给 FunctionQA 和 puzzle 等少数题型补覆盖或收窄研究范围。DynaMath 2025 的可编程图像数值变体可作后续数学反事实设计参考。

The user requested a single command for all remaining questions. There are 243 candidate IDs after excluding the first Qwen4 50-ID batch. Sixteen of those IDs already had original/blank/shuffled outputs in earlier 20-item pilots, so the latest plans skip those conditions and request only no_image. The other 227 IDs get all four conditions. Each model has 924 new trials. The two manifests have identical IDs and skipped conditions. Run entry is `run-mathvista-all-remaining.cmd`. Combined with valid prior outputs and excluding 704, all 292 candidate IDs have the four conditions in both models. Local `project_max_cny=120`. Historical counters remain 741 attempts, 739 API successes, 738 valid options, 487,544 tokens. No new calls in preparation.

共同 49 题真正不含答案与模型结果的独立复核包在 `data/mathvista-50-exclude-704-v2/text-only-independent-review-packet.csv`，provenance 有哈希。已填的 `text-only-sufficiency-review.csv` 是非盲辅助初审，不可当作独立标注。

该表现有一版明确标记 `assistant_provisional_nonblind` 的辅助数学初审：文字充分 19、需要图像 25、不确定 5。因助手此前看过逐题模型结果，这不是盲审或最终标签。下一步应由独立复核者检查依据和不确定项，再与模型正确性配对分析。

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
The full missing-condition batch is complete. Qwen4-Max and Qwen3.7-Plus each have 924/924 successful valid outputs. Use `runs/qwen4-mathvista-allmissing-v3` and `runs/qwen37-mathvista-allmissing-v3` for the new reports. The report exporter now handles the 16 items with no original trial in the current batch. Combined registry totals are 2,589 attempts, 2,587 API successes, 2,586 valid options, and 1,577,284 tokens.


## 2026-12-27 ????????????

?????????????????????`artifacts/mathvista-full-combined-analysis.md` ??????????????????? `artifacts/mathvista-full-combined-summary.json`??????? `artifacts/mathvista-full-combined-trials.csv`?

?????? 292 ???293 ???? `mathvista-704`?? ?????????4?4 ??? ? Qwen4-Max/Qwen3.7-Plus????????????????API ????????????????Qwen4?261/292?196/292?196/292?215/292?Qwen3.7?261/292?198/292?203/292?225/292???????????? 22 ??????????????????????Qwen3.7 ???????????????????

??????????? MathVista ????????????????????????????????????????????????????????MathVerse ??????/???????????????????????????????????????????????????????????????????????????????????????????????????????????????????


## 2026-12-29 ????????

?????????MathVerse/DynaMath ????? MathVista 292 ??????????????? `docs/MATHVISTA-COUNTERFACTUAL-PILOT.md`?`configs/mathvista-counterfactual-candidates-v1.json` ? `artifacts/mathvista-counterfactual-candidates-v1.csv`??????????????????/???????????????????????????????????? trial ??? 0?
