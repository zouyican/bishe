# MathVista 剩余 243 题全量运行计划

这是从 293 题全量候选集中排除第一批已运行的 50 个 ID 后得到的运行计划。它与用户此前要求从后续研究中移除的 mathvista-704 不重叠。第一批已完成的 Qwen4 49 个有效题结果和 Qwen3.7 49 题结果会保留，不重跑。结合本计划后，跨模型诊断包含 292 道共同独立题，排除 704。

## 冻结计划

| 模型 | 目录 | Plan ID | 题目数 | trial 数 |
|---|---|---|---:|---:|
| Qwen4-Max | `runs/qwen4-mathvista-4condition-full243-v2` | `b6b948b52513ed6d06e0ff12fe6b05d457803d059f220bdc37c56e4f1e2c7535` | 243 | 972 |
| Qwen3.7-Plus | `runs/qwen37-mathvista-4condition-full243-v2` | `58d0dacf0c995f1c21cd8671d1abed4e0014fa256eb043f817de1845716f4fa3` | 243 | 972 |

每道题使用原图、无图、白图和 4×4 切块打乱图。两个模型的 243 个 selected IDs 完全一致，且都不含第一批任何 ID。每个模型的计划题目数量是 243 道，不是 972 道独立题。

## 一次启动两模型运行

项目根目录下运行一个批处理文件。它会依次运行 Qwen4-Max 和 Qwen3.7-Plus 的 243 题计划，并导出两份报告。如果某个运行命令因接口错误或保护阈值返回失败，脚本会停止。再次运行同一文件会从各自冻结计划继续，已成功试次会跳过，失败试次不自动重试。

```cmd
cd /d D:\Projects\visual-math-eval
run-mathvista-all-remaining.cmd
```

每个模型单批最多 972 个新 trial，单个运行目录累计 Token 防护阈值为 800,000。报告自动输出在相应目录的 `reports/report.html`。

Full-run configs use a local project_max_cny value of 120 so both frozen plans can complete. This is only a local reservation guard and is not a provider billing cap or balance.

## 分析口径

新 243 题批次先报告为自己的配对结果。再与已完成的共同 49 题按题目 ID 合并，得到 292 道不同题的总体视图。MathVista 950 保留官方参考标签结果，并单独生成排除其官方勘误的诊断结果。mathvista-704 从两模型共同分析中排除。完全相同图片的函数题按图片簇标记相关，题目数不能当作 292 个完全独立的图片证据。

模型调用由用户执行。本文件只提供冻结计划与运行命令。
