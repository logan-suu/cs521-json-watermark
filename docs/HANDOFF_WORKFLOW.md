# 交接操作指南

[返回 README](../README.md) · [首次交接示例](handoffs/pilot-no-watermark-seed42.md) · [最新开发实验交接](handoffs/development-v1.md)

**约定：一次完整交付开一个 Issue，所有通知、报告和接收结论都回复在这个 Issue 里。** Issue 是这次交接的讨论单；`run_id` 是一批实验的唯一编号；commit SHA 是 Git 提交的版本号；Actions 是 GitHub 自动运行检查的地方。

| 你的角色 | 从哪里开始 | 做完的标志 |
| --- | --- | --- |
| A 交付生成结果 | 下面的第 1 步 | 文件已推送，交接 Issue 写明版本、内容和验收方法 |
| B 收到生成结果 | 下面的第 2 步 | 回复验收报告与接收／退回结论；接收时关闭 Issue |
| B 交付数据或评测 | 本节最后的“B 向 A 交接” | A 按同样流程回传验收结论 |

先确保双方已加入这个**私有仓库**。B（Heyweol）的写入权限邀请已发送，接受邀请并登录 GitHub 后即可查看文件和 [实际交接 Issue #1](https://github.com/logan-suu/cs521-json-watermark/issues/1)；当前待 B 独立验收和确认接收。下文用首次无水印 pilot 演示操作，最新交付内容以该 Issue 为准。

## 第 1 步：A 发起交接，把这次交付说清楚

1. 把代码和本次结果推送到仓库。结果放在新的 `runs/<run_id>/`；修复后重新生成的结果使用新编号，保留旧记录。
2. 运行本节第 4 步的验收命令，再按第 3 步查看这次提交的 Actions。记下**完整提交 SHA、检查链接和结果**。点击仓库最新提交旁的版本号可以打开提交页并复制 SHA。
3. 打开 [新建交接 Issue](https://github.com/logan-suu/cs521-json-watermark/issues/new?template=handoff.yml)，选择“**双人项目交接**”，按表单填写。下面是当前 pilot 的填写示例；`<...>` 要换成实际内容：

   ```text
   标题：[交接] A → B：pilot-no-watermark-seed42
   交接方向：A → B：生成结果／方法
   运行编号、数据版本及提交 SHA：pilot-no-watermark-seed42；<完整提交 SHA>
   接收方 GitHub 用户名：Heyweol

   本次交付与范围：
   - runs/pilot-no-watermark-seed42/：20 条原始输出、配置、摘要及校验值。
   - data/pilot.jsonl 与 data/schemas/：对应输入、参考答案和两类 schema。
   - 无水印；seed=42；每类 10 条；用于接口联调。
   - 当前不包含 KGW、熵感知 KGW 或水印检测结果。
   - 文件链接：<粘贴对应文件／目录的 GitHub 链接>

   如何验收：
   - 按本指南第 4 步运行当前 pilot 的验收命令。
   - Actions：<本次提交的检查链接>
   - 报告：reports/pilot-no-watermark-seed42/REPORT.md
   - 预期：PASS；20 个唯一结果；JSON、schema、参考答案检查均为 20/20。
   ```

4. 提交 Issue 且 B 接受仓库邀请后，在右侧 **Assignees** 指定 B；双方都在这个 Issue 点 **Subscribe**。GitHub 通知中心可以看到更新，邮件是否发送取决于个人通知设置。把 Issue 链接作为这次交接的统一入口。

后续交付要写出“**相对上次增加或修改了什么**”。例如“新增普通 KGW 的 20 条输出，数据沿用 v1，偏置参数见 manifest”，不要只写“代码更新了”。

## 第 2 步：B 先确认收到，知道要看哪些文件

打开 A 发来的 Issue，核对运行编号、提交 SHA、交付内容和预期标准。先在该 Issue 回复：

```text
已收到 pilot-no-watermark-seed42，开始验收。
验收完成后我会在本 Issue 回传报告和接收／退回结论。
```

当前 pilot 需要看的文件如下；网页上点击即可阅读，无需下载模型：

| 文件 | 用来回答什么问题 |
| --- | --- |
| [当前交接单](handoffs/pilot-no-watermark-seed42.md) | 这次交了什么、已知限制和接收标准是什么？ |
| [data/pilot.jsonl](../data/pilot.jsonl)、[data/schemas/](../data/schemas/) | 输入是什么，正确答案和结构要求是什么？ |
| [results.jsonl](../runs/pilot-no-watermark-seed42/results.jsonl) | 模型实际生成了什么？按 `sample_id` 对应输入；一行是一条记录。 |
| [manifest.json](../runs/pilot-no-watermark-seed42/manifest.json) | 用的模型、方法、种子和生成参数是什么？ |
| [summary.json](../runs/pilot-no-watermark-seed42/summary.json)、[handoff.json](../runs/pilot-no-watermark-seed42/handoff.json) | A 报告的数量、运行编号及文件校验值是什么？ |

这些快捷链接指向 `main`。正式验收以 Issue 标明的提交为准：点击该提交页的 **Browse files** 查看当时的文件；分享文件链接时可按 `y` 切换为固定提交链接，避免后续更新改变所指内容。

## 第 3 步：B 在网页上查看自动测试和报告

1. 打开 [Actions → Handoff checks](https://github.com/logan-suu/cs521-json-watermark/actions/workflows/handoff-checks.yml)，选择 **Issue 中那个提交 SHA** 的运行。也可以直接打开 A 提供的 Actions 链接。不要只看列表中任意一个绿色勾。
2. 看 **Summary** 中的验收报告：应显示 `PASS`，且当前 pilot 的 `planned`、`recorded`、`json_valid_count`、`schema_valid_count`、`reference_exact_match_count` 都是 **20**。
3. 想看测试细节，点击 **Jobs → Offline handoff checks (no model)**。`Test data and receiver checks` 显示轻量单元测试，`Recompute pilot handoff checks` 显示对原始结果重新验收的日志；失败时展开红色步骤。
4. 在 **Artifacts** 下载 `handoff-report-<提交 SHA>`，解压后打开 `REPORT.md`；`report.json` 是供代码读取的同一份报告。附件保留 **14 天**，需要长期留存就及时下载。

可以先看[一次已通过的示例运行](https://github.com/logan-suu/cs521-json-watermark/actions/runs/40145753914)熟悉页面；它只证明对应历史提交的检查通过，不能替代新交付的检查。

**当前 CI 验收三批历史 pilot 及三批开发结果。** 新增运行目录后，A 必须提供该运行的本机验收报告，或在 workflow 中增加对应验收步骤；现有绿色勾不会自动覆盖新运行。CI 不下载模型、不重新生成文本，也不计算水印 TPR／FPR。最新三种方法的命令和观察结果见[开发交接单](handoffs/development-v1.md)。

## 第 4 步：B 在自己电脑独立验收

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

## 第 5 步：B 回传结论，完成或退回交接

**验收通过：** 在原交接 Issue 回复下面内容，替换尖括号部分，勾选表单中的接收方进度，再由 B 关闭 Issue：

```text
验收对象：pilot-no-watermark-seed42
实际验收提交：<git rev-parse HEAD 的完整输出>
验收方式：本机独立运行本指南中的 verify 命令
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

## B 向 A 交接：仍用同一套流程

新建交接 Issue，方向选择 **B → A**，把接收人换成 A（`logan-suu`），然后交换上述发起方／接收方角色：

| B 交付什么 | Issue 必须写什么 | A 如何验收 |
| --- | --- | --- |
| 数据和 schema | 数据版本、文件链接、样本数量、参考答案、划分、检查命令和接口变化 | 检查编号／字段是否兼容，先跑约定的小批次生成，回传结果 |
| 检测器或评测结果 | 输入 `run_id`、评分代码提交、依赖、完整复现命令、指标／图表位置、预期结果与已知限制 | 运行 B 提供的命令，核对指标或复现一张主图，回传报告 |

B 提供的命令要能从仓库根目录执行，并写明输出到哪里。**当前 `verify` 只验收已有生成记录；B 的正式数据集、检测器和图表需另附自己的检查或复现命令。**

## 卡住时先看这里

| 现象 | 处理方法 |
| --- | --- |
| 仓库链接是 404／无法克隆 | 确认登录的是受邀账号、已接受私有仓库邀请；克隆还需要配置 Git 的 GitHub 认证。 |
| `No module named json_watermark_pilot` | 回到仓库根目录，完整复制包含 `PYTHONPATH=src` 的命令；Windows 先设置上面的环境变量。 |
| 找不到 `.venv-review` 或 `jsonschema` | 先执行创建轻量环境和安装 `requirements-review.txt` 的命令。 |
| Actions 红色、验收 `FAIL` | 打开失败步骤和 `REPORT.md` 的“问题”，按退回模板在原 Issue 附日志。 |
| 本机报告说工作区有修改 | 检查 `git status`，记录修改内容；用已提交且双方约定的版本重新验收。 |
| 找不到报告或附件已过期 | 本机报告在 `reports/`，不会自动上传；Actions 附件过期后可本机重跑，或由有权限的成员重跑 workflow。 |

## 什么时候交接

| 节点 | A 交付 | B 的反馈与验收 |
| --- | --- | --- |
| 现在：无水印 pilot 跑通 | 当前 20 条原始输出、数据、schema、配置与日志 | 独立读取并关联样本，重新计算格式和字段正确性 |
| 每增加一种水印方法 | 同一批 pilot 的新输出、参数及共享算法逻辑 | 核对检测逻辑，确认能计算分数与追踪异常 |
| 正式实验之前 | 校准集输出、配置和计划运行清单 | 校准阈值；双方冻结数据、参数与评分规则 |
| 正式实验过程中 | 完成批次的结果、覆盖清单和失败记录 | 检查配对条件、漏跑／重复及异常 |
| 写报告之前 | 全部原始结果、代码版本、环境和复现说明 | B 复现评测，A 复现至少一张主图，共同审阅结论 |
