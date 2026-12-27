# MathVista 下一批 50 题四条件试跑（已被全量剩余计划替代）

**请勿运行本文中的旧 50 题命令。** 用户决定一次覆盖全部剩余题目。项目根目录下运行 `run-mathvista-all-remaining.cmd` 即可依序启动两个模型，细节见 [`docs/MATHVISTA-ALL-REMAINING-243.md`](MATHVISTA-ALL-REMAINING-243.md)。全量运行会受项目累计预留保护值影响，相关说明见全量计划文档。本文两份 50 题计划均未执行，并已标记为 superseded。

本文件记录第二批独立题目的冻结计划。第一批 50 题全部排除，固定种子抽取 50 个新 ID。与已完成的共同 49 题合并后，可形成 99 道不重复题目的探索性分析集。

全量 293 题在运行前的检查入口见 `docs/MATHVISTA-FULL293-READINESS.md`，包括完整 inventory 和 6 页联系表。

## 设计

- 候选池：`data/mathvista-next50-pool-v1/items.jsonl`，从 MathVista 293 题候选数据中去除第一批 Qwen4 50 个 ID 后得到 243 题。
- 两模型共用同一批 50 道新题，seed 2028。
- 条件：原图、无图（仅题干/选项）、白图、4×4 切块打乱图。
- 每模型 200 trials，两模型共 400 trials，独立新题 50 道。
- 选项、提示词和解码设置沿用上一批四条件协议。

## 冻结计划

| 模型 | 运行目录 | Plan ID | 状态 |
|---|---|---|---|
| Qwen4-Max | `runs/qwen4-mathvista-4condition-next50-v1` | `b508de77e2a1966a1552f6e5c2c6dfba5e686696706c280e8e8634d89b8df6da` | 未启动 |
| Qwen3.7-Plus | `runs/qwen37-mathvista-4condition-next50-v1` | `74d5ae260f106a6d5a99d72c9c27e7e80cba5bd8ddc9888486fce6e18cc2e6a5` | 未启动 |

两份计划题目 ID 完全一致，且与第一批 50 题无重合。新批次仍包含 38 道 geometry diagram，function plot 为 3 道，所以不能解决整体题型不均衡，但可增加独立题数并查看结果是否在新题上重复。

## 运行命令

两款模型可以分别运行。每次命令会按冻结计划继续尚未完成的试次。

```cmd
cd /d D:\Projects\visual-math-eval
.\.venv\Scripts\python.exe -m vme run runs\qwen4-mathvista-4condition-next50-v1 --execute --max-new-calls 200
```

```cmd
cd /d D:\Projects\visual-math-eval
.\.venv\Scripts\python.exe -m vme run runs\qwen37-mathvista-4condition-next50-v1 --execute --max-new-calls 200
```

## 分析口径

先分别检查每个新批次的完成率和四条件准确率，再把这 50 道新题与第一批共同 49 题合并，按每个模型、每个条件合计 99 道不重复题。配对下降按题目计算，不把四个条件当成四倍题量。若接口错误，记录错误并保留分母，不根据错误挑掉题目。

合并结果仍属于 MathVista testmini 的公开子集，不能称为完整 benchmark 成绩。当前两批题型比例偏向 geometry diagram，后续结论需要按题型范围描述。
