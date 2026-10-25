# 配对交接：普通 KGW pilot

方向：A（`logan-suu`）→ B（[Heyweol](https://github.com/Heyweol)）。状态：生成与自动验收完成，待 B 人工接收；本页尚未作为通知发送。

## 交付内容

- [v0.2 无水印对照](../../runs/pilot-no-watermark-v02-seed42/)与 [v0.2 普通 KGW](../../runs/pilot-kgw-v02-seed42/)，各 20 条，同一批输入和参考答案。
- 固定 Qwen2.5-1.5B-Instruct 模型提交 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`、种子 42、温度 0.8、同一 grammar 策略。KGW 使用 `gamma=0.25`、`delta=2.0`。
- [实现与共享接口](../KGW.md)、[固定协议测试](../../tests/test_handoff_watermark.py)、[可复现对照检查脚本](../../scripts/inspect_kgw_pilot.py)。生成源代码提交记录在两批的 `handoff.json` 中。

## 实测结果

| 检查／指标 | 无水印 | 普通 KGW |
| --- | --- | --- |
| 记录数／正常结束 | 20/20 | 20/20 |
| JSON／schema／参考答案通过数 | 均为 20/20 | 均为 20/20 |
| 原始 token 解码与保存文本一致 | 20/20 | 20/20 |
| 逐步 grammar 合法性／支持集核对 | 435 步通过 | 436 步通过 |
| 生成 token 的平均绿色 bigram 比例 | 0.2357 | 0.2391 |
| 文本重新分词后的平均绿色 bigram 比例 | 0.1920 | 0.1920 |
| 本机累计生成秒数，排除加载／预热 | 38.701 | 40.101 |

**两种方法的 20 条最终文本完全相同；生成 token 序列有 19 条相同。** 唯一差异是 `pilot-ticket-01` 的 token 切分，不是输出文本发生变化。两批各 20 条输出重新分词后，都与各自生成时的 token 切分不同。

因此，本轮完成了 KGW 注入、记录和离线核对，**未展示文本上的检测优势**。原始 token 日志里的绿色比例变化不能当成接收文本后的水印证据。正式评测应统一对输出文本重新分词；序列化变换后也需重新分词，记录与生成 token 的差异。

绿色比例是逐输出去重 bigram 比例的简单平均，未校准检测阈值；本轮不提供 TPR/FPR。计时来自两个顺序单次批次，没有重复与运行顺序控制，不据此报告严格开销结论。完整数值见[检查结果 JSON](pilot-kgw-v02-seed42.comparison.json)。

## B 如何接收

按[轻量环境说明](../HANDOFF_WORKFLOW.md)准备后，在仓库根目录执行：

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-v02-seed42 --require-all-correct
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-kgw-v02-seed42 --require-all-correct
```

预期两批均 PASS。报告在各自 `reports/<run_id>/`；KGW 绿色标记和输出侧诊断会独立重算，无需模型或 PyTorch。

重新分词与 grammar 重放需要生成环境中的 tokenizer／LMFE 依赖，但不加载模型权重：

```bash
PYTHONPATH=src .venv/bin/python scripts/inspect_kgw_pilot.py
```

输出到 `reports/kgw-pilot-comparison.json`。从同一批文件重跑时，结构、计数和绿色比例应与随附 JSON 一致。

请在实际交接 Issue 回复：使用的提交、两份报告、接收／需要修改，以及正式检测接口建议。待双方一起冻结分区版本、token 处理和重复 bigram 规则；开发用公开密钥见 [KGW 说明](../KGW.md)。

## 后续衔接

A 可继续实现熵感知门控；B 接入文本侧检测并完善有不同表达选择的约束数据。正式参数、划分与检测阈值仍待双方确认；本轮输入继续标记为 pilot。
