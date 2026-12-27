# MathVista 50 题四条件试跑

本文件是运行说明和内部实验计划，不是论文正文或正式答辩材料。

## 设计

- 数据：`data/mathvista-math-targeted-293-v1/items.jsonl`，使用固定随机种子 2027 选出 50 道独立题。两款模型使用相同 ID 与顺序。
- 模型：Qwen4-Max 和 Qwen3.7-Plus。
- 条件：原图、无图（请求只包含题干/选项文本）、白图（发送全白图片）和 4×4 切块打乱图。
- 每模型：50×4=200 次请求。两模型共 400 次请求，独立题目仍为 50 道。
- 选项顺序固定，温度为 0，最大输出 128 Token。有效回答必须按 JSON 选项字母格式解析。接口错误不进准确率分母；无效回答和截断按当前协议计错并单列。失败或状态不明请求不会自动重试。
- `image_required` 未在本试跑前完成独立复核，结果分析不能按模型答对错反推该标签。

## 已冻结计划

| 模型 | 目录 | Plan ID | 状态 |
|---|---|---|---|
| Qwen4-Max | `runs/qwen4-mathvista-4condition-50-v1` | `a5e7ab08d085146e440fbeb9a3cfd11338c7bc18b953e2a0c6766a24dc368cdd` | 已请求 25 次，24 次成功，175 个 trial 待运行 |
| Qwen3.7-Plus | `runs/qwen37-mathvista-4condition-50-v1` | `d631cd891f48a315dcd8fb8e3452fffb71e72cb96cd550feafd5a326e436efd1` | 未启动 |

计划文件固定了模型配置、样本 ID、问题/选项映射、条件图片哈希、提示词和条件标签。两计划已验证样本与条件一致。真实模型调用由用户逐条明确启动。

## 用户启动命令

Qwen4-Max 第一次运行在 `mathvista-704` 的 shuffled 条件收到 HTTP 400 后停止。计划哈希和出错输入图像均通过本地校验。原始服务端响应正文没有保存，因此无法离线判断错误原因。重跑同一 Qwen4 命令会跳过已有成功记录和该错误记录，然后继续剩余 trial；不会自动重试失败项。若需重试 704，先检查服务商控制台，再显式添加 `--retry-errors`。完成 Qwen4 后再运行 Qwen3.7。不要改冻结计划中的文件。

```powershell
cd D:\Projects\visual-math-eval
.\.venv\Scripts\python.exe -m vme run runs\qwen4-mathvista-4condition-50-v1 --execute --max-new-calls 200
```

```powershell
cd D:\Projects\visual-math-eval
.\.venv\Scripts\python.exe -m vme run runs\qwen37-mathvista-4condition-50-v1 --execute --max-new-calls 200
```

运行结束后可分别生成报告：

```powershell
.\.venv\Scripts\python.exe -m vme report runs\qwen4-mathvista-4condition-50-v1
.\.venv\Scripts\python.exe -m vme report runs\qwen37-mathvista-4condition-50-v1
```

期望每目录有 200 条成功回包。若模型接口失败、记录用量不满足保护阈值或请求状态不明，程序会停下或保留待查记录。正常重跑命令会继续未完成请求并跳过已成功/失败项；失败项只有使用 `--retry-errors` 才会重试。

## 解释范围

该试跑先检查四种图像输入能否被稳定区分，以及答案内容、有效输出和配对正确率怎样变化。无图答对要结合文字题干是否充分解释，白图答对还要考虑空白图输入机制，打乱图答对要检查残留线索。50 题适合检查流程和形成下一轮样本设计依据，不代表完整 MathVista 成绩或全部视觉数学能力。
