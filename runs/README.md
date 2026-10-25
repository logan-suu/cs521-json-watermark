# 已发布的运行记录

| 运行编号 | 方法 | 数据 | 种子 | 状态 |
| --- | --- | --- | --- | --- |
| [pilot-no-watermark-seed42](pilot-no-watermark-seed42/) | 原始无水印 pilot | 20 个 pilot 输入，两类 schema | 42 | A 侧检查通过，待 B 接收 |
| [pilot-no-watermark-v02-seed42](pilot-no-watermark-v02-seed42/) | v0.2 配对无水印对照 | 同一批 20 个 pilot 输入 | 42 | 自动验收通过，待 B 接收 |
| [pilot-kgw-v02-seed42](pilot-kgw-v02-seed42/) | v0.2 普通 KGW，gamma=0.25、delta=2 | 同一批 20 个 pilot 输入 | 42 | 自动验收通过，待 B 接收 |
| [development-no-watermark-v03-seed42](development-no-watermark-v03-seed42/) | v0.3 无水印 | 10 个开发输入 × 三档约束 | 42 | 自动验收通过，待 B 审核／接收 |
| [development-kgw-v03-seed42](development-kgw-v03-seed42/) | v0.3 普通 KGW | 同一批 30 个配对 | 42 | 自动验收通过，待 B 审核／接收 |
| [development-entropy-kgw-v03-tau010-seed42](development-entropy-kgw-v03-tau010-seed42/) | v0.3 熵感知 KGW，tau=0.1 | 同一批 30 个配对 | 42 | 自动验收通过，待 B 审核／接收 |

每个运行目录保存原始结果、配置、摘要和交接校验值。保持已发布目录不变；参数或数据变更时新增目录。
