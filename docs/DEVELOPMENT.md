# 同义表达开发实验与熵感知门控

[返回 README](../README.md) · [开发数据说明](../data/development-v1/README.md) · [共享 KGW 规则](KGW.md)

## 范围和规则

本轮是 10 个独立输入、一个 schema 家族、三档候选数量的开发试验，数据和评分规则待 B 审核。先跑无水印／普通 KGW 共 60 次，再用相同配对跑熵感知 KGW 30 次；共 90 条生成。它不扩大既定正式实验规模，不计入正式校准／测试。

三种方法使用相同模型提交、prompt–schema 配对、种子 42、温度 0.8、最大长度 128；有水印方法共用 `gamma=0.25`、`delta=2.0` 及公开开发密钥。

熵感知方法仅增加门控：`H > tau` 时执行与普通 KGW 相同的偏置；`H <= tau` 时保留无水印分布。H 是 grammar mask 和温度后的分布熵，在水印偏置前测量，以 nats 记录。本轮显式固定 `tau=0.1` 做接口试验；这是开发设置，尚未经正式校准选择。

检测端仍复用同一 green-list 规则，不读取熵日志来修改绿色计数。分析最终文本时统一重新分词；生成 token 的诊断另列。

## 复现生成

在仓库根目录使用[生成环境](PILOT.md)，先执行 `python -m json_watermark_pilot prepare-development` 准备数据。然后依次运行：

```bash
.venv/bin/python -m json_watermark_pilot run --data-dir data/development-v1 --method no_watermark --limit 30 --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --device auto --seed 42 --output-dir outputs/development-no-watermark-v03-seed42
.venv/bin/python -m json_watermark_pilot run --data-dir data/development-v1 --method kgw --limit 30 --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --device auto --seed 42 --output-dir outputs/development-kgw-v03-seed42
.venv/bin/python -m json_watermark_pilot run --data-dir data/development-v1 --method entropy_kgw --entropy-threshold 0.1 --limit 30 --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --device auto --seed 42 --output-dir outputs/development-entropy-kgw-v03-tau010-seed42
```

已发布的本机运行显式使用 `--device mps`。复用已有目录续跑时，设备参数和其他参数须与原配置一致；不同配置、版本或源文件指纹使用新目录。生成时间排除加载和一次预热，仍可能有后续 schema／分区缓存开销。

## 发布与轻量验收

生成器会在本机输出目录保存真实环境快照。用不加载模型的发布脚本创建新运行记录，示例：

```bash
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py --source outputs/development-no-watermark-v03-seed42 --run-id development-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py --source outputs/development-kgw-v03-seed42 --run-id development-kgw-v03-seed42
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py --source outputs/development-entropy-kgw-v03-tau010-seed42 --run-id development-entropy-kgw-v03-tau010-seed42
```

已存在的发布目录拒绝覆盖。每个快照包含数据／schema／输出校验值与生成代码提交，自动核对原始输出和日志；`ready` 不代表 B 已接收。

接收方准备[轻量环境](HANDOFF_WORKFLOW.md)后，可对每批运行：

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-entropy-kgw-v03-tau010-seed42
```

此处 PASS 表示数据一致性检查通过；语义正确数、规范表达精确匹配数分别报告。追加 `--require-all-correct` 时，v0.3 要求全部语义正确且正常结束；旧 pilot 继续按参考答案精确匹配验收。模型答错的观测仍保留，不删除后再计正确率。

## 复现比较

使用生成环境的 tokenizer／LMFE 依赖，但不加载模型权重：

```bash
PYTHONPATH=src .venv/bin/python scripts/inspect_development.py
```

结果默认写到 `reports/development-v1-comparison.json`，包括各方法／约束的正确数、实测熵、输出长度、原始 token 与重新分词后的绿色比例、门控比例和配对文本变化。脚本同时重放 grammar、核对 token 解码及支持集。

绿色比例是未校准的诊断，不能直接解读为 TPR/FPR。每档只有 10 个独立输入，种子仅一个；同一输入的三档版本也不是三个独立任务。正式数据、划分、参数和检测阈值仍由 A／B 一起确认。
