# CS521：JSON 约束生成与统计水印

研究语法约束如何影响统计水印的可检测性，以及熵感知 KGW 能否改善检测能力与任务正确性之间的折中。

**当前进度：三种生成方法已跑通，待 B 审核开发数据与独立验收。** 10 个开发输入 × 三档约束 × 三种方法，共 90 条，语义正确性均通过；配对文本仍相同，尚未展示检测优势。正式数据、检测器和阈值校准待完成。

## 项目范围与分工

核心计划：1 个小模型、5 类 schema、约 200 个输入（50 校准／150 测试），比较三档约束与三种方法，使用 3 个种子，约 5,400 次生成。报告目标 FPR 5% 下的 TPR、正确率、熵和延迟，并测试 JSON 重新序列化。不训练模型；第二个模型作为扩展。

| 负责人 | 主要交付 |
| --- | --- |
| A（`logan-suu`） | 生成流水线、约束解码、两种水印、运行配置及原始日志；方法与实现部分写作 |
| B（[Heyweol](https://github.com/Heyweol)） | 数据／schema／参考答案、检测器、阈值校准、统计／鲁棒性／图表；实验与分析部分写作 |
| 共同 | 确定接口与实验规则，交叉复现，解释结果并完成报告和展示 |

## 分支与合并速查

**每个任务一条分支，完成后删除。** 两人在同一仓库协作，分支名使用各自的前缀：

| 分支 | 谁使用、做什么 |
| --- | --- |
| `main` | 双方共享版本；开发改动通过 PR 合并 |
| `a/<任务名>` | A（`logan-suu`），例如 `a/generation-queue` |
| `b/<任务名>` | B（`Heyweol`），例如 `b/text-detector`、`b/formal-data-v1` |

**流程：** 更新本地 `main` → 新建任务分支 → 提交并推送 → 开 PR 到 `main` → 检查与审阅通过 → **Create a merge commit** → 删除任务分支。

所有 PR 等待 **Handoff checks** 通过；代码、数据、评分、水印协议与正式参数需另一人 Approve，共同规则需双方确认，纯文档小改可自行合并。任务分支由负责人维护，改动对方分支前先沟通。

B 开始任务可用 `git switch main` → `git pull --ff-only` → `git switch -c b/text-detector`（先提交或保存当前工作，分支名按任务调整）。详细提交、同步与冲突处理见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 如何交接

**B 提交数据 → A 生成并发布结果 → B 验收与评测。** 一次完整交付对应一个 Issue，所有反馈留在同一处。

1. **发起方交付：** 提交文件，生成结果放在新的 `runs/<run_id>/`，保留已发布记录。
2. **发起方通知：** 使用[交接 Issue 表单](https://github.com/logan-suu/cs521-json-watermark/issues/new?template=handoff.yml)，填写版本、改动、文件链接、验收命令与预期结果；指定接收人，双方订阅。
3. **接收方验收：** 回复“已收到”，核对提交 SHA；在 [Actions](https://github.com/logan-suu/cs521-json-watermark/actions/workflows/handoff-checks.yml) 查看对应提交的 Summary／日志，并在本机复核。
4. **接收方回传：** 在原 Issue 附实际提交、报告和“接收／需要修改”结论。接收后关闭 Issue；有问题则附样本编号和日志，保持打开。

B 向 A 交付数据或评测时交换角色，附数据版本或输入 `run_id` 及复现命令。**自动检查 PASS 后，仍需接收方确认接收。**

第一次操作按[完整交接指南](docs/HANDOFF_WORKFLOW.md)逐步完成，里面有克隆、固定版本、网页查看路径、回复模板和排错说明。

## B 快速验收首次 pilot

在仓库根目录执行，需要 Python 3.10 或以上；无需 GPU 或模型权重。首次执行前按交接 Issue 对齐代码版本。

```bash
python3 -m venv .venv-review
.venv-review/bin/python -m pip install -r requirements-review.txt
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-seed42 --require-all-correct
```

预期 **PASS**，20 条结果的 JSON／schema／参考答案检查均通过。报告位于 `reports/pilot-no-watermark-seed42/REPORT.md`；该目录不会自动上传，请把报告作为 ZIP 附件或文字回复到 Issue。

当前 CI 检查三批历史 pilot 及三批开发结果；新增运行需另附验收报告或增加对应 CI 步骤。正式实验的正确率单独报告，是否使用 `--require-all-correct` 按该批次标准约定。

## 文档与结果

| 想了解什么 | 入口 |
| --- | --- |
| 完整 Scope、规模与里程碑 | [Google Docs](https://docs.google.com/document/d/1e4QaFRrZUhxy1eXmLjob3UcY-0oss8w9QlDTrXnkP30) · [仓库快照](docs/PROJECT_SCOPE.md)（手动同步） |
| 当前交接与验收 | [交接 Issue #1](https://github.com/logan-suu/cs521-json-watermark/issues/1) · [开发实验交接单](docs/handoffs/development-v1.md) |
| 从头学习交接、通知和验收 | [交接操作指南](docs/HANDOFF_WORKFLOW.md) |
| A 如何生成、日志字段与技术限制 | [Pilot 实现与运行说明](docs/PILOT.md) |
| 普通 KGW 规则、配对结果与复现 | [KGW 实现](docs/KGW.md) · [配对交接单](docs/handoffs/pilot-kgw-v02-seed42.md) |
| 同义表达数据、语义评分与熵感知门控 | [开发实验说明](docs/DEVELOPMENT.md) · [开发集](data/development-v1/README.md) |
| 分支、共享接口与结果发布约定 | [CONTRIBUTING.md](CONTRIBUTING.md) |
| 原始输入与生成结果 | [数据](data/pilot.jsonl) · [schema](data/schemas/) · [运行记录](runs/README.md) |
