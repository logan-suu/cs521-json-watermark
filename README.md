# CS521：JSON 约束生成与统计水印

本项目研究：在保持 JSON 格式和任务答案正确的前提下，语法约束怎样影响统计水印的可检测性，以及熵感知注入能否改善检测能力与正确性之间的折中。

**当前状态：已完成无水印生成 pilot，A 侧检查通过，待成员 B 独立验收。** 默认模型为 Qwen2.5-1.5B-Instruct；KGW、熵感知 KGW、检测器和正式实验仍待实现。下文的计划范围与已完成内容分别标明。

## 项目文档与结果入口

- [Google Docs：完整 Scope、实验规则与双人分工](https://docs.google.com/document/d/1e4QaFRrZUhxy1eXmLjob3UcY-0oss8w9QlDTrXnkP30)。在线讨论版本。
- [完整 Scope 的仓库快照](docs/PROJECT_SCOPE.md)。便于仓库成员直接阅读，包含 Google 文档全部正文；范围调整后手动同步。
- [CONTRIBUTING.md：协作与发布细则](CONTRIBUTING.md)。README 提供完整协作概览，该文件保留操作细节。
- [交接通知、测试与接收操作指南](docs/HANDOFF_WORKFLOW.md)：如何开交接 Issue、订阅通知、查看 Actions 和独立验收。
- [当前 A → B 交接单](docs/handoffs/pilot-no-watermark-seed42.md)：这次交付了什么、B 如何验收、需要回传什么。
- [运行记录索引](runs/README.md)与首轮 [pilot-no-watermark-seed42](runs/pilot-no-watermark-seed42/)。读取结果无需下载模型权重。
- [当前 pilot 输入与参考答案](data/pilot.jsonl)、[schema](data/schemas/)。

## 第一次交接：照着这份教程做

**约定：一次完整交付开一个 Issue，所有通知、报告和接收结论都回复在这个 Issue 里。** Issue 是这次交接的讨论单；`run_id` 是一批实验的唯一编号；commit SHA 是 Git 提交的版本号；Actions 是 GitHub 自动运行检查的地方。

| 你的角色 | 从哪里开始 | 做完的标志 |
| --- | --- | --- |
| A 交付生成结果 | 下面的第 1 步 | 文件已推送，交接 Issue 写明版本、内容和验收方法 |
| B 收到生成结果 | 下面的第 2 步 | 回复验收报告与接收／退回结论；接收时关闭 Issue |
| B 交付数据或评测 | 本节最后的“B 向 A 交接” | A 按同样流程回传验收结论 |

先确保双方已加入这个**私有仓库**。B 接受仓库邀请并登录 GitHub 后，才看得到文件和 Issue。当前已备好结果、模板和检查程序，**尚未创建实际交接 Issue，B 也尚未确认接收**。

### 第 1 步：A 发起交接，把这次交付说清楚

1. 把代码和本次结果推送到仓库。结果放在新的 `runs/<run_id>/`；修复后重新生成的结果使用新编号，保留旧记录。
2. 运行本节第 4 步的验收命令，再按第 3 步查看这次提交的 Actions。记下**完整提交 SHA、检查链接和结果**。点击仓库最新提交旁的版本号可以打开提交页并复制 SHA。
3. 打开 [新建交接 Issue](https://github.com/logan-suu/cs521-json-watermark/issues/new?template=handoff.yml)，选择“**双人项目交接**”，按表单填写。下面是当前 pilot 的填写示例；`<...>` 要换成实际内容：

   ```text
   标题：[交接] A → B：pilot-no-watermark-seed42
   交接方向：A → B：生成结果／方法
   运行编号、数据版本及提交 SHA：pilot-no-watermark-seed42；<完整提交 SHA>
   接收方 GitHub 用户名：<B 的 GitHub 用户名>

   本次交付与范围：
   - runs/pilot-no-watermark-seed42/：20 条原始输出、配置、摘要及校验值。
   - data/pilot.jsonl 与 data/schemas/：对应输入、参考答案和两类 schema。
   - 无水印；seed=42；每类 10 条；用于接口联调。
   - 当前不包含 KGW、熵感知 KGW 或水印检测结果。
   - 文件链接：<粘贴对应文件／目录的 GitHub 链接>

   如何验收：
   - 按 README 第 4 步运行当前 pilot 的验收命令。
   - Actions：<本次提交的检查链接>
   - 报告：reports/pilot-no-watermark-seed42/REPORT.md
   - 预期：PASS；20 个唯一结果；JSON、schema、参考答案检查均为 20/20。
   ```

4. 提交 Issue 后，在右侧 **Assignees** 指定 B；双方都在这个 Issue 点 **Subscribe**。GitHub 通知中心可以看到更新，邮件是否发送取决于个人通知设置。把 Issue 链接作为这次交接的统一入口。

后续交付要写出“**相对上次增加或修改了什么**”。例如“新增普通 KGW 的 20 条输出，数据沿用 v1，偏置参数见 manifest”，不要只写“代码更新了”。

### 第 2 步：B 先确认收到，知道要看哪些文件

打开 A 发来的 Issue，核对运行编号、提交 SHA、交付内容和预期标准。先在该 Issue 回复：

```text
已收到 pilot-no-watermark-seed42，开始验收。
验收完成后我会在本 Issue 回传报告和接收／退回结论。
```

当前 pilot 需要看的文件如下；网页上点击即可阅读，无需下载模型：

| 文件 | 用来回答什么问题 |
| --- | --- |
| [当前交接单](docs/handoffs/pilot-no-watermark-seed42.md) | 这次交了什么、已知限制和接收标准是什么？ |
| [data/pilot.jsonl](data/pilot.jsonl)、[data/schemas/](data/schemas/) | 输入是什么，正确答案和结构要求是什么？ |
| [results.jsonl](runs/pilot-no-watermark-seed42/results.jsonl) | 模型实际生成了什么？按 `sample_id` 对应输入；一行是一条记录。 |
| [manifest.json](runs/pilot-no-watermark-seed42/manifest.json) | 用的模型、方法、种子和生成参数是什么？ |
| [summary.json](runs/pilot-no-watermark-seed42/summary.json)、[handoff.json](runs/pilot-no-watermark-seed42/handoff.json) | A 报告的数量、运行编号及文件校验值是什么？ |

这些快捷链接指向 `main`。正式验收以 Issue 标明的提交为准：点击该提交页的 **Browse files** 查看当时的文件；分享文件链接时可按 `y` 切换为固定提交链接，避免后续更新改变所指内容。

### 第 3 步：B 在网页上查看自动测试和报告

1. 打开 [Actions → Handoff checks](https://github.com/logan-suu/cs521-json-watermark/actions/workflows/handoff-checks.yml)，选择 **Issue 中那个提交 SHA** 的运行。也可以直接打开 A 提供的 Actions 链接。不要只看列表中任意一个绿色勾。
2. 看 **Summary** 中的验收报告：应显示 `PASS`，且当前 pilot 的 `planned`、`recorded`、`json_valid_count`、`schema_valid_count`、`reference_exact_match_count` 都是 **20**。
3. 想看测试细节，点击 **Jobs → Offline handoff checks (no model)**。`Test data and receiver checks` 显示轻量单元测试，`Recompute pilot handoff checks` 显示对原始结果重新验收的日志；失败时展开红色步骤。
4. 在 **Artifacts** 下载 `handoff-report-<提交 SHA>`，解压后打开 `REPORT.md`；`report.json` 是供代码读取的同一份报告。附件保留 **14 天**，需要长期留存就及时下载。

可以先看[一次已通过的示例运行](https://github.com/logan-suu/cs521-json-watermark/actions/runs/40145753914)熟悉页面；它只证明对应历史提交的检查通过，不能替代新交付的检查。

**当前 CI 固定验收 `pilot-no-watermark-seed42`。** 新增运行目录后，A 必须提供该运行的本机验收报告，或在 workflow 中增加对应验收步骤；现有绿色勾不会自动覆盖新运行。CI 不下载模型、不重新生成文本，也不计算水印 TPR／FPR。

### 第 4 步：B 在自己电脑独立验收

网页报告看完后，建议在自己的电脑再运行一次。**只需 Git 和 Python 3.10 或以上，无需 GPU、模型权重、PyTorch 或 Transformers。** 以下命令在 macOS／Linux 终端执行。

**第一次使用仓库：** 接受仓库邀请，配置好 GitHub 的 Git 访问权限后，进入你想保存项目的目录，执行：

```bash
git clone https://github.com/logan-suu/cs521-json-watermark.git
cd cs521-json-watermark
python3 --version
python3 -m venv .venv-review
.venv-review/bin/python -m pip install -r requirements-review.txt
```

先确认 `python3 --version` 至少为 3.10；macOS 自带的 3.9 不适用。已经安装 `uv` 时，也可用下面两行代替创建环境和安装依赖的两行命令：

```bash
uv --cache-dir .cache/uv venv --python 3.11 .venv-review
uv --cache-dir .cache/uv pip install --python .venv-review/bin/python -r requirements-review.txt
```

**每次验收先对齐版本：** 在仓库根目录执行下面三行，把 `<完整提交SHA>` 替换成 Issue 中的实际版本号，去掉尖括号。自己的修改先提交或保存。

```bash
git fetch origin
git switch --detach <完整提交SHA>
git rev-parse HEAD
```

最后一行的输出应与 Issue 一致。`--detach` 表示暂时只查看这个固定版本，适合验收；完成后执行 `git switch main` 返回主分支，再用 `git pull --ff-only` 更新。需要开发时，先返回自己的工作分支。

**验收当前 pilot：** 以下命令都在包含 `README.md` 的仓库根目录执行：

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-seed42 --require-all-correct
```

成功时终端显示 `pilot-no-watermark-seed42: PASS — report: ...`，退出码为 0。打开本机 `reports/pilot-no-watermark-seed42/REPORT.md`，核对上一步列出的五项数量均为 20、数据一致性通过，并查看所用提交和工作区状态；`FAIL` 或退出码 1 表示需要查看报告中的“问题”。

还想自己运行 CI 中的轻量单元测试，可执行：

```bash
PYTHONPATH=src .venv-review/bin/python -m unittest discover -s tests -p 'test_handoff*.py' -v
```

<details>
<summary>Windows PowerShell 对应命令</summary>

接受邀请、克隆并进入仓库后，使用已安装的 Python 3.10 或以上：

```powershell
py --version
py -m venv .venv-review
.venv-review\Scripts\python.exe -m pip install -r requirements-review.txt
$env:PYTHONPATH = "src"
.venv-review\Scripts\python.exe -m json_watermark_pilot verify --run runs/pilot-no-watermark-seed42 --require-all-correct
.venv-review\Scripts\python.exe -m unittest discover -s tests -p 'test_handoff*.py' -v
```

</details>

`reports/` 是本机文件夹，被 Git 忽略，**不会自动传给 A**。请把 `REPORT.md` 和 `report.json` 压缩成 ZIP，在交接 Issue 的评论框拖入上传；也可以直接粘贴文字报告并附对应 Actions 链接。验收程序从原始输出、参考答案和 schema 重新计算正确性，核对文件校验值、覆盖和日志结构；不加载 tokenizer，不重算 token 解码或模型概率。

`--require-all-correct` 是当前简单 pilot 的接收标准。正式实验中模型可能答错，届时应按约定省略该选项、如实报告正确率；不能为了让检查通过删掉失败样本。对新批次，把命令中的路径换成 `runs/<新 run_id>`，同时使用该批次约定的验收标准。

### 第 5 步：B 回传结论，完成或退回交接

**验收通过：** 在原交接 Issue 回复下面内容，替换尖括号部分，勾选表单中的接收方进度，再由 B 关闭 Issue：

```text
验收对象：pilot-no-watermark-seed42
实际验收提交：<git rev-parse HEAD 的完整输出>
验收方式：本机独立运行 README 中的 verify 命令
报告：<上传包含 REPORT.md／report.json 的 ZIP，或粘贴文字报告；附对应 Actions 链接>
结果：PASS；计划 20 条，实际 20 条；JSON／schema／参考答案均为 20/20。
结论：接收本次无水印 pilot，可用于后续评测接口开发。
问题：无。
```

如果只查看了网页报告，验收方式写“查看对应提交的 Actions 报告”，并说明尚未本机复跑。不要把网页查看写成独立复现。

**验收发现问题：** 在同一个 Issue 回复以下格式，保持 Issue 打开。A 修复后在这里补充新版本和报告，B 再次验收；不用另开聊天重新讲背景。

```text
验收对象／提交：<run_id>／<完整提交 SHA>
结论：需要修改，暂不接收。
问题定位：sample_id=<编号>，method=<方法>，seed=<种子>。
复现命令：<原样粘贴执行的命令>
实际结果／预期结果：<具体差异；环境问题则附错误日志>
报告或日志：<附件／链接>
需要 A 处理：<缺文件、配置不符、输出错误等具体事项>
```

**交接完成的标准：文件可访问、有明确版本和报告、接收方已回复接收、Issue 已关闭。** `ready` 只表示发起方准备好交付，`PASS` 只表示自动检查通过；人工接收由接收方本人确认。

### B 向 A 交接：仍用同一套流程

新建交接 Issue，方向选择 **B → A**，把接收人换成 A（`logan-suu`），然后交换上述发起方／接收方角色：

| B 交付什么 | Issue 必须写什么 | A 如何验收 |
| --- | --- | --- |
| 数据和 schema | 数据版本、文件链接、样本数量、参考答案、划分、检查命令和接口变化 | 检查编号／字段是否兼容，先跑约定的小批次生成，回传结果 |
| 检测器或评测结果 | 输入 `run_id`、评分代码提交、依赖、完整复现命令、指标／图表位置、预期结果与已知限制 | 运行 B 提供的命令，核对指标或复现一张主图，回传报告 |

B 提供的命令要能从仓库根目录执行，并写明输出到哪里。**当前 `verify` 只验收已有生成记录；B 的正式数据集、检测器和图表需另附自己的检查或复现命令。**

### 卡住时先看这里

| 现象 | 处理方法 |
| --- | --- |
| 仓库链接是 404／无法克隆 | 确认登录的是受邀账号、已接受私有仓库邀请；克隆还需要配置 Git 的 GitHub 认证。 |
| `No module named json_watermark_pilot` | 回到仓库根目录，完整复制包含 `PYTHONPATH=src` 的命令；Windows 先设置上面的环境变量。 |
| 找不到 `.venv-review` 或 `jsonschema` | 先执行创建轻量环境和安装 `requirements-review.txt` 的命令。 |
| Actions 红色、验收 `FAIL` | 打开失败步骤和 `REPORT.md` 的“问题”，按退回模板在原 Issue 附日志。 |
| 本机报告说工作区有修改 | 检查 `git status`，记录修改内容；用已提交且双方约定的版本重新验收。 |
| 找不到报告或附件已过期 | 本机报告在 `reports/`，不会自动上传；Actions 附件过期后可本机重跑，或由有权限的成员重跑 workflow。 |

## 研究问题与计划范围

1. 同一任务的弱、中、强三种约束下，普通 KGW 的检测率、正确率及约束后的熵怎样变化？
2. 在选择空间较大时才注入水印，能否减少正确性损失，并在相近正确率下改善检测？
3. JSON 内容不变、仅重新序列化后，检测表现怎样变化？

| 项目 | 课程项目的核心计划 |
| --- | --- |
| 模型 | 1 个可访问 logits 的开源小模型；第二个模型作为扩展 |
| 任务与数据 | 字段抽取及规则分类；5 类 schema、约 200 个独立输入，均有参考答案 |
| 约束强度 | 每个输入对应弱、中、强三版；尽量保持业务字段与正确含义一致 |
| 方法 | 无水印、普通 KGW、熵感知 KGW，统一基础解码设置 |
| 数据划分 | 约 50 个输入调参与校准，150 个输入最终测试；同一输入的各版本归于同一划分 |
| 重复与规模 | 3 个采样种子，约 5,400 次生成；少量调参与第二密钥复核另计 |
| 主要指标 | 目标 FPR 5% 下的 TPR，并报告测试集实际 FPR、正确率与置信区间 |
| 解释与辅助指标 | 约束后的熵、输出长度、合法率、激活位置比例和延迟开销 |
| 鲁棒性 | 紧凑化、改变缩进、语义允许时重排对象键；带水印与无水印输出接受同样处理 |
| 完成标准 | 可复现流程、受控评测、失败条件解释、报告与展示；改进方法不必一定胜出 |

熵感知方案先采用简单门控：在语法约束后的分布上计算熵，超过阈值才施加普通 KGW 偏置；核心范围固定检测器。参数和检测阈值仅在校准集上选择，然后冻结。训练／微调、通用容量定理、7B 模型和全面攻击评测不属于最低交付。

资源不足时，可在查看正式测试结果之前按 Scope 约定缩小数据规模。当前 20 条 pilot 是接口试验，不是上述约 200 个正式输入的一部分。

## 成员 A、成员 B 与共同职责

成员 A 目前由 `logan-suu` 负责。成员 B 的账号待加入，职责按以下模块划分。

| 工作模块 | 成员 A：生成与水印 | 成员 B：数据与评测 |
| --- | --- | --- |
| 数据与 schema | 核对三档约束可实际解码、语义要求可执行 | 主责模板、输入、参考答案、正确性规则和数据划分 |
| 生成方法 | 主责模型接入、约束解码、普通／熵感知 KGW | 用固定样本验证输出与评分接口 |
| 共享逻辑 | 提供生成端使用的密钥派生、green-list 和 tokenizer 配置 | 复用共享逻辑，用固定 token 序列核对检测端一致性 |
| 检测与统计 | 配合排查生成／检测不一致 | 主责检测器、阈值校准、TPR／FPR、置信区间 |
| 运行与日志 | 主责运行清单、队列、失败恢复、token／熵／耗时记录 | 核对样本覆盖、重复、失败处理及可追溯性 |
| 鲁棒性与图表 | 配合重分词和异常输出排查 | 主责重新序列化、等价性检查、分析和绘图 |
| 报告与复现 | 主笔方法／实现／成本；交叉复现评分和主图 | 主笔数据／实验／分析；交叉复现小规模生成 |

两人共同确定研究问题、接口、正式实验参数及解释边界；共同完成动机、相关工作、讨论、局限、结论和展示。每人都承担代码、实验及写作，按交付与验收结果平衡工作量。

## 协作方式：通过运行编号交接

日常流程为：**B 提交数据版本 → A 生成 → A 发布运行记录 → B 验收与评测 → 双方解释结果。**

1. **先约定接口。** B 提供样本编号、输入、schema、参考答案和划分；A 按相同编号输出。先用约 20 条 pilot 联调。
2. **代码按版本共享。** 各自维护主责模块，可用短期分支及 pull request 交叉审阅；共享函数、schema 和划分的变动由双方确认。
3. **运行结果按编号共享。** 本机生成到被忽略的 `outputs/`；验收后发布到新的 `runs/<run_id>/`。已发布的原始记录保持不变，配置变化使用新编号。
4. **生成和评测可以并行。** B 先用固定样例开发评分和检测，随后离线读取 A 的结果；共享 GPU 时由 A 管理生成队列。
5. **问题精确定位。** B 回报运行编号、样本编号、方法、种子、实际现象与预期；A 修复后交一个小批次复核。

目前的运行记录较小，随 Git 共享。未来的大型结果可存入共享存储，仓库保留位置、配置及文件校验值。Google 文档同步与运行记录发布仍按文档手动进行；交接自动验收已提供命令，并接入 GitHub Actions。

## 什么时候交接、交接什么

| 节点 | A 交付 | B 的反馈与验收 |
| --- | --- | --- |
| 现在：无水印 pilot 跑通 | 当前 20 条原始输出、数据、schema、配置与日志 | 独立读取并关联样本，重新计算格式和字段正确性 |
| 每增加一种水印方法 | 同一批 pilot 的新输出、参数及共享算法逻辑 | 核对检测逻辑，确认能计算分数与追踪异常 |
| 正式实验之前 | 校准集输出、配置和计划运行清单 | 校准阈值；双方冻结数据、参数与评分规则 |
| 正式实验过程中 | 完成批次的结果、覆盖清单和失败记录 | 检查配对条件、漏跑／重复及异常 |
| 写报告之前 | 全部原始结果、代码版本、环境和复现说明 | B 复现评测，A 复现至少一张主图，共同审阅结论 |

一次完整的运行记录包含：

- `manifest.json`：模型实际版本、tokenizer、参数、种子、方法、密钥标识与数据指纹。
- `results.jsonl`：每条原始输出、样本编号、token、熵、耗时、停止原因及失败状态。
- `summary.json`：计划数、已记录数、成功／失败数及基础检查。
- `environment-freeze.txt`：实际运行环境快照。
- `handoff.json`：运行编号、交接状态与数据／结果文件校验值。

`ready` 表示 A 已准备好交接，不代表 B 已独立验收。B 应从原始输出和参考答案重新计算指标，不能只把 A 的 summary 当成独立验证。水印接入后，B 还需要实际实验密钥及派生规则、上下文长度、green-list 函数和 token 处理约定；仅有 `key_id` 不足以检测。

## 四个里程碑与当前进度

- **M1：无水印端到端跑通。** A 的生成与保存、两类 schema、20 条 pilot 及基础检查已完成；待 B 独立读取和复核。
- **M2：方法与规则冻结。** 待实现两种水印、检测器和正式数据集；仅用校准集选参数，双方确认配置。
- **M3：正式实验完成。** 按冻结清单生成，完成统计、第二密钥复核、序列化与长度分析。
- **M4：交叉复现与报告。** 两人复现对方关键流程，完成报告和展示，再考虑第二模型等扩展。

每个里程碑共同验收一次，平时每 2–3 天简短同步进度和阻塞。

## 仓库结构

```text
data/                         输入、参考答案与 schema
docs/PROJECT_SCOPE.md         完整 Scope 快照
src/json_watermark_pilot/     当前生成流水线及基础检查
tests/                       已有自动检查
runs/                        已发布的原始运行记录
outputs/                     本机输出，不提交
.cache/                      本机模型／下载缓存，不提交
CONTRIBUTING.md              协作与发布细则
```

## 已包含的内容

- 两类固定 schema：订单平面对象、工单嵌套对象，各 10 个带参考答案的输入。
- Schema 通过 LM Format Enforcer 在逐 token 解码时执行，不靠事后修复 JSON。
- 固定字段顺序、不允许结构空白；所有样本共享各自家族的 schema，合法类别和 ID 不按答案收窄。
- 单模型、单采样种子；温度 0.8，关闭 top-k/top-p 截断，输出上限 128 token。
- 逐条保存原始输出、token、受约束分布的熵、耗时、停止原因及基本合法性检查。
- 保存模型实际提交版本、依赖版本和数据指纹；同目录可续跑，配置不一致时拒绝混写。

这 20 条记录均为 `split=pilot`、`constraint_level=pilot`，**不要并入最终测试集**。本次没有弱／中／强三档，也没有水印或检测率评估。参考答案用于校验，不发送给模型。

## 本次验收结果（2026-10-24）

已用真实模型完成 `outputs/pilot-seed42/` 的 20 条记录：两类各 10 条，JSON 可解析、符合 schema、参考字段精确匹配均为 20/20。另已核对紧凑格式、字段顺序、token 与文本及 EOS 的一致性、熵日志有限性，并验证再次执行不重复写入。加入接收端检查后，完整本机测试共 12 项通过，其中轻量接收环境／CI 运行 10 项。这是简单受控输入上的流程验收，不是模型泛化能力或水印效果结论。

## 运行

在本目录执行。需要 Python 3.10 或以上；macOS 自带的 Python 3.9 不适用。首次下载模型约 3.1 GB，权重保存在本项目 `.cache/huggingface`，不会覆盖其他模型。

```bash
uv --cache-dir .cache/uv venv --python 3.11 .venv
uv --cache-dir .cache/uv pip install --python .venv/bin/python -e .
.venv/bin/python -m json_watermark_pilot prepare
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m json_watermark_pilot run --device auto
```

安装使用项目独立环境和固定版本，不修改系统环境。macOS 优先使用 MPS，支持 CUDA 的机器优先使用 CUDA，其余情况使用 CPU。首次加载和一次预热不计入逐条生成耗时；不同 schema 的首次使用仍可能有解析缓存开销，因此 pilot 耗时不用于严格性能结论。

本机试运行使用 Python 3.13.5 和 MPS BF16。已确认该模型在本机 MPS 的 FP16 前向计算会产生非有限 logits，而 BF16 正常；因此生成器显式使用 BF16。CPU 使用 FP32；CUDA 优先使用硬件支持的 BF16。

LM Format Enforcer 0.11.3 构建 token enforcer 时会覆盖传入的 parser 配置；本项目在构建后应用字段顺序与空白策略，并用无需下载模型的回归检查验证多字符空白 token 和乱序字段被排除。

当前 schema 的字符串均是不含空白的枚举。后续增加自然语言／自由字符串字段时，需重新验证字符串内部空白的处理，不能直接把本版零空白策略视为通用文本规则。

同一命令再次执行会跳过已记录输入，不重复追加；中断前完整保存的行会保留。失败行也保留，不会悄悄重试后抹掉失败。检查后可用新的输出目录重跑。中断造成的损坏末行会明确报错，不自动删除。

```bash
.venv/bin/python -m json_watermark_pilot run --seed 43 --output-dir outputs/pilot-seed43
```

## 给成员 B 的交接

共享仓库中直接读取 `data/` 与 `runs/pilot-no-watermark-seed42/`。本机生成目录为 `outputs/pilot-seed42/`，仓库内的 `runs/` 是经过验收的同一批结果快照。模型缓存和虚拟环境无需交接。

- `data/pilot.jsonl`：输入、参考答案、schema 家族和唯一编号。
- `data/schemas/*.json`：两种原始 schema。
- `manifest.json`：配置、指纹、模型实际版本、设备和依赖版本。
- `results.jsonl`：每行一条真实生成记录；按 `sample_id` 与输入关联。
- `summary.json`：数量、完成状态、格式检查、参考答案精确匹配等接线检查。

`output_text` 是模型直接输出，未解析后重写，也未修复。`token_ids` 与原始文本对应，不含停止 EOS；`generated_token_ids` 另外保留 EOS。`token_trace` 包含每次采样（包括 EOS）的 token ID、熵（自然对数）和有正概率的合法候选数量；`entropy_summary` 排除 EOS。熵在 grammar mask 和温度之后计算，本版没有后续 top-k/top-p 截断，也没有水印偏置。

`json_valid`、`schema_valid` 与 `reference_exact_match` 是不同检查。格式正确的答案仍可能抽错字段；精确匹配只适用于这批受控任务，不替代成员 B 的最终语义评测。`status=truncated` 表示达到上限未生成 EOS，即使可解析也不计为正常完成。

采样种子和配置有记录，但不同设备／依赖／执行版本不保证逐 token 相同。续跑会校验运行版本；严格复现请使用相同环境。

## 第一阶段验收

1. 20 个唯一输入均有对应生成记录，两类各 10 条。
2. 每条结果均可读取，生成失败或截断有明确状态。
3. 生成文本通过 JSON 与 schema 检查；内容正确性单独报告。
4. 再次执行同命令不重复生成；成员 B 能独立读取交接文件。

参考实现依据：[Qwen 模型说明](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)、[LM Format Enforcer](https://github.com/noamgat/lm-format-enforcer)。
