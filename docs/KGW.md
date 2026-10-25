# 普通 KGW：实现与复现

[返回 README](../README.md) · [共享规则](../src/json_watermark_pilot/watermark.py) · [固定测试样例](../tests/test_handoff_watermark.py)

## 实现约定

采用 [KGW 论文](https://arxiv.org/abs/2301.10226)的随机 green list 加软偏置构造，并适配 JSON grammar mask。参考[作者实现](https://github.com/jwkirchenbauer/lm-watermarking/blob/main/watermark_processor.py)核对完整词表划分、logit 偏置及重复 bigram 处理。

- 上下文为前一个 token；在模型完整 logit 词表上抽取 `floor(gamma × vocab_size)` 个绿色 token，再与语法允许集合相交。不会按每一步合法候选重新划分 green list。
- 本项目分区版本为 `kgw-hmac-sha256-python-sample-v1`：对“版本号 + 前一个 token ID”计算 HMAC-SHA256，以结果初始化独立的 Python `Random`，用 `sample` 抽取固定大小的子集。它与作者 `torch.randperm/simple_1` 的逐 token 分区不同，属于本项目明确记录的 KGW 实例。
- 分区函数不消耗模型采样的随机数；无 GPU、PyTorch 或模型依赖。固定测试向量用于核对不同 Python 环境的一致性。
- 顺序：grammar mask → 给合法绿色 token 的原始 logits 加 `delta` → 温度 → 采样。非法 token 保持 `-inf`。当前温度 0.8，`delta=2` 对应温度缩放后的偏置 2.5。
- `entropy_nats` 始终是 `softmax(grammar-masked logits / temperature)` 的熵，在水印偏置前计算；汇总排除 EOS。
- 首个生成 token 用 prompt 的最后一个 token 作为上下文；日志记录该上下文。输出侧诊断只读 `token_ids`，跳过首 token，排除 EOS，同一 bigram 只计一次。正式检测规则仍待与 B 一起冻结。

开发试验固定 `gamma=0.25`、`delta=2.0`、采样种子 42；这些参数尚未经校准选择。公开试验密钥为 `cs521-public-pilot-key-v1`，供双方复现，**不作为私有部署密钥**。manifest 保存分区描述和密钥 SHA256 标识；自定义密钥通过 `--watermark-key` 提供，双方另行共享实际值。

## A 运行小批对照

按 [Pilot 环境说明](PILOT.md)安装生成依赖。在仓库根目录依次执行；两批使用同一固定模型版本、输入、种子和基础采样设置：

```bash
.venv/bin/python -m json_watermark_pilot run --method no_watermark --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --seed 42 --output-dir outputs/pilot-no-watermark-v02-seed42
.venv/bin/python -m json_watermark_pilot run --method kgw --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --seed 42 --gamma 0.25 --delta 2.0 --output-dir outputs/pilot-kgw-v02-seed42
```

流水线版本为 0.2.0，配置含源文件指纹。旧版本目录保留；配置或代码变化时使用新目录。同配置再次执行会跳过已有样本，完整批次不会重新加载模型。

## B 离线读取与验收

按[交接指南](HANDOFF_WORKFLOW.md)准备 `.venv-review` 后：

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-v02-seed42 --require-all-correct
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-kgw-v02-seed42 --require-all-correct
```

除原有文件校验、JSON 和正确性重算外，KGW 验收还从 token ID 和实际密钥重算绿色标记、上下文衔接及去重 bigram 计数。它核对日志的结构与一致性，不重新运行模型或独立证明记录的 logits／概率。

B 的检测器可复用以下接口，无需拷贝生成端内部逻辑：

```python
import json
from pathlib import Path
from json_watermark_pilot.watermark import KGW, PILOT_KEY

run = Path("runs/pilot-kgw-v02-seed42")
manifest = json.loads((run / "manifest.json").read_text())
watermark = KGW.from_descriptor(manifest["watermark"], key=PILOT_KEY)
for line in (run / "results.jsonl").read_text().splitlines():
    row = json.loads(line)
    print(row["sample_id"], watermark.token_diagnostic(row["token_ids"]))
```

`watermark_diagnostic` 只有去重 bigram 总数、绿色数量和比例，不提供已校准的检测结论。文本检测或重新序列化测试还需用同一 tokenizer 对完整输出重新分词，核对 token 边界；不能用现成 token 日志替代转换后的检测。

## 新增日志字段

| 字段 | 含义 |
| --- | --- |
| `manifest.watermark` | 完整词表大小、分区版本、gamma、delta、key_id 和处理顺序 |
| `token_trace[].previous_token_id`／`is_green` | 当前采样的上下文及选中 token 的颜色；包含停止 EOS |
| `allowed_green_count`／`green_probability_before_bias` | 语法约束后的绿色候选数及其偏置前概率质量 |
| `watermark_bias_applied` | 本步至少一个有限绿色 logit 加了正偏置 |
| `watermark_effective` | 绿色、红色有限候选同时存在，且偏置为正；这是可改变分布的位置 |
| `watermark_summary` | 排除 EOS 后，以上两种位置的比例 |
| `watermark_diagnostic` | 输出 token 的去重 bigram 绿色计数；不依赖熵日志 |

本轮仅验证实现和对接接口。20 条受控短输出不足以确定检测阈值或估计正式 TPR/FPR；延迟只记录本机顺序试跑结果，未经重复和运行顺序控制。

本轮数值和重新分词发现见[配对交接单](handoffs/pilot-kgw-v02-seed42.md)。可运行 `PYTHONPATH=src .venv/bin/python scripts/inspect_kgw_pilot.py` 重做对照检查；该脚本只加载 tokenizer，不加载模型权重。
