# 数据接入规范

## 当前已获取的官方资料

2026-12-25：通过可用的 GitHub 官方 API 获取 MathVista 官方 testmini 元数据（1,000 题，其中 540 道选择题）、README 与 LICENSE，保存在 data/raw/mathvista-official。随后通过官方 visualizer 指向的图片仓库成功获取 20 道试运行题的原图，并完成本地校验，见 docs/PUBLIC-PILOT.md。

官方文件 Git blob SHA：testmini.json 为 1f4aee19b503e50dbb23a0dd74f475538de29e45；README.md 为 3692bb0e6f4d586d65c387aec26ef4b3fb8dd204；LICENSE 为 33bec29d5181dfd57411f387bf7a0e60da1946d7。

资料许可说明：新增数据贡献按 CC BY-SA 4.0，源图片和原始问题权利归原作者，需保留具体 source 信息；官方允许用作测试集，禁止作为训练集使用。本项目仅做评测，不训练模型。

官方 visualizer 的 explore.js 明确使用 mathvista/data GitHub 仓库作为图片源，因此可以通过可用的官方 GitHub API 获取少量原图，并固定图片仓库 commit，而无须下载整份图像压缩包：

```powershell
.\.venv\Scripts\python.exe -m vme download-public-pilot --metadata data\raw\mathvista-official\data-testmini.json --out data\mathvista-pilot-20
```

这批 pilot 预先固定随机种子 2027，选取 FunctionQA 8 题、GeoQA+/Geometry3K/UniGeo 各 4 题，共 20 题；只取 testmini 中的选择题、函数图或几何图，不根据模型作答结果选题。来源文件哈希、选中 ID、图片仓库 commit 与每张图的 blob SHA 保存在 provenance.json。四个 component source 同属于 MathVista，不能宣称已经完成四个独立 bench 的评测。

## 公开数据来源

第一阶段实现 MathVista 的选择题导入：

- 官方仓库：https://github.com/lupantech/MathVista
- 数据卡与文件：https://huggingface.co/datasets/AI4Math/MathVista

使用时记录所下载的版本/修订、split、样本 ID、许可及来源信息。MathVista 包含来自不同来源的数据，不能只查看仓库代码许可证就认为所有图片可重新发布。项目默认把下载数据及实验产物排除在 Git 之外。

`download-mathvista` 尝试从 Hugging Face 官方 datasets-server 的 `rows` API 获取小批量 `testmini` 记录和图片。它扫描前面的行，选取有参考答案和图片的选择题，是方便调试的便利样本，不是随机代表性抽样。若 API 的字段、访问策略或图片结构变化，则使用本地导入。命令不自动尝试第三方镜像。

当前网络环境对上述两个文件服务分别出现 DNS 与证书链问题。可以用浏览器获取官方文件；若使用组织证书，配置受信任的 CA 文件，例如 `REQUESTS_CA_BUNDLE`。不建议关闭证书验证。数据服务下载代码已做本地结构测试，但真实下载未通过当前网络验证。

### 本地 MathVista 格式

支持以 pid 为键的 JSON 对象或记录数组：

```json
{
  "123": {
    "pid": "123",
    "question_type": "multi_choice",
    "question": "What is the value shown in the graph?",
    "choices": ["3", "5", "7", "9"],
    "answer": "5",
    "image": "images/123.jpg",
    "metadata": {"category": "example"}
  }
}
```

`answer` 按**内容**映射，不能预设为 A/B/C/D。原始开放问答题会跳过；缺图、无法唯一匹配答案等原因写入导入清单。导入器不会从包含提示词模板的 `query` 字段读取题目，只用 `question`。

```powershell
.\.venv\Scripts\python.exe -m vme import-mathvista --metadata D:\Datasets\MathVista\testmini.json --images D:\Datasets\MathVista --out data\mathvista-small --limit 100
```

上例会访问 `D:\Datasets\MathVista\images\123.jpg`。

## 任意基准的统一格式

一个 `items.jsonl` 文件，每行一个 JSON 对象，图片路径相对该文件所在目录：

```json
{"id":"source-001","dataset":"YourBenchmark","question":"What is the length?","choices":["3","4","5","6"],"answer":2,"image":"images/001.png","topic":"plane_geometry","difficulty":"unknown","image_required":null,"provenance":{"type":"public_dataset","source":"official URL","source_id":"001"}}
```

- `answer`：从 **0** 开始的选项下标，以上例子表示内容 `5`。
- `choices`：2—26 个非空、不重复的字符串。
- `id`：在文件中唯一；同一道题跨条件保持同一 ID。
- `difficulty`：`easy/medium/hard/unknown`；没有可靠标注就保留 unknown。
- `image_required`：`true/false/null`，null 表示未知。不要凭原始答案是否正确就打标签。
- `topic`：优先沿用公开数据集标签；跨基准统一标签需要另行制定映射，不可任意合并。
- `provenance`：来源、版本、split 和原始 ID，尽可能完整保留。

```powershell
.\.venv\Scripts\python.exe -m vme validate D:\Datasets\MyBenchmark\items.jsonl
.\.venv\Scripts\python.exe -m vme import-jsonl D:\Datasets\MyBenchmark\items.jsonl --out data\my-benchmark
```

## 反事实扩展

只有验证过的样本才添加 `counterfactual`。它继承原题并覆盖图片、答案，必要时覆盖题干/选项：

```json
{
  "counterfactual": {
    "image": "images/001-cf.png",
    "answer": 3,
    "verification": {
      "status": "verified",
      "method": "exact_calculation_plus_independent_review",
      "evidence": {
        "reference_result": 6,
        "unique_choice": true,
        "record": "local verification record path or stable ID"
      }
    }
  }
}
```

验证字段是可审计证据的记录规范，**填写 verified 并不等于程序已经证明任意题的正确性**。内置合成题用明确公式验证，其余题仍需提供真实独立计算/复核材料。

Demo 要求改图后答案内容改变，并把旧正确答案保留为新选项之一，才能统计“仍答旧答案”。如果必须修改选项内容，应记录原因；这种情形同时改变了选项信息，解释时不能声称只改变了图像。优先保持题干与选项完全一致，只改变由图片承载的数学条件。

不接受“改了图中文字却未更新题干中的同一数值”的矛盾题。图中条件须可读、数学上有效、答案唯一。最终诊断集应另存排除清单、变换参数和复核记录。

## 跨数据集去重

当前版本只检查文件内重复 ID，尚未实现图片/题目近似去重。MathVista 等集合可能包含来自其他基准的题，正式多基准实验须核对来源 ID、文字与图片，不能把重复题视为独立证据。不同版本的同一道题也需要分组抽样及统计。

