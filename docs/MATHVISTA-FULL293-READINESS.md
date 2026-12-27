# MathVista 293 题运行前数据检查

此检查包供用户确认数据范围、来源、答案映射和图片外观。它没有调用模型。逐题盲复核按用户要求暂时跳过。

## 数据范围

- 293 道 MathVista testmini 数学定向选择题，来自 10 个 MathVista 组成来源。
- 图片来源、固定 Git 提交、原题 PID 和 SHA-256 已保存在数据集 `provenance.json` 中。
- 293 张图片均能解码，无纯色图片。
- 每道题有 2–8 个不同选项，参考答案通过下标映射到选项内容。
- 完全重复的题干+选项组为 0。
- 有 3 组跨题共用同一张图片，共 7 道题。这些 FunctionQA 题共用 3 张函数图，后续统计需按图像簇解释相关性。
- 空白图后重复的完整题目输入组为 0。
- 96 道题符合项目定义的严格纯数字选项基线。该基线只覆盖这 96 题。
- 按各题选项数计算的均匀随机猜测正确率期望为 26.35%。这只是简单概率基线，不代表实际猜测行为。
- `image_required` 仍为未知，未按模型结果填写。
- MathVista 950 保留官方标签口径，另由既有勘误配置生成诊断视图。

## 供检查的文件

- [完整题目清单与选项](../artifacts/mathvista-full293-readiness/item-inventory.csv)。包括 ID、来源、题干、选项、官方答案内容和图片哈希。
- [机器可读预检结果](../artifacts/mathvista-full293-readiness/readiness.json)。
- 六张按 ID 排列的缩略图联系表见 [第 1 页](../artifacts/mathvista-full293-readiness/contact-sheet-01.jpg)、[第 2 页](../artifacts/mathvista-full293-readiness/contact-sheet-02.jpg)、[第 3 页](../artifacts/mathvista-full293-readiness/contact-sheet-03.jpg)、[第 4 页](../artifacts/mathvista-full293-readiness/contact-sheet-04.jpg)、[第 5 页](../artifacts/mathvista-full293-readiness/contact-sheet-05.jpg)、[第 6 页](../artifacts/mathvista-full293-readiness/contact-sheet-06.jpg)。
- [293 道候选题原始规范数据](../data/mathvista-math-targeted-293-v1/items.jsonl)。

## 当前可运行的下一批

剩余 243 道题已为两模型冻结全量计划，两个模型各 972 个 trial，条件为原图、无图、白图和打乱图。第一批已完成的 49 道有效题结果会保留并合并分析，mathvista-704 按用户先前要求排除。一次启动入口为项目根目录的 `run-mathvista-all-remaining.cmd`，详细设计见 [全量剩余 243 题计划](MATHVISTA-ALL-REMAINING-243.md)。
