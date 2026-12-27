# 视觉数学多基准评测与图像反事实鲁棒性分析 · Demo

独立项目目录：`D:\Projects\visual-math-eval`。

这是**无需训练的评测工具**。轻薄本处理图片和结果，真实解题由在线视觉模型 API 完成。默认只使用免费的模拟模型，不发送付费请求。

## 当前进展

新窗口接续：请在本项目目录启动，先读取 [AGENTS.md](AGENTS.md)、[HANDOFF.md](HANDOFF.md) 与 [WORKS.md](WORKS.md)，不需要粘贴整段旧聊天或分享密钥。

已完成系统原型、合成题探索和 MathVista 20 题的两模型试运行。最新范围、分工、已执行实验、问题与下一阶段以 [WORKS.md](WORKS.md) 为准；实验登记快照见 [docs/EXPERIMENT-REGISTRY.json](docs/EXPERIMENT-REGISTRY.json)。阶段对齐不启动新模型调用。

## 已准备：24 题完整真实模型演示

本机已生成函数、平面几何、立体几何各 8 道合成题，以及 Qwen4-Max 的 168 次请求计划。
操作步骤和额度说明见 [docs/FULL-DEMO.md](docs/FULL-DEMO.md)。
用户可双击根目录 `run-full-test.cmd` 启动作答；准备阶段不消耗模型额度。
报告可展开逐题查看四种图片和答案，并附选项打乱明细；图片嵌入 HTML，无需联网查看。
这仍是简单合成诊断演示，不是公开数学多基准正式实验。

## 先启动看看

本机已经准备好 `.venv` 和依赖，可以直接在 PowerShell 运行：

```powershell
cd D:\Projects\visual-math-eval
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

浏览器打开 **http://127.0.0.1:8501**。服务只绑定本机。页面“免费试跑”可以生成数据并完成模拟评测，也可以查看已有实验。

不想开界面，可以一键生成新的一次免费演示：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo.ps1
```

另一台电脑首次使用：安装 Python 3.10+ 后，先执行 `scripts\setup.ps1`。本机虚拟环境复用已有 Python 包；其他电脑的 setup 会正常安装依赖。无须激活虚拟环境，全部命令明确使用 `.venv\Scripts\python.exe`。

## 现在包含什么

- 8 道**合成演示题**：函数图像 4 道、平面直角三角形 4 道；每道有原图和数学条件改变后的图。
- 原图、同尺寸空白图、切块打乱图、改图；统一缩放、白底与输入画布。
- 每道原图额外做 3 次不同的选项排列，保存显示字母与原选项的映射。
- 默认完整演示共 **56 次模拟请求**，真实模型费用为 0。
- 兼容 OpenAI Chat Completions 的视觉 API，包括配置正确时的阿里云百炼视觉模型。
- 固定样本、随机种子、提示词、图片及配置；SHA-256 校验防止中途换配置混跑。
- 逐请求落盘、断点续跑、失败记录；不自动重试付费请求。
- 本次预算预留和项目累计 100 元预留上限；注意它们是按声明的单次上界预留，并非服务商硬扣费限额。
- 分维度准确率、同题下降百分点与配对 bootstrap 区间、改图旧答案率、选项内容一致性、字母分布、待分析案例。
- 独立模型答案复核计划，复核意见不自动覆盖数学参考答案。
- MathVista 本地数据适配、小批量公开下载入口、通用规范化 JSONL 导入。

**演示题不是公开基准，模拟模型也不是数学模型。不要将演示输出写成真实模型实验结果。**

## 需要你去开通什么

只需要一个支持**图片输入**和**OpenAI 兼容接口**的模型 API。建议先用阿里云百炼的一款低成本视觉模型跑两次，不要买 GPU、不用下载模型权重，也不需要购买聊天网页会员。

官方入口：

- [阿里云百炼](https://bailian.console.aliyun.com/)
- [视觉理解文档](https://help.aliyun.com/zh/model-studio/vision)
- [模型列表](https://help.aliyun.com/zh/model-studio/models)

你需要在控制台获取：**API Key、可用的视觉模型 ID、同地域/业务空间的 OpenAI 兼容 base_url，以及当前计费价格**。不同地域、业务空间和模型的地址可能不同，不能保证旧版通用地址适用。先用最小额度或可用赠送额度，别一次充值 100 元。

### 配置步骤

```powershell
Copy-Item .env.example .env
Copy-Item configs\qwen.example.json configs\qwen.local.json
```

1. 在 `.env` 的 `DASHSCOPE_API_KEY=` 后填写 Key。不要发给聊天助手，也不要把 `.env` 发给别人。
2. 用编辑器打开 `configs/qwen.local.json`：
   - `model`：控制台的视觉模型 ID；纯文本模型不能用于本项目。
   - `base_url`：控制台当前兼容接口地址，截止 `/v1`，不要追加 `/chat/completions`。
   - `extra_body`：按所选模型文档配置。如果支持 `enable_thinking`，建议探索时关闭思考，以减少超时/截断和费用；不支持该字段的模型不要添加。
   - `budget.max_cny`：本次预留上限，初次保留 5 元即可。
   - `budget.reserve_per_call_cny`：你核价后的保守单次费用上界；默认 0.25 元只是演示预留值，**不是实际报价**。
   - 核价后将 `budget.prices_checked_by_user` 改为 `true`。
3. 如需记录 token 费用估算，可加入 `pricing_cny_per_million_tokens: {"input": ..., "output": ...}`（换成合法 JSON 数值）；必须采用所选计费档位，含图片 token 与可能的推理计费。此估算不是账单。

先准备 **1 道题、3 个图片条件、0 次选项打乱**：

```powershell
.\.venv\Scripts\python.exe -m vme prepare --dataset data\demo\items.jsonl --model configs\qwen.local.json --out runs\qwen-smoke-01 --limit 1 --permutations 0 --conditions original blank shuffled
```

这一步只生成计划，不调用模型。再启动前两次真实请求：

```powershell
.\.venv\Scripts\python.exe -m vme run runs\qwen-smoke-01 --execute --max-new-calls 2
```

确认控制台调用成功、答案格式和费用正常，再继续剩余请求：

```powershell
.\.venv\Scripts\python.exe -m vme run runs\qwen-smoke-01 --execute
```

重复执行会跳过已成功的请求。第一次 API 报错即停止；已经失败或发送状态不确定的请求，只有加 `--retry-errors` 才会再次尝试，而且每题请求默认最多尝试两次。重试可能再次计费。若修改模型、提示词或预算，请在源配置中修改并新建 run，不能编辑已有计划。

### 再扩大到完整合成演示

```powershell
.\.venv\Scripts\python.exe -m vme prepare --dataset data\demo\items.jsonl --model configs\qwen.local.json --out runs\qwen-demo-01 --limit 8
.\.venv\Scripts\python.exe -m vme run runs\qwen-demo-01 --execute
```

8 题 ×（4 种图片条件 + 3 次原图选项打乱）= 56 次请求。按默认 0.25 元/次预留，需要 14 元；5 元的配置会提前停下，这是正常的预算拦截。可以减少条件/样本或在新配置中调整本次预算，始终以实际价格与总预算为准。

## 接入真实公开数据

首轮公开题已经完成，下一阶段是同题第二模型比较。官方 Issue #12 的问题题目按“保留官方结果＋另报排除视图”处理。第二模型计划、额度注意事项和启动步骤见 [docs/SECOND-MODEL.md](docs/SECOND-MODEL.md)；免费比较报告生成命令为 `vme compare`。

第二模型现按用户要求改为 `qwen3.7-plus`，旧未执行 Qwen3-VL 计划已归档。官方价格页列其免费额度为无，运行前确认按量价格与账号余额。模型版本、快照及停服风险处理见 [docs/MODEL-LIFECYCLE.md](docs/MODEL-LIFECYCLE.md)；没有供应商保证其服务持续至 2027 年 4 月。

本机现已接入并检查 20 道 MathVista 官方公开题及原图，真实评测计划已准备但未执行。用户下一步启动和来源记录见 [docs/PUBLIC-PILOT.md](docs/PUBLIC-PILOT.md)，双击 `run-public-pilot.cmd` 即可开始最多 80 次请求。

每次准备新数据的真实模型调用前，先执行免费的不看图基线检查：

```powershell
.\.venv\Scripts\python.exe -m vme audit data\exploration-24-v2\items.jsonl --out artifacts\synthetic-baseline-audit
```

打开输出目录的 baseline-report.html，查看固定字母、数字大小排序规则是否高分，并检查重复题干/选项、重复图片、纯色图像。规则成绩只是描述性诊断，不等于独立测试，也不能证明模型实际采用某条规则。

详见 [docs/DATA.md](docs/DATA.md)。推荐先用 MathVista 的少量图片选择题：

```powershell
.\.venv\Scripts\python.exe -m vme download-mathvista --out data\mathvista-small --limit 20
```

**当前机器上已验证 Hugging Face 数据服务存在域名解析问题、GitHub 原始文件存在证书链问题，故真实公开数据下载尚未端到端成功。** 下载入口是可选能力；没有通过关闭 TLS 验证绕过错误。可以浏览器从官方源获取文件后走本地适配：

```powershell
.\.venv\Scripts\python.exe -m vme import-mathvista --metadata D:\Datasets\MathVista\testmini.json --images D:\Datasets\MathVista --out data\mathvista-small --limit 100
```

`--images` 指向能按 JSON 的 `image` 字段拼接出真实文件的目录。导入器只接收选择题，不把开放问答硬转换成选择题；不自动编造难度或图像必要性标签。下载/本地导入都是便利子集，不是官方完整基准分数。第 2 个基准以及 GAOKAO-MM 专用适配留到核对数据发布和许可后扩展，当前没有冒充已经支持。

## 独立模型答案复核

把不同于被测模型、具有前沿能力的视觉模型配置保存为 `configs/reviewer.local.json`，使用它自己的 Key 环境变量。先准备复核计划：

```powershell
.\.venv\Scripts\python.exe -m vme prepare-review --dataset data\demo\items.jsonl --model configs\reviewer.local.json --out runs\review-01 --limit 2
.\.venv\Scripts\python.exe -m vme run runs\review-01 --execute --max-new-calls 2
```

复核请求不传候选标准答案，只传题图和选项，要求给出答案、是否唯一、是否题图一致及简短问题描述。输出 `reports/verification.csv`。支持候选答案只是辅助证据，不会自动修改数据或宣布复核成功。冲突、唯一性不明、题图矛盾的样本需解决或排除。当前合成题由精确算术验证；尚未实现任意公开题目的自动可靠改图。

## 文件结构与结果

```text
app.py                 本地 Streamlit 工作台
configs/               模拟模型、真实 API 配置模板
src/vme/               数据规范、图片处理、计划、调用、统计、复核、命令行
scripts/               安装、启动、免费演示脚本
tests/                 映射、预算、断点恢复、API 协议与统计验证
docs/                  数据规范、设计与实验边界
data/                  生成或导入的数据（不纳入 Git）
runs/<实验>/
  manifest.json        固定样本、配置、系统提示词、哈希、种子
  model.json           不含 Key 的模型配置快照
  trials.jsonl         请求计划、选项映射、参考答案（参考答案不发给模型）
  images/              实际发给模型的图片
  results.jsonl        每次请求的输出、解析、usage、耗时、失败
  status.json          完成状态及费用预留
  reports/
    report.html        可单独打开的报告，无外部资源
    summary.json       机器可读汇总
    accuracy.csv       各维度准确率与 Wilson 区间
    paired.csv         同题配对下降及 bootstrap 区间
    permutations.csv   每题选项内容一致性
    positions.csv      回答位置与同批正确位置分布
    cases.csv          待解释的异常与错误案例
    trials.csv         展平的逐请求结果
    verification.csv   独立复核意见（仅复核实验）
runs/budget-ledger.jsonl  跨实验的保守费用预留台账，不要删除重置
```

查看费用预留：`.\.venv\Scripts\python.exe -m vme budget`。

重新导出已有结果：`.\.venv\Scripts\python.exe -m vme report runs\demo-baseline`。

开发验证：`.\.venv\Scripts\python.exe -m pytest -q`。

## 当前边界

- 已有离线完整流程；真实供应商 API 尚待你的账号和 Key 实测，不能宣称已经测过真实模型。
- 已有 MathVista 本地适配与网络下载入口；尚未完成多公开基准正式实验，也没有立体几何演示题。
- 不训练、不微调；不同 API 内部缩放和系统处理不一定可控，只固定客户端提交内容。
- 难度和图像必要性在未知时保留 unknown/null；维度过小时不作统计结论。
- API 失败/未完成单独计数、不混成解题错误；返回但格式无效或被截断的答案按错误计算。
- 准确率基于已返回请求；配对比较用共同完成题目。正式研究还需报告缺失情况并固定评测批次。
- 选项打乱统计中，同一题的重复不是独立样本；内容一致性按题汇总，不为重复请求计算独立样本区间。
- 不从空白图答对直接推断背题，不从字母频率直接断定位置偏好。
- 本项目文档是操作说明与实验设计记录，不是学校提交报告的代写材料。正式开题及论文由学生独立完成。

