# 相关工作与当前图像依赖实验的方法核查

内部研究设计笔记，帮助核对方法和界定后续问题。不是正式论文或开题正文。

## 当前判断

研究问题有价值，但现有 49 题结果只能说明模型在当前 MathVista 题面下的行为差异。它不能单独回答模型是否读懂图像。

当前无图条件保留了 MathVista 原题全文和选项，只移除图像。它检验的是“原始文字加选项是否足以让模型选出官方答案”。如果数据题干已把图中的数值或几何关系写出，无图答对是预期现象。4×4 打乱图保留每个局部块中的数字、标签、线段和颜色，它扰乱全局布局，但不等于删除视觉证据。两项条件都应解释为输入干预，不能直接等同于模型内部视觉能力测验。

## 最相关研究

### MathVerse

Zhang et al. (2024), *MathVerse: Does Your Multi-modal LLM Truly See the Diagrams in Visual Math Problems?* ECCV 2024. [arXiv:2403.14624](https://arxiv.org/abs/2403.14624), [paper](https://arxiv.org/pdf/2403.14624).

MathVerse 对 2,612 个数学问题由人工构造六个信息版本。其文本大致分成 descriptive information（DI）、implicit properties（IP）、essential conditions（EC）和问题句。版本包括 Text-dominant、Text-lite、Text-only、Vision-intensive、Vision-dominant 和 Vision-only。Text-only 保留 Text-dominant 的文本但删除图像。Text-lite 删除可从图中观察到的描述文字。Vision-intensive 再移除部分隐含文字属性，Vision-dominant 将必要条件转由图像表达，Vision-only 进一步减少文本信息。

这项工作直接展示无图高分并非新奇异常。论文报告某些模型不输入图像时反而更高，例如当时的 Qwen-VL-Max 高 5.1 个百分点、InternLM-XComposer2 高 5.6 个百分点，并通过逐步分析认为有些图像对模型形成干扰。它说明单独比较原题和无图是有用的第一步，但要解释来源，需要区分题干中已写出的描述、隐含属性、必要条件和图像新增信息。

本项目现有 no_image 条件接近 MathVerse 的 Text-only 对照。它可以报告当前数据中去图后的配对表现，但不能单独称为新的方法。MathVerse 的数据和图像有自己的来源许可，需要单独核查，本笔记不建议直接复制其数据或题目。

### MathVista

Lu et al. (2024), *MathVista: Evaluating Mathematical Reasoning of Foundation Models in Visual Contexts*. ICLR 2024. [arXiv:2310.02255](https://arxiv.org/abs/2310.02255), [paper](https://proceedings.iclr.cc/paper_files/paper/2024/file/663bce02a0050c4a11f1eb8a7f1429d3-Paper-Conference.pdf).

MathVista 汇集多个图表、几何和视觉数学来源。官方资料把 testmini 说明为模型开发、验证和资源有限时评测用集合。该公开子集适合工程试跑和题目诊断，不应包装成隐藏测试集。尤其当前 49 题中，41 道 context 为 geometry diagram，FunctionQA 只有 2 题，不能据它评价跨题型的通用视觉数学能力。

### DynaMath

Zou et al. (2025), *DynaMath: A Dynamic Visual Benchmark for Evaluating Mathematical Reasoning Robustness of Vision Language Models*. ICLR 2025. [arXiv:2411.00836](https://arxiv.org/abs/2411.00836), [paper](https://proceedings.iclr.cc/paper_files/paper/2025/file/78b248ea6f627431bba5029d92be8a3d-Paper-Conference.pdf).

DynaMath 把 501 道种子问题表示成可执行程序，再生成 5,010 个数值或图表变体。它用同一问题系列中的变体检查模型鲁棒性，并报告平均表现与跨变体最差表现。这个思路对本项目的数学反事实子集有帮助，关键是新数值、新图和新答案能用程序验证。它的重点是同一数学问题在有效变体间的稳定性，不是白图或切块打乱本身。

### Vision Language Models Are Blind

Rahmanzadehgervi et al. (2024), *Vision Language Models are blind: Failing to translate detailed visual features into words*. [arXiv:2407.06581](https://arxiv.org/abs/2407.06581).

该研究提醒，综合视觉问答正确率可能掩盖题目并不需要图像的问题。作者从图像必要性与细粒度视觉识别分别讨论，并使用低层视觉任务测模型视觉辨别。对本项目的启示是将“图像对数学解答是否必要”与“模型能否准确识别局部图形元素”分开测，不能把一般几何正确率直接当成视觉读图证据。

## 对当前方法的具体核查

1. **问题有效，但构念需要收紧。** 当前可测的是原始题面条件下的 image-dependence behavior，即换掉或拿走图像后，模型答案是否变化。不能从 API 结果直接判断模型内部是否看过图像。
2. **原题无图高分可由题干冗余造成。** 本批中例如 mathvista-425 的直角、AC=6、BC=8 都在文字里，足以推出 cos A。mathvista-17 的直角、AB=10 和 D 为斜边中点也在文字里，足以推出 CD。需逐题复核，不能把这两个例子推广到全部无图正确题。
3. **切块打乱不是图像删除。** 对圆图、角度图、函数曲线或拼图，4×4 tile 可以把局部标签与线索保留下来。Qwen3.7 打乱图与原图都是 44/49，但逐题仍有 2 题由对变错、2 题由错变对。这表明总分不变不等于答案对图像扰动完全不敏感。
4. **题型分布限制总分解释。** 当前共同样本包含 41 道几何图、3 道 IQTest puzzle、2 道 abstract scene、2 道 FunctionQA 函数图和 1 道 scientific figure。应按预注册的题型/来源层报告，不能把 49 题平均值推广为视觉数学通用结论。
5. **MathVista testmini 是公开开发/验证集合。** 无图正确不能排除模型接触过题目，但实验没有训练数据访问或样本级证据证明记忆、泄漏或作弊。应将此列为无法核实的替代解释。
6. **随机猜测仅是弱基线。** 共同 49 题的选项数为 38 道四选一、10 道五选一、1 道二选一，均匀随机猜期望 12/49，即 24.5%。高于该期望说明表现超过简单均匀猜测，不能区分文字推理、知识/记忆、答案选项线索、非均匀猜测或残留视觉信息。

## 建议的后续协议

### 阶段一，独立判断题目是否文字可解

已先生成 `data/mathvista-50-exclude-704-v2/text-only-sufficiency-review.csv`。该表含共同 49 题的原始题干、选项、来源和图像上下文，不含标准答案、模型答案或正确/错误结果。数据 provenance 保存其 SHA-256。复核时先不要打开逐题模型报告和答案映射。

之后完成了一版明确标记的非盲辅助初审：19 题暂判文字足够，25 题暂判文字缺少求唯一答案所需的图像信息，5 题暂不确定。初审者先前已经看过逐题模型结果，因此这些数不算盲审标签，也不能直接用于正式结论。见 `data/mathvista-50-exclude-704-v2/text-only-sufficiency-review.csv` 中 `reviewer_id=assistant_provisional_nonblind` 的记录。不同意或低信心项要由独立复核者重新判断。

对共同 49 题在复核者看不到模型回答时填写复核表。逐题记录：

- 文字中明确给出的数值、对象、几何关系和目标。
- 图像额外承载的标签、相对位置、形状、曲线趋势或组合结构。
- 仅凭文字是否能推出目标值。
- 仅凭文字加现有选项，正确答案是否唯一。
- 计算或证明依据。
- 不确定性、可能歧义和勘误问题。

建议使用“文字明确充分”“缺少图像信息”“无法确定”三个结论，并要求证据句/公式。不要按模型是否答对反推。最好由两名复核者独立标注；出现分歧时复核原图和来源答案并记录解决理由。若只有一名复核者，明确写成单人辅助审阅，避免声称双人一致性。

### 阶段二，按复核标签解释已有模型输出

分别报告三类题在 original/no_image/blank/shuffled 下的题目数和配对正确数。核心量为每类 `original − no_image` 的配对差，以及两种变化方向。白图和无图分开。无图条件正确但文字判断不充分的题，先列为“需检查猜测、记忆/暴露、题目歧义或原图中同一信息不必要”等未决案例，不能直接归因。

### 阶段三，构造真正测试图像信息的题

若项目想验证模型会不会使用图像，应从经过复核的“图像必要”题中建立子集，或构造保持文字不变、只改变图中数值/关系且答案随之唯一改变的数学反事实。先做无模型计算验证和独立复核，再冻结图片与新答案。比较图像变体前后的答案内容是否跟随变化。

### 阶段四，改善题型覆盖

后续样本应预先按来源和图像上下文分层，特别给 FunctionQA/function plot 和 puzzle 等低占比来源足够样本；同源近重复按题簇管理。若题量或成本不足以覆盖多层，收窄研究目标为几何题诊断，并如实报告样本构成。

## 对当前结论和创新的调整

- 当前 49 题结果仍可作为 pilot，说明评测工具执行成功，并观察到原图与无图/白图条件的配对变化。它不应被称作完成了“模型是否读图”研究。
- MathVerse 已做多级文本/视觉信息控制，DynaMath 已做数学图像数值变化的有效变体测试。项目不能把空白图、4×4 打乱或反事实评测本身说成首创。
- 可以探索的项目贡献是面向 MathVista 一个小型候选子集，保留题目来源/图像哈希，先做有计算证据的独立文字充分性复核，再结合图像条件配对输出定位文本冗余与真正视觉依赖题。这个方向是否构成学术创新尚需导师和完整文献检索确认。
