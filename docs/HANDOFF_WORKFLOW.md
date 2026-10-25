# 如何通知交接、查看测试和确认接收

本页对应当前仓库已经实现的工具。成员 B 加入私有仓库后即可使用；本次只添加模板和自动检查，没有代任何成员发送交接通知或确认接收。

## 先区分三个状态

| 状态 | 谁负责 | 证据在哪里 |
| --- | --- | --- |
| 已交付／ready | 发起方 | 交接 Issue 中的版本、文件链接和运行编号；运行目录的 handoff.json |
| 自动检查通过／失败 | 验收程序或 GitHub Actions | REPORT.md、report.json、Actions Summary 和步骤日志 |
| 已人工接收／退回 | 接收方本人 | 接收方在同一个交接 Issue 中回复结论；接收后关闭 Issue |

自动检查通过不改变原始运行目录，也不会代替接收方勾选“已接收”。

## A 交付生成结果给 B

1. A 提交生成代码及新的 `runs/<run_id>/`，保留已有运行目录。
2. 等本次提交的 **Handoff checks** 完成。记录本次提交 SHA、Actions 运行链接与报告位置。
3. 在仓库 **Issues → New issue → 双人项目交接** 填写表单，写清：交付了什么、运行编号、提交 SHA、原始结果链接、验收命令、预期标准及已知限制。
4. 把接收方设为 assignee；双方在该 Issue 点 **Subscribe**。通知按各自 GitHub 设置发送，可在 GitHub 通知中心查看，不保证每次都发邮件。
5. B 在 Issue 回复“已收到，开始验收”，再按下面方式查看或重跑检查。
6. B 回复报告链接／附件、所用提交、发现的问题和接收／退回结论。接收通过后由 B 关闭 Issue；需要修复时保持打开，A 提交新的版本并继续在同一条 Issue 追踪。

不必为每个小提交新建交接 Issue；按一次完整交付或一个里程碑建立。代码审阅使用 pull request，PR 模板中关联交接 Issue。

## B 交付数据或评测结果给 A

使用同一个交接表单，选择 B → A。

- 数据交接：给出数据／schema／参考答案／划分的版本、样本数量、检查方法和需要 A 支持的输入接口。
- 评测交接：给出输入的原始 run_id、评分代码提交、评测命令、结果／图表位置、失败案例和解释限制。
- A 回复收到，验证接口可执行或复现一张主图，随后回复接收结论。

当前自动验收命令针对本项目的生成结果与 pilot 数据结构；B 后续开发的检测器和正式数据集需要增加相应检查，不会自动获得水印检测评测能力。

## 在网页上查看测试

1. 进入仓库 **Actions → Handoff checks → 对应提交的那次运行**。不要只看任意一次绿色结果，要核对提交 SHA。
2. **Summary**：直接看交接报告中的重新计算数量、正确性结果和问题。
3. **Jobs → Offline handoff checks (no model)**：展开具体步骤，查看单元测试及失败日志。
4. **Artifacts**：下载 `handoff-report-<提交 SHA>`，里面有 `REPORT.md` 和 `report.json`；当前保留 14 天，需要长期引用时由接收方保存到自己的评测目录并在 Issue 中链接。
5. 如果使用 pull request，也可以从 PR 的 **Checks** 进入相同测试结果。

当前 CI 只安装 jsonschema，运行数据／接收端测试及已发布 pilot 的自动验收，不下载模型，也不在云端重新生成文本。完整环境中的语法 token 回归检查可在本机运行 `python -m unittest discover -s tests -v`。测试结果不等于水印 TPR／FPR，后者仍由 B 的正式评测实现。

## B 在自己电脑上验收

首次在仓库根目录准备轻量环境（Python 3.10 或以上）：

```bash
uv --cache-dir .cache/uv venv --python 3.11 .venv-review
uv --cache-dir .cache/uv pip install --python .venv-review/bin/python -r requirements-review.txt
```

对当前 pilot，运行一个验收命令：

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-seed42 --require-all-correct
```

打开 `reports/pilot-no-watermark-seed42/REPORT.md` 查看文字报告，或读取同目录 `report.json`。退出码 0 表示检查通过，1 表示失败。原始 `runs/` 文件不变。

`--require-all-correct` 是当前简单 pilot 的接收标准：要求全部答对且正常结束。正式水印实验允许出现任务错误，需要如实报告正确率；届时不要把“必须全部答对”当成通用接收标准。省略此选项时，程序检查交接数据的一致性，并单独报告正确性表现。

自动验收从原始文本重新检查 JSON、schema 和参考答案，核对文件指纹、样本覆盖、配置及 token 日志结构。它不加载 tokenizer，不重新验证 token 到文本的解码或模型概率；这些限制也写在报告中。

## 接收方回复格式

在同一个交接 Issue 回复以下信息即可：

```text
已收到：<run_id／数据版本>
验收代码提交：<commit SHA>
测试／报告：<Actions 链接或报告附件>
重新计算结果：<数量、正确率或其他相关指标>
结论：接收／需要修改
问题：<sample_id、方法、seed、实际情况与预期；无问题写“无”>
```

GitHub 说明：[通知与订阅](https://docs.github.com/en/subscriptions-and-notifications/concepts/about-notifications)、[查看运行日志](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs)、[下载测试附件](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)。
