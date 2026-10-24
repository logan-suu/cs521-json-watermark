# CS521：JSON 约束生成与统计水印

本目录只实现**无水印、受 schema 约束的真实模型生成**。默认模型为 Qwen2.5-1.5B-Instruct。先验证输入→生成→保存→成员 B 读取的完整流程，再加入 KGW；不是正式实验结果。

## 双人协作入口

- 已验收的运行记录：[pilot-no-watermark-seed42](runs/pilot-no-watermark-seed42/)。克隆仓库后即可读取，无需下载模型权重。
- 输入与参考答案：[data/pilot.jsonl](data/pilot.jsonl)；schema：[data/schemas/](data/schemas/)。
- A 主责生成与水印，B 主责数据、检测与评测；协作流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。
- `outputs/` 用于本机运行；确认可以交接后，将完整记录发布到新的 `runs/<run_id>/`。已发布的记录保留原样，新的配置使用新的运行编号。

## 已包含的内容

- 两类固定 schema：订单平面对象、工单嵌套对象，各 10 个带参考答案的输入。
- Schema 通过 LM Format Enforcer 在逐 token 解码时执行，不靠事后修复 JSON。
- 固定字段顺序、不允许结构空白；所有样本共享各自家族的 schema，合法类别和 ID 不按答案收窄。
- 单模型、单采样种子；温度 0.8，关闭 top-k/top-p 截断，输出上限 128 token。
- 逐条保存原始输出、token、受约束分布的熵、耗时、停止原因及基本合法性检查。
- 保存模型实际提交版本、依赖版本和数据指纹；同目录可续跑，配置不一致时拒绝混写。

这 20 条记录均为 `split=pilot`、`constraint_level=pilot`，**不要并入最终测试集**。本次没有弱／中／强三档，也没有水印或检测率评估。参考答案用于校验，不发送给模型。

## 本次验收结果（2026-10-24）

已用真实模型完成 `outputs/pilot-seed42/` 的 20 条记录：两类各 10 条，JSON 可解析、符合 schema、参考字段精确匹配均为 20/20。另已核对紧凑格式、字段顺序、token 与文本及 EOS 的一致性、熵日志有限性，并验证再次执行不重复写入。6 项自动检查通过。这是简单受控输入上的流程验收，不是模型泛化能力或水印效果结论。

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
