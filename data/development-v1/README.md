# 同义表达开发集 v1（待 B 审核）

10 个独立订单输入，每个输入对应 strong／medium／weak 三个版本，共 30 个 prompt–schema 配对。一个 schema 家族，`split=development`；不属于正式校准集或测试集。

| 版本 | 每种状态允许的表达数 | schema 中总表达数 |
| --- | --- | --- |
| strong | 1 | 4 |
| medium | 4 | 16 |
| weak | 8 | 32 |

三个版本保持相同输入、业务参考答案、字段、顺序及任务指令，只改变 `status_text` 的候选集合。不同样本复用相同的三份 schema；每份都包含全部订单 ID、全部状态类别和每类的候选，不按单个样本的正确答案收窄。

- `samples.jsonl`：`input_id` 连接同一个输入的三个版本；`sample_id` 唯一标识一个配对；`schema_id` 指向对应 schema 文件。
- `reference`：业务字段和一个规范表达，用于精确匹配计数。
- `scoring`：受控任务认可的同义表，待 B 审核。生成 prompt 不包含这段评分元数据或参考答案；模型看到输入、共用任务指令及对应 schema。
- `semantic_correct`：通过 schema，业务字段完全正确，且表达属于正确状态的认可组。不同于规范表达仍可正确；写了其他状态的合法表达则失败。
- `reference_exact_match`：与规范参考对象完全一致；单独保留，不能当作所有同义答案的正确率。

这版使用 `payment_received` 等无空格标签，沿用现有零空白 grammar 策略；没有把空白或键顺序当水印载体。候选数量仅为设计标签，实际熵需要从生成分布测量。

数据由 `PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot prepare-development` 确定性生成；已有内容不一致时拒绝覆盖，应使用新数据版本。
