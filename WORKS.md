# 项目阶段记录与工作对齐

更新日期：2026-12-27。项目目录：D:/Projects/visual-math-eval。

新会话先读 AGENTS.md 和 HANDOFF.md，再按本文与实验登记接续。当前暂停追加实验，继续完成开题技术准备与图像必要性独立复核。

本文件是协作内部状态记录，不是开题报告、论文正文或正式研究结论。后续以本文件、冻结实验计划和原始回包对齐进展。

## 当前定位

题目：《视觉数学多基准评测与图像反事实鲁棒性分析》。

第一阶段已完成：可运行评测系统原型、合成题探索、一个公开基准的两模型同题试运行。

当前成果是“真实运行过的研究型 Demo / 工程原型”。尚未完成多公开基准正式实验、可靠公开题反事实集或论文。软件已经能提供实质演示，数据与协议仍需完善。

使用已经训练好的在线视觉模型做题，没有训练或微调模型，没有购买 GPU 或服务器。

## 已约定的条件

| 条件 | 当前约定 |
|---|---|
| 资源 | Windows 轻薄本，本地处理数据/图像/统计，在线 API 推理 |
| 数据 | 使用公开数据，没有导师提供的内部测试集 |
| 模型 | Qwen4-Max、Qwen3.7-Plus，目前同属 Qwen 系列 |
| 预算 | 用户可接受总成本不超过 100 元，先小规模探索 |
| 服务 | 百炼通用 Key＋普通按量 API/符合条件的模型免费额度 |
| Token Plan | 用户提供的个人版条款禁止批量评测脚本，不用于本项目 |
| 真实调用 | 助手准备代码、数据与计划；用户启动真实模型评测 |
| 复核 | 程序计算＋独立模型辅助，保留依据，无法确认的样本记录/排除 |
| 写作 | 学校禁止直接用生成式 AI 撰写开题/中期/论文；学生独立撰写，助手做学习、检索、技术与数据辅助 |
| 开题 | 学院通知为 2027-01-05—08，具体以系统为准；2027-01-04 前完成导师签字等材料 |
| 后续时间 | 用户预计论文工作到 2027 年 4 月；具体中期/终稿/答辩节点尚未确认 |

没有登录用户控制台查询真实余额或账单；不保证任何在线模型持续可用到 2027 年 4 月。

## 工程完成情况

| 模块 | 状态与实际能力 |
|---|---|
| 独立项目与环境 | 已有 .venv、模块化 Python 代码、CLI、PowerShell/CMD 启动和依赖说明 |
| 本地界面 | 已能查看数据、准备计划、免费模拟、浏览结果；真实调用由终端显式启动 |
| 数据规范 | JSONL、题目 ID、选项/参考答案、图片、元数据与验证字段检查 |
| 公开数据适配 | MathVista testmini 的 20 道公开题及官方原图，记录来源、版本与文件哈希 |
| 图像对照 | 原图、白图、4×4 切块打乱，固定画布、随机种子和图片字节 |
| 选项排列 | 显示位置与答案内容映射；公开试运行每题一次非恒等排列 |
| 数学改图 | 仅合成子集：改变函数斜率、三角形/长方体边长，精确计算答案；任意公开题自动改图未实现 |
| 模型接入 | OpenAI-compatible 视觉接口，两款 Qwen 模型已真实接通并完成相同公开题 |
| 运行恢复 | 冻结计划、哈希检查、逐请求落盘、恢复跳过成功请求、失败不自动重试和并发锁 |
| 用量控制 | 本地保守费用预留、累计上限、返回 Token 阈值；不是服务商硬扣费上限 |
| 统计 | 分维度准确率、同题下降、探索性区间、旧答案率、选项内容一致性与位置分布 |
| 数据基线 | 固定字母/严格数值排序规则、重复输入/图片、空白后重复输入及纯色图检查 |
| 勘误与比较 | 同输入/解码协议检查，官方标签与文档化排除视图，不覆盖原始答案 |
| 结果产物 | 中文 HTML、嵌入图、逐题输入与回答、JSON/CSV、模型比较和案例检查 |
| 独立模型复核 | 代码入口已有，但尚未完成公开题的独立批量复核 |
| 版本管理 | Git 已初始化，源码当前尚未形成提交；阶段归档需补可追溯代码版本 |

自动化验证覆盖图像绘制、答案映射、恢复、预算、API 结构、界面、抽样和模型比较。测试通过不等于所有题目或研究假设已验证。

## 真实实验登记

请求数不是独立题目数。补测与旧批次分开，不把重复请求凑成更多独立样本。登记快照见 docs/EXPERIMENT-REGISTRY.json。

| 目录 | 用途 | 已执行请求 | 返回 Token | 状态 |
|---|---|---:|---:|---|
| runs/qwen-first-01 | 最初准备计划 | 0 | 0 | 历史未执行计划 |
| runs/qwen-first-02 | Qwen4 连通检查 | 2 | 1,448 | 两次上限正常停止，余下白图不必为凑齐而补跑 |
| runs/qwen-full-demo-01 | 24 道合成题探索 | 168 | 122,052 | 完成，含原始绘图缺陷和选项内容捷径 |
| runs/qwen-repair-01 | 两题绘图修复补测 | 14 | 10,150 | 完成，不覆盖旧结果 |
| runs/qwen-mathvista-pilot-01 | Qwen4，20 道公开题 | 80 | 58,521 | 完成 |
| runs/qwen37-mathvista-pilot-01 | Qwen3.7，同一 20 题 | 80 | 57,762 | 完成，1 次答案截断计错 |
| 合计 | 真实调用 | 344 | 249,933 | 344 次接口成功，343 次有效选项，1 次截断 |

另有免费 mock 实验，不计入上表。未执行的 Qwen3-VL 计划已归档到 artifacts/superseded-plans。

### 成本口径

- 本地费用预留台账 344 笔、累计 86 元，**不是实际消费**。
- Qwen3.7 本轮按所配未折扣单价估算约 0.119136 元，不是账单。
- Qwen4 多轮使用用户开通的免费额度，助手没有查询当前剩余额度。
- 各模型免费额度不共享；不能用 Qwen4 剩余额度推断 Qwen3.7 可免费调用。
- 以后新批次先核对真实费用与保守预留，不删除台账重置支出。

## 目前的结果

仅为 MathVista 一个基准中选取的 20 题试运行，不是官方全量成绩。四个组成来源不等于四个独立基准。

### 原始官方标签口径

| 条件 | Qwen4-Max | Qwen3.7-Plus |
|---|---|---|
| 原图 | 19/20 | 19/20 |
| 空白图 | 12/20 | 13/20 |
| 切块打乱图 | 15/20 | 16/20 |
| 原图选项打乱 | 19/20 | 19/20 |

### 排除已知问题题 950 的诊断口径

已核对官方 Issue #12 与维护者回复。Issue closed 不等于原标签已修正；保留 positive 参考，另报排除视图，不擅自改答案。

| 条件 | Qwen4-Max | Qwen3.7-Plus |
|---|---|---|
| 原图 | 19/19 | 19/19 |
| 空白图 | 11/19 | 13/19 |
| 切块打乱图 | 15/19 | 16/19 |
| 原图选项打乱 | 19/19 | 19/19 |

可支持的描述：

1. 原图及选项打乱回答在两模型间相同，当前样本原图区分度不足，不能排名整体能力。
2. 移除/打乱图片影响部分题，函数题变化较明显；不能得出模型普遍不看图。
3. 部分几何题文字或打乱图中残留线索可能足够解题，高分有多种解释。
4. 每模型本轮 20 对选项排列均保持内容一致；不能扩大为完全没有位置偏好。
5. Qwen3.7 有一次白图输出达到上限，没有有效选项，按既定协议计错，单独标注截断。

尚不能声称：

- 模型背题、训练数据泄漏或内部采用某种确定捷径。
- Qwen3.7 整体更弱/更强，或两模型总体能力相等。
- 结果代表完整 MathVista 或所有视觉数学题。
- 两个 Qwen 模型是跨家族的独立验证。
- 已完成公开题数学反事实分析或正式论文实验。

## 问题与处理

| 问题 | 已处理 | 未完成 |
|---|---|---|
| 合成函数角点漏线 | 修复端点算法、增加回归测试、两题单独补测 | 旧数据继续作为历史调试材料 |
| 合成选项排序捷径 | 发现选第二小数字可得 22/24，新增无图基线 | 下一版重做干扰项，不把旧合成题当正式证据 |
| MathVista 950 问题 | 保存官方 Issue/回复，双口径，不覆盖原结果 | 后续批次持续核对勘误 |
| 空白输入重复 | 标记 661 与 308 | 正式统计说明相关性，必要时分组处理 |
| 图像必要性未知 | 保留 null，没有凭成绩填标签 | 独立复核题干充分性、几何编号/关系及原图必需信息 |
| 截断/信息不足 | 原评分保留，单列无效与截断 | 下一协议若允许信息不足，必须提前统一定义 |
| 模型停服/漂移 | 第二模型改 Qwen3.7，保留回包与日期 | 正式批次考虑快照，不承诺明年 4 月在线可用 |
| 多基准缺失 | 当前只有 MathVista | 接第二基准并查来源重复 |
| 成本账目不同 | 明确保留预留台账 | 新批次核对真实账单与保守预留 |

## 下一阶段优先级

目前不自动启动新调用，不重复重跑已完成的 160 次公开题请求。

| 顺序 | 工作 | 完成标准 |
|---|---|---|
| 1 | 整理代码版本、实验登记、来源与勘误 | 形成可追溯版本，旧计划与回包不覆盖，可重建报告 |
| 2 | 独立复核 20 题的图像必要性与题干充分性 | 有依据的标签和不确定项，记录复核工具/模型，不按作答对错反推 |
| 3 | 固定正式实验的输出与判分协议 | 明确无效、截断、信息不足；修改时另开实验，不改历史分数 |
| 4 | 接第二个公开数学基准 | 来源许可、图像/答案可核对，与 MathVista 重复情况记录 |
| 5 | 构建可靠数学反事实子集 | 题图一致、新答案唯一，计算、独立复核与排除记录齐全 |
| 6 | 确定正式题量、重复与模型范围 | 配对比较、多基准、成本时间可控；根据探索而非预设结论决定 |

最终成果以“可复现评测工具＋可靠诊断材料＋有边界的实验分析”为核心。训练模型和复杂商业平台功能不在当前范围。

## 分工与近期节点

- 助手：代码、工程搭建、数据获取适配、检查工具、配置、原始结果处理和辅助分析；下一批真实调用仍由用户启动。
- 用户：学习并理解方法、管理账号和资金、确认服务可用性、启动评测、联系导师确定范围，独立完成正式写作与答辩。
- 导师待确认：研究类交付和创新要求、AI 辅助编码边界、正式实验范围、后续学校时间节点。
- 2026-12-29 起查系统具体开题安排；按通知在 2027-01-04 前完成审阅签字等事项。开题准备与工程并行，不要求开题前完成全部最终实验。

## 常用查看入口

- README.md：运行说明。
- artifacts/mathvista-model-comparison/inspection.html：当前两模型通俗技术分析。
- artifacts/mathvista-model-comparison/comparison.html：双评分口径对照表。
- artifacts/mathvista-model-comparison/inspection-notes.md：技术检查记录。
- runs/qwen-mathvista-pilot-01/reports/report.html：Qwen4 逐题输入与答案。
- runs/qwen37-mathvista-pilot-01/reports/report.html：Qwen3.7 逐题输入与答案。
- configs/errata-mathvista.json：勘误策略。
- docs/EXPERIMENT-REGISTRY.json：阶段登记快照。
- docs/VALIDATION.md：验证与变更记录。
- docs/MODEL-LIFECYCLE.md：模型生命周期与费用依据。

每次完成数据批次、真实实验或协议变更后更新本记录。区分计划、已执行、质量问题、描述性观察与研究结论，发现问题不静默覆盖。

## 2026-12-27 开题技术准备

- 已核对 Git 首次提交 `68d6d6f`，`main` 与 `origin/main` 对齐，提交包含源码、测试与文档。`data/`、`runs/`、`artifacts/` 仍由 `.gitignore` 排除，代码提交不等于实验材料已完整归档。
- `.venv/Scripts/python.exe -m pytest -q` 离线测试为 41 passed。存在第三方 protobuf、Altair/jsonschema 弃用警告，测试通过。
- 新增 `docs/OPENING-TECHNICAL-EVIDENCE.md`，汇总研究范围、输入条件、判分协议、已有可行性证据、后续阶段与结论边界。该文件是内部技术准备材料，不是正式开题报告或论文正文。
- 新增 `docs/image-necessity-review-template.csv`，包含当前 MathVista 20 个 ID 和来源分组，复核判断字段均为空。程序核对数据集 ID 和来源标签后，20 项全部匹配。
- 图像必要性复核尚未完成，未修改 `image_required` 标签。没有新增真实模型调用，没有改动历史实验或结果，`docs/EXPERIMENT-REGISTRY.json` 保持不变。

## 2026-12-27 大规模数据与研究范围

- 已用官方 MathVista testmini metadata 和图片仓库固定提交 `515b5a806227ff193c59bafd1b0bd17276d0a7db` 构建 `data/mathvista-math-targeted-293-v1/`。301 个 math-targeted 选择题候选经重复题去重和答案/选项完整性筛查后保留 293 题，图像逐一核对 Git blob SHA、SHA-256 和可读性；本地 `vme validate` 有效。
- 该 293 题是一个 benchmark 内的候选题量，不是 293 个已完成实验题。图像必要性仍为 null，没有发送模型请求。MathVista 950 保留官方标签，后续仍需双口径报告。
- 新增 `scripts/build_mathvista_math_targeted.py` 与 `tests/test_mathvista_bulk_selection.py`，固定筛选、去重、答案映射与空白复核表生成。最终完整 pytest 为 44 passed，114 个第三方弃用警告；数据 validate 有效 293 项。
- 293 题本地 audit 输出 `artifacts/mathvista-math-targeted-293-audit/`，96 题适用于严格纯数字排序基线，空白图重复输入组为 0。该基线覆盖有限，不能代表所有题的随机猜测基线。
- 新增 `docs/BULK-EVALUATION-RESEARCH-SCOPE.md`，说明研究意义、行为可测量边界、每个条件/模型的请求数以及候选贡献。官方 MathVerse README 已明确提供图表理解评测和 text-only 条件，所以“首次研究模型是否看图”不可作为创新说法。
- MathVerse 的 GitHub 仓库许可证标注不能替代问题和图片来源许可核查。当前 Hugging Face 数据卡和图像未能通过 TLS 认证访问，未导入 MathVerse 数据。
- 目前正式构建目录是 `data/mathvista-math-targeted-293-v1/`。`data/mathvista-math-targeted-295-v1/` 与 `data/mathvista-math-targeted-294-v1/` 是注明为 INCOMPLETE 的验证失败中间目录，不能用于实验。官方 866,978,570 字节源仓库 ZIP 仍在 `data/_download-cache/`，哈希已写入正式构建的 provenance。
- MathVista 候选数据构建时实验登记未改，因为没有模型实验。随后准备新模型计划时已在登记中加入两条 0 执行记录。数据与源归档均被 Git 忽略，代码生成脚本和文档应单独版本提交。
- 后续发现需要登记准备计划，已为 Qwen4-Max 与 Qwen3.7-Plus 各生成 293 题、原图/白图/4×4 打乱图的 879 trial 计划，计划 ID 已写入登记，执行数仍为 0。当前每份计划按每次 0.25 元保留将占 219.75 元，高于其 25 元单批上限；150,000 Token 总上限和每次 4,000 Token 保留也会限制执行。不得直接启动，须先核算预算并生成新配置/新计划。
- `docs/EXPERIMENT-REGISTRY.json` 已更新为包含两份未执行计划。历史真实请求总数仍是 344，预算台账仍为 86 元预留，未新增调用。
- 本轮可追溯代码与技术材料已本地提交 `bd55c4d`，尚未推送。图片候选数据、运行计划和 867 MB 来源 ZIP 留在 Git 忽略目录。

## 2026-12-27 四条件 50 题试跑准备

- 新增正式区分 `no_image` 与 `blank`：无图请求只带题干/选项文本，不发图片内容；白图请求仍发送全白图片。报告与跨模型比较分别显示无图条件。
- 50 题固定样本由 seed 2027 从 293 题候选数据抽取。Qwen4-Max 与 Qwen3.7-Plus 的 selected_ids 完全相同。每模型 200 次请求，含 original/no_image/blank/shuffled 各 50 次，两模型合计 400 请求、50 道独立题。
- 冻结计划见 `runs/qwen4-mathvista-4condition-50-v1` 与 `runs/qwen37-mathvista-4condition-50-v1`，plan_id 和零执行数见 `docs/EXPERIMENT-REGISTRY.json`。用户启动步骤见 `docs/MATHVISTA-PILOT-50.md`。
- 新计划最大输出仍为 128 Token，可能出现截断，按当前协议计错并单列。新计划使用单次预留 0.03 元，沿用原项目累计上限设置。没有真实调用发生。
- 新增无图 payload/报告测试。完整 pytest 为 45 passed，114 个第三方弃用警告。MathVista 293 项数据 validate 有效。历史真实请求仍为 344，新计划执行次数为 0。
- 研究意义材料已明确无图与白图的区别：无图评估仅文字输入表现，白图评估收到空白图像时的表现。50 题用于检查协议和估算后续设计，不代表完整 benchmark 结论。
- 用户启动 Qwen4-Max 50 题计划后，已执行 25 次，其中 24 次成功、1 次 HTTP 400，175 个 trial 待运行。出错输入为 mathvista-704 的 shuffled 图片条件，图像文件校验通过；响应正文没有被客户端留存，错误原因未知。
- 本地结果按计划核对有效。正常重跑同一命令会继续未完成 trial，并跳过错误项；不添加 `--retry-errors` 时不会重试 704。四条件当前完成数分布不均，不解读阶段准确率。
- 实验登记更新为 369 次历史累计请求、368 次 API 成功、367 个有效选项、262,900 Token。Qwen3.7 50 题计划仍为未启动。没有助手发起的新调用。

Qwen4-Max 50 题计划现已完成全部 200 个计划位置，199 个成功回包，1 个独立 trial 仍为 HTTP 400。该 trial `mathvista-704/shuffled` 被尝试两次，因此该 run 有 201 条尝试记录。最终准确率为原图 43/50、无图 35/50、白图 36/50、打乱图 36/49。配对下降为 16.0、14.0、14.29 个百分点。完整分析见 `artifacts/qwen4-mathvista-4condition-50-analysis.md`。
来源分组只作描述性线索：Geometry3K 原图 10/10、无图 3/10、白图 4/10、打乱图 5/10；GeoQA+ 四条件均 14/14。`mathvista-704` 题干是 “Which two puzzle pieces form the larger square?”，官方答案为 `1 & 3`，原图/无图答错、白图答对，打乱图两次 HTTP 400。不能把该错误当成模型答错。
登记累计修正为 545 次尝试、543 次 API 成功、542 个有效选项、370,659 Token；Qwen3.7 计划仍为 0 次。无助手发起的真实调用。

## 排除 mathvista-704 后的跨模型计划

- 49 题子集 `data/mathvista-50-exclude-704-v2/` 是从 Qwen4 原冻结 ID 派生，单独排除重复 HTTP 400 题 704。题图和来源数据保留，validate 有效，并有 49 行待填写的图像必要性复核表。
- Qwen3.7-Plus 新冻结计划 `runs/qwen37-mathvista-4condition-49-ex704-v1` 共 49×4=196 trial，seed 与 Qwen4 计划相同。selected IDs 与 Qwen4 的 50 项去除 704 后严格一致。plan_id 已在 registry 登记，尚未执行。
- `vme compare` 增加 `--exclude-item`，可在输入签名比对前按 ID 对称剔除 704，并保留 MathVista 950 的官方/勘误双口径。已完成离线预演，无 API 调用。
- 无图高正确率的内部分析见 `docs/NO-IMAGE-RESULTS-INTERPRETATION.md`。按每题选项数，无图均匀随机猜测期望为 24.4%，实测 70%。这值得做盲于模型输出的题干充分性复核；目前它仍是待解释现象，不是记忆或泄漏证据。
- 全套 pytest 47 passed，114 个第三方弃用警告；49 题排除数据集校验有效。

## Qwen3.7-Plus 四条件试跑完成

- 用户运行 49 题共同集计划，196/196 API 成功且都是有效选项，无接口错误、截断或格式无效。返回 Token 116,885。
- 共同 49 题对照已生成 `artifacts/qwen4-qwen37-common49-final/`。Qwen4 原图/无图/白图/打乱图为 43/49、35/49、35/49、36/49；Qwen3.7 为 44/49、33/49、31/49、44/49。
- Qwen4 配对下降为 16.3、16.3、14.3 个百分点。Qwen3.7 为 22.4、26.5、0.0 个百分点；Qwen3.7 原图与打乱图各有 2 题向相反方向变化，准确率相同不代表逐题输出相同。
- 两模型同条件答案内容一致数：原图 43/49、无图 38/49、白图 37/49、打乱图 37/49。打乱图中 Qwen3.7 比 Qwen4 多 8 道正确、Qwen4 无独有正确项，属于本样本的配对观察，不推广为整体排名。
- 共同题按选项数均匀猜测期望是 12/49，即 24.5%。两模型无图准确率是 71.4% 与 67.3%，需要题干充分性逐题复核。样本含 41 道 geometry diagram，不能据此推广到均衡题型或所有视觉数学题。
- 解释材料已写入 `artifacts/qwen37-and-common49-analysis.md`。提出的文字条件充分、题型构成、常见定理/选项和公开数据暴露可能都是待验证解释。image_required 复核标签目前仍未填写。
- 当前 registry 累计 741 次尝试、739 次 API 成功、738 次有效选项、487,544 Token。历史 1 次截断仍单列，两个 HTTP 400 尝试均为 mathvista-704/shuffled。模型真实调用由用户启动。

## 相关方法文献核查

- 已核对 MathVerse（ECCV 2024，arXiv:2403.14624）论文全文。该工作把同题分成 Text-dominant、Text-lite、Text-only、Vision-intensive、Vision-dominant、Vision-only 等版本，明确讨论图像多余文字、必要条件和模型无图分数更高的现象。当前 no_image 条件是有效的 benchmark 题面消融，但不能作为“模型读图能力”的充分测量，也不能单独支撑创新性。
- 已核对 DynaMath（ICLR 2025，arXiv:2411.00836），其通过程序化生成视觉数值/函数变化的多版本题来测稳健性，可借鉴在本项目构造数学有效且答案随图变化的反事实题时使用程序验证。
- 已核对 MathVista（ICLR 2024，arXiv:2310.02255）与 Vision Language Models are blind（arXiv:2407.06581）。它们提醒总分会混合图像必要性与其他数学/知识因素，视觉识别能力也应与数学推理解耦。
- 新增 `docs/RELATED-WORK-AND-METHOD-REVIEW.md`，给出当前方法边界、题干充分性盲审规则、分层报告和后续改进路径。项目方向可继续，但需将 49 题定位为 pilot，并避免把原题无图/4×4 打乱包装成模型内部视觉能力证明。
- 已为共同 49 题准备 `data/mathvista-50-exclude-704-v2/text-only-independent-review-packet.csv`。复核包只有原题干、选项和来源，不含官方答案或模型输出，并在 provenance 记录 SHA-256。另表 `text-only-sufficiency-review.csv` 只保存非盲辅助初审结果。
- 已基于题干和标准数学规则填写一版辅助初审，分布是文字充分 19、需要图像 25、文字判断不确定 5。复核者在此对话先前看过结果，因此这些明确是非盲、非独立 provisional 标签，不能作为结论。CSV 中逐题记录证据、替代解读和信心，下一步需独立审核后再合并预测结果。

## 新增 50 道独立题实验计划

- 按用户要求跳过独立文字充分性复核，保留已完成的 49 题试跑，不据非盲辅助标签改写历史结论。
- 从 293 题候选池中移除第一批 Qwen4 计划的全部 50 个 ID，剩余池 243 题；固定 seed 2028 选出新 50 题。新 ID 与第一批 50 题无重合。
- Qwen4-Max 与 Qwen3.7-Plus 各冻结 200 trials，条件为原图/无图/白图/4×4 打乱图各 50 次。Plan ID 见 `docs/EXPERIMENT-REGISTRY.json`，运行命令见 `docs/MATHVISTA-NEXT50.md`。
- 新批次来源构成为 UniGeo 13、Geometry3K 13、GeoQA+ 10、IQTest 5、FunctionQA 3、IconQA 2、GEOS 2、PaperQA 1、TheoremQA 1；context 含 38 道 geometry diagram、5 道 puzzle test、3 道 function plot、2 道 abstract scene、1 道 line plot、1 道 scientific figure。两批合并后可分析 99 个不同题目，但几何题占比仍高。
- 以上均为冻结计划，真实 API 请求尚未执行。本轮没有助手发起模型调用。registry 历史累计不变。

## 全量 293 题运行前检查包

- 新增 `scripts/create_mathvista_readiness.py`，运行后生成 `artifacts/mathvista-full293-readiness/`：全题 inventory、机器可读检查结果和 6 页图片联系表。
- 293 项重新通过项目 schema 验证；图片 293/293 可解码、0 张纯色；选项数为 2–8；完全重复题干+选项组为 0；白图下完全重复输入组为 0；严格纯数字排序基线适用 96 项。
- 按各题实际选项数计算的均匀随机猜测正确率期望为 26.35%，只作简单概率基线。
- 发现 3 组不同题目共用同一张函数图，涉及 mathvista-23/430、154/224/950、223/296。保留题目，不当作完全独立图像样本。MathVista 950 保留官方答案口径。
- 用户明确要求跳过独立文字充分性复核。本轮不使用之前的非盲辅助标签筛选或修改题目，也未新增 API 调用。
- 运行前检查说明见 `docs/MATHVISTA-FULL293-READINESS.md`。全量剩余题计划见下一节。

用户随后要求一次跑完全部剩余题。由于 243 题里有 16 题早期已跑过原图/白图/打乱图，现为 243 题冻结缺失条件计划：227 题各四条件，16 题只补无图，每模型 924 个新 trial。两模型题目 ID 与 skip 条件完全一致。与旧 pilot 结果合并后，mathvista-704 排除，共 292 个完整题目、每个条件两模型均有输入。当前一键入口见 `run-mathvista-all-remaining.cmd`，计划说明见 `docs/MATHVISTA-ALL-REMAINING-243.md`。
- 一键脚本依序运行 Qwen4 和 Qwen3.7，并导出报告。遇 API 错误或保护阈值退出时停止；重新启动会跳过已成功 trial，不自动重试失败试次。
- 全量配置本地 `project_max_cny=120`。它仅控制本地累计预留停止条件。runner 代码和测试支持该项。
- 全套测试为 49 passed，114 个第三方弃用警告。候选数据和两份缺失条件计划均有效。本轮没有新模型请求。
- The one-click script runs Qwen4, then Qwen3.7, and exports both reports. On an API error or guard stop it exits. Relaunching resumes unfinished trials. Failed trials are not automatically retried.
- The full-run configs use local `project_max_cny=120`. This only controls the local reservation stop condition. Runner code and a targeted test cover this setting.
- Full test suite: 48 passed, 114 third-party deprecation warnings. Candidate data and both frozen plans validate. This preparation turn sent no model requests.
Qwen4-Max and Qwen3.7-Plus missing-condition plans have now completed 924/924 each, with zero API errors and all outputs valid. Qwen4 recorded 548,873 tokens and Qwen3.7 recorded 540,867 tokens. The report exporter was fixed to support items with only a no_image trial in the current batch. Registry totals are now 2,589 attempts, 2,587 API successes, 2,586 valid options, and 1,577,284 tokens. The full batch did not rerun successful prior conditions.


## 2026-12-27 ?? 292 ???????????

- Qwen4-Max ? Qwen3.7-Plus ????????? 924/924 API ??????????????
- ?? `scripts/build_full_combined_analysis.py` ? `(item_id, condition)` ???`allmissing-v3` ????? 49/50 ???????? pilot?????? HTTP 400 ???? shuffled ? `mathvista-704`??? 292 ??4 ???2 ??=2336 ??????
- ????Qwen4 ?? 261/292??? 196/292??? 196/292???? 215/292?Qwen3.7 ?? 261/292??? 198/292??? 203/292???? 225/292????????????? Qwen4 -22.3/-22.3/-15.8 ?????Qwen3.7 -21.6/-19.9/-12.3 ?????
- ?????????????Qwen4 ??? 1166/1168 ???????Qwen3.7 ??? 1145/1168 ????????? `mathvista-737/blank` ?????????????/?????????? API status=ok ??????????
- ??????????? 2589 ????2587 ? API ???2562 ??????25 ???/??????? MathVista 950 ?????????? 950 ??????
- ?????`artifacts/mathvista-full-combined-analysis.md`?`artifacts/mathvista-full-combined-summary.json`?`artifacts/mathvista-full-combined-trials.csv`???????????????? MathVista ??????????
- ????????????????????????????????????????????????????????????????????????????????????


## 2026-12-29 ?????????????

- ????????? API ???????? manifest?images?results ??????
- ?? MathVerse ? DynaMath?MathVerse ? Text-only/Vision-only ???/???????DynaMath ???????? seed ????????????????????????????????? MathVista?
- ?? `docs/MATHVISTA-COUNTERFACTUAL-PILOT.md`??????/???????????????????????????????????
- ?? `configs/mathvista-counterfactual-candidates-v1.json` ? `scripts/build_counterfactual_candidate_inventory.py`??? `artifacts/mathvista-counterfactual-candidates-v1.csv`???????? `mathvista-704` ?? 292 ??81 ?????????????? 11 ??
- ???? provisional????????????????????????????????????????
- ???? `docs/EXPERIMENT-REGISTRY.json` ???????????`public_counterfactual_trials_executed` ?? 0?
- ????????????? `scripts/export_current_results_documents.py`?????????????????????????????????
