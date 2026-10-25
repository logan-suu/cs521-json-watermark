# 开发交接：三档同义表达与三种生成方法

方向：A（`logan-suu`）→ B（[Heyweol](https://github.com/Heyweol)）。状态：90 次生成和自动验收已完成，[交接 Issue #1](https://github.com/logan-suu/cs521-json-watermark/issues/1) 已发布，仓库写入权限邀请已发送；待 B 接受邀请、审核数据／评分规则并回传接收结论。

## 交了什么

- [开发数据](../../data/development-v1/README.md)：10 个独立输入、一个 schema 家族，按每种含义 1／4／8 个认可表达构造三档约束，共 30 个配对。`input_id` 关联同一任务的三档版本，全部标记为 development。
- 三批各 30 条的原始运行记录：[无水印](../../runs/development-no-watermark-v03-seed42/)、[普通 KGW](../../runs/development-kgw-v03-seed42/)、[熵感知 KGW](../../runs/development-entropy-kgw-v03-tau010-seed42/)。旧 pilot 保持不变。
- [实现和完整运行方法](../DEVELOPMENT.md)、[语义评分测试](../../tests/test_handoff_development.py)、[比较脚本](../../scripts/inspect_development.py)及[机器可读比较结果](development-v1.comparison.json)。

共同设置：固定 Qwen2.5-1.5B-Instruct 提交 `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`，种子 42，温度 0.8；有水印方法共用 gamma=0.25、delta=2.0 及同一公开试验密钥。熵感知门控固定 tau=0.1 nats，只做开发试验，尚未校准。

## 结果与解释

各方法每档均为 10 条：JSON、schema、语义正确性、规范表达精确匹配均为 10/10；三批合计 90/90。已重放 2,106 个生成步骤的 grammar／支持集，并核对全部输出 token 解码与保存文本一致。

| 约束 | 每种含义的候选数 | 偏置前平均熵，nats/token | 熵感知门控开启比例 |
| --- | --- | --- | --- |
| strong | 1 | 0.01152 | 0.45% |
| medium | 4 | 0.01493 | 3.18% |
| weak | 8 | 0.01797 | 7.69% |

熵和门控比例均先对每条输出计算，再在同档 10 条上取平均，排除 EOS。门控条件为 H > tau；门控开启不保证一定有绿色候选，也不等于水印容量。原始分布与生成路径相同，因此本轮三种方法的偏置前熵也相同。

**对于同一个输入和约束，三种方法的最终文本都相同。** 模型始终选择规范标签，没有选出其他合法同义表达。重新分词后的平均绿色 bigram 比例各方法／档均为 0.17405，没有观察到检测分数的差异。

这说明候选数增加确实提高了本轮实测熵，但绝对值仍低；当前开发数据和固定参数尚未形成可见的文本水印差异。该结果不证明其他任务／参数无效，也不证明熵感知方法优于普通 KGW；不提供 TPR/FPR。增加候选数不能直接当作增加了可嵌入容量。

所有输出重新分词后都与生成时的 token 切分不同。B 的文本侧评测应使用统一的重新分词结果，不能将生成 token 日志直接视作接收文本的 token 序列。

## B 如何验收

准备[轻量环境](../HANDOFF_WORKFLOW.md)，在仓库根目录执行以下三条，不需要模型或 GPU：

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-kgw-v03-seed42
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-entropy-kgw-v03-tau010-seed42
```

预期三批均为 PASS；各自的 `reports/<run_id>/REPORT.md` 中，语义正确数均为 30。验收会从原始 JSON 和同义表重算语义结果，并核对水印颜色、门控和汇总。

使用生成环境的 tokenizer／LMFE 依赖复现比较，不加载模型权重：

```bash
PYTHONPATH=src .venv/bin/python scripts/inspect_development.py
```

输出 `reports/development-v1-comparison.json` 应与随附 JSON 一致。实际生成使用 MPS BF16；计时不用于方法开销结论。

## 希望 B 回传什么

1. 实际代码提交、三份验收报告，以及接收／需要修改的结论。
2. 审核同义表与语义评分：认可表达是否等价，字段错误和表达类别不符是否按约定计错。
3. 审核正式数据设计：当前模型偏向复制规范状态标签；候选措辞、顺序和任务指令是否需要在开发阶段调整，以获得更充分的表达选择。
4. 接入文本侧检测；共同确定正式数据、划分、统计规则与参数校准方式，然后再扩大生成规模。

这 10 个输入只用于开发。正式阈值、数据划分和结论尚未冻结；当前结果不构成成员 B 已完成数据或评测模块的证明。
