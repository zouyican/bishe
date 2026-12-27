# 下一步：固定同题比较第二个视觉模型

## 已核对的公开勘误

MathVista 官方 Issue #12（Wrong answer to problems）确实记录了题目 950 的 f/g 命名、斜率与 positive 标签冲突。维护者在 2024-02-12 回复：为保证当前评估一致性，保留这些有错误或歧义的样本，计划在新版本修正。

- Issue：https://github.com/lupantech/MathVista/issues/12
- 维护者回复：https://github.com/lupantech/MathVista/issues/12#issuecomment-1938065309
- 原始 API 回包快照：artifacts/mathvista-errata。

Issue 状态 closed 不代表我们下载的 testmini 标签已被修正。当前仍是 positive。配置 configs/errata-mathvista.json 记录勘误和诊断排除策略；不改官方答案、不删除原图、不覆盖原始回包。

每个模型同时报告：原始 20 题官方标签口径；排除 950 后 19 题诊断口径。不能把后者称为完整 MathVista 分数，也不能把事后校对后的视图说成独立确认性实验。

## 第二模型选择

按用户对服务下架的顾虑，改用百炼 qwen3.7-plus：支持图片理解，可使用当前百炼地域/业务空间的通用 Key。旧 Qwen3-VL 未执行计划已归档，不再作为启动目标。平台文档可访问并列出了新模型；我们无法看到用户账号的授权与余额。

它与 Qwen4-Max 同属 Qwen 系列；此阶段是模型/版本对照，不等于独立模型家族的交叉验证。最终可增加不同系列模型，模型复核也优先选择不同系列。

官方文档：https://help.aliyun.com/zh/model-studio/vision
计费：https://help.aliyun.com/zh/model-studio/model-pricing

目前官方价格页的该模型中国内地常规低输入档（单次输入不超过 256K Token）列为原价每百万输入 2 元、非思考输出 8 元，页面另有临时折扣；免费额度标为无。按首模型上一轮用量估算约 0.12 元，但新模型 token 计数与输出可能不同，更长输入、地域/部署范围和后续价格变更也会影响计费，仍以控制台实际选择为准。

不共享 Qwen4-Max 的剩余免费额度。请查看 qwen3.7-plus 的控制台价格、账号余额和模型授权；若确无免费额度，按量调用会产生费用，用完即停开关可能不可开启。先做两次小额连通测试，不购买服务器、训练服务或大额套餐。

生命周期与正式实验版本策略见 MODEL-LIFECYCLE.md。没有取得供应商承诺，不能保证当前 ID 到 2027 年 4 月一定可调用。日期快照可以减少别名漂移，但同样可能停服。

## 已准备的固定实验

- 数据：同一批 20 题、同一官方原图。
- 原图、空白图、打乱图、一次选项打乱，共 80 次。
- 种子、题目顺序、图片字节、选项排列、系统提示词、temperature=0、max_tokens=128、enable_thinking=false 均与首模型一致。
- 差异：模型 ID 从 qwen4-max 改为 qwen3.7-plus。保留模型实际回包名，客户端无法保证平台内部图片处理完全相同。
- 计划：runs/qwen37-mathvista-pilot-01。
- 配置：configs/qwen37.mathvista-pilot.local.json。
- 本轮 Token 停止阈值 150,000，单次预留 4,000 Token；本轮货币预留上限 25 元。80 次按本地保守值预留 20 元，不是实际收费。
- 已有累计本地预留 66 元不清空；本批全部请求后约 86 元，仍在项目 100 元预留上限内。更后续实验须核对真实计费与保守预留，不能删除台账绕过限制。

本次只准备了计划和待运行报告，没有发送模型请求。

## 操作

无需填写新 Key（若 Key 自定义限制模型范围，需允许新模型）。确认第二模型授权、按量价格和可用余额后，先只发两次：

```powershell
.\.venv\Scripts\python.exe -m vme run runs\qwen37-mathvista-pilot-01 --execute --max-new-calls 2
```

确认没有 API 错误，且控制台用量和账单符合预期，再双击 run-second-model.cmd，完成其余 78 次并自动生成比较报告。已成功的两次会跳过。

也可以手动：

```powershell
.\.venv\Scripts\python.exe -m vme run runs\qwen37-mathvista-pilot-01 --execute --max-new-calls 80
.\.venv\Scripts\python.exe -m vme compare runs\qwen-mathvista-pilot-01 runs\qwen37-mathvista-pilot-01 --errata configs\errata-mathvista.json --out artifacts\mathvista-model-comparison
```

比较命令免费，只读已有回包，检查输入和解码协议一致；不一致则拒绝混比。待运行结果显示待运行，不能当作零分。

报告：artifacts/mathvista-model-comparison/comparison.html。

## 这一轮回答什么

第二模型在同题上是否同样出现空白图仍高分、打乱图仍可答、选项内容稳定？两个模型差异是否集中在函数图、文字条件较充分的几何题或图像编号关系题？

在扩展题量前，还要独立复核题干是否充分、已知标注问题、来源重复。不能通过模型是否答对来自动给题目标注“需要图片”，以免循环定义。完成同题对照后再扩展第二个公开基准和可靠反事实子集。
