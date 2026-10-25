# 双人 Git 协作与运行记录交接

操作入口见 [交接通知与测试指南](docs/HANDOFF_WORKFLOW.md)。每次交付建立一条交接 Issue，接收方回复收到与验收结论；自动报告不替代人工接收。

## 责任划分

- 成员 A（`logan-suu`）：模型接入、约束解码、KGW／熵感知生成、运行日志及实验队列。
- 成员 B（[Heyweol](https://github.com/Heyweol)）：任务与 schema、参考答案、检测器、阈值校准、统计分析及图表。
- 两人共同确认：数据划分、结果格式、密钥派生与 green-list 逻辑、正式实验参数、报告结论。

## Git 协作约定（草案，合并后采用）

使用 **一个共同的 main + 每个任务一条短分支**，以负责人前缀区分。两人在同一仓库中协作，每个实际任务开始时从最新 main 创建分支；可以同时有多个独立任务分支。

| 分支示例 | 用途 |
| --- | --- |
| `main` | 双方共享的可复现版本，通过现有自动检查；开发改动通过 PR 合并 |
| `a/generation-queue` | A 开发一个生成端任务 |
| `a/results-development-v2` | A 发布一批新实验结果 |
| `b/text-detector` | B 开发文本侧检测器 |
| `b/formal-data-v1` | B 提交一个正式数据版本 |

分支按任务命名，完成并合并后删除；负责人前缀用于识别作者。每条任务分支由负责人维护，改动其他人的分支前先沟通。共享接口、数据与参数的修改在 PR 中明确指出。

### 每次开发的最短流程

下面以 B 开发检测器为例，命令在仓库根目录执行，先提交或保存当前工作：

```bash
git switch main
git pull --ff-only
git switch -c b/text-detector
```

完成一小段可检查的改动，运行相关测试后提交并推送：

```bash
git status --short
git add src/json_watermark_pilot tests
git diff --cached
git commit -m "feat: add text watermark detector"
git push -u origin b/text-detector
```

`git add` 的路径按本次实际改动调整；例如数据任务只暂存对应的数据与检查代码。提交说明写清改动内容，一次提交处理一个相关改动。

随后在 GitHub 打开 **Pull requests → New pull request**，base 选 `main`，compare 选自己的任务分支。填写 PR 模板，检查 diff 和 Checks；需要提前反馈时使用 Draft PR。A 的流程相同，只将分支名换成 `a/<任务名>`。

### 审阅和合并

| 改动 | 合并条件 |
| --- | --- |
| 生成／检测代码、数据、评分、水印协议、正式参数 | CI 通过；另一位成员审阅并 Approve 后，由作者合并 |
| Scope、协作规则或共享接口约定 | 双方确认后合并；这是共同规则的变更 |
| 纯文档排版、错别字、补充已有说明的链接 | 检查内容与链接，CI 通过后可由作者合并 |

所有 PR 等待现有 **Handoff checks** 通过。修改生成、grammar 或水印逻辑时，还需在生成环境运行完整测试：

```bash
.venv/bin/python -m unittest discover -s tests -v
```

数据／接收端可在轻量环境运行下列检查；新增检测器也应补充其自身的相关测试：

```bash
PYTHONPATH=src .venv-review/bin/python -m unittest discover -s tests -p 'test_handoff*.py' -v
```

合并统一选择 **Create a merge commit**，让实验记录引用的原始代码提交继续保留在 main 历史中。合并后删除任务分支，下个任务重新从最新 main 开始。

对方暂时没空时，可以继续在任务分支开发并提交 Draft PR；正式数据、接口和参数在双方确认后再用于正式实验。这份文档是团队约定；是否通过 GitHub 分支保护强制执行，另行决定。

### 同步 main 与处理冲突

开发过程中需要同步队友已经合并的工作时，先提交或保存本机修改，再在自己的任务分支执行：

```bash
git fetch origin
git merge origin/main
```

有冲突时，由该任务分支负责人处理；共享字段、评分或水印规则先与另一人确认。解决后暂存文件、完成 merge commit、运行相关检查，再推送更新 PR。已经共享的提交保留原历史，便于定位实验版本。

## PR 和交接 Issue 各负责什么

- **PR：** 审查并合并一项代码、数据、文档或结果发布改动。
- **交接 Issue：** 记录一次完整交付、通知接收方、收集独立验收报告和人工接收结论。
- 相关 PR 写 `Related to #1` 或对应交接 Issue 链接。交接 Issue 由接收方确认后关闭，避免用 `Closes #1` 等自动关闭关键词关联它。

一个交接 Issue 可以关联多个 PR；一般小改动不必各开一张交接单。**PR 合并后，交接仍需接收方验收。**

## 日常流程

1. B 提交数据、schema 和划分版本；双方确认可执行性和语义正确性规则。
2. A 以该版本生成结果，先用小批 pilot 与 B 联调，再扩大规模。
3. A 将完整运行记录发布到 `runs/<run_id>/`，提交代码并告知 B 运行编号。
4. B 读取记录，检查样本覆盖、失败状态及配置，再提交关联该运行编号的评测结果。
5. 问题反馈包括运行编号、样本编号、方法、种子和具体现象；修复后的新结果使用新运行编号。

正式生成从双方确认并已合并的代码提交启动，固定代码 SHA、数据版本和配置。结果发布另开任务分支与 PR，写明生成时的代码提交及运行编号。开发试跑单独标记，不并入正式测试。

## 一个运行记录应包含什么

- `manifest.json`：模型提交版本、tokenizer、生成参数、种子、方法、密钥标识、数据和 schema 指纹。
- `results.jsonl`：原始逐条输出、唯一编号、token、熵、耗时、停止原因和失败状态。
- `summary.json`：计划数、实际记录数、成功／失败数和基础检查。
- `environment-freeze.txt`：实际运行环境快照。
- `handoff.json`：运行编号、数据与结果文件校验值及交接状态。

数据、参考答案和 schema 保留在仓库的 `data/`；运行记录通过配置中的指纹与相应版本关联。后续数据变化时，要保留或明确指出旧版本，不能让旧运行记录默默指向新数据。

已被发布运行引用的数据和 schema 保留原路径与内容；新版本使用新的目录，例如 `data/formal-v1/`。运行结果写入新的 `runs/<run_id>/`，数据、方法或参数变化时使用新编号。`outputs/`、模型缓存和虚拟环境保留在本机，继续按 `.gitignore` 排除。

当前 `pilot-no-watermark-seed42` 为 20 个输入、两类 schema、无水印、种子 42；三项基础核验均为 20/20。这些输入的 `split=pilot`，用于联调，不进入正式测试集。

## 发布前检查

- 计划样本均有记录，没有重复编号；失败和截断显式保留。
- 原始文本与 token 日志对应，结果未被事后格式化或修复。
- manifest 与实际参数一致；JSON／schema 检查和正确性检查分别报告。
- 校准集和测试集按预先划分使用；阈值在正式测试前冻结。
- 已验收记录设为 `ready` 后再交接；正式评测保持引用同一份原始记录。

模型缓存、虚拟环境、临时输出和诊断运行保留在本机。当前小型运行记录可随 Git 共享；较大的正式结果以后可转移到共享存储，仓库保留运行编号、位置、配置与文件校验值。

## 加入水印时的接口

生成和检测复用同一份密钥派生、green-list、上下文长度及 tokenizer 配置。B 需要获得实际实验密钥及规则，仅有 `key_id` 不足以检测。两人先用固定 token 序列核对 green list，再校准检测阈值。

三种生成方法已跑通，并完成[同义表达开发实验](docs/DEVELOPMENT.md)。[KGW 共享接口](docs/KGW.md)可供 B 接入检测器；开发数据与评分规则待 B 审核，正式检测、校准和统计评测继续按各自主责推进。

流程参考：[GitHub flow 官方说明](https://docs.github.com/en/get-started/using-github/github-flow)。
