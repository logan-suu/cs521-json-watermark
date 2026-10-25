# 当前交接单：pilot-no-watermark-seed42

方向：成员 A（`logan-suu`）→ 成员 B（[Heyweol](https://github.com/Heyweol)）。

状态：A 侧已准备好交付，自动验收通过；B 的人工接收待确认。此页不是已发送的通知，也不代表 B 已开始或完成验收。

## 交付了什么

| 内容 | 位置 |
| --- | --- |
| 当前生成实现及基础检查 | [src/json_watermark_pilot/](../../src/json_watermark_pilot/) |
| 20 个 pilot 输入与参考答案 | [data/pilot.jsonl](../../data/pilot.jsonl) |
| 两类共享 schema | [data/schemas/](../../data/schemas/) |
| 20 条原始输出及 token／熵日志 | [results.jsonl](../../runs/pilot-no-watermark-seed42/results.jsonl) |
| 模型、采样参数与数据指纹 | [manifest.json](../../runs/pilot-no-watermark-seed42/manifest.json) |
| A 侧摘要与交接文件校验值 | [summary.json](../../runs/pilot-no-watermark-seed42/summary.json)、[handoff.json](../../runs/pilot-no-watermark-seed42/handoff.json) |

这是无水印、种子 42、两个 schema 家族各 10 条的接口试验。数据均标记为 pilot，不属于正式测试集。原始生成代码的首次仓库提交为 `7409269bffc2ec1d827ae7e1bd68ae2449f88124`；配置标识以 manifest／handoff 中的完整 config_id 为准。

## B 如何验收

按 [轻量环境说明](../HANDOFF_WORKFLOW.md) 准备后，在仓库根目录运行：

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-seed42 --require-all-correct
```

预期：20 个唯一结果，JSON 合法、符合 schema、参考字段精确匹配均为 20/20，文件指纹与日志结构一致；命令返回 PASS。查看 `reports/pilot-no-watermark-seed42/REPORT.md`，其中记录验收代码提交及工作区状态。

网页检查位置：仓库 Actions → Handoff checks → 对应提交。Summary 可看文字报告，Jobs 看日志，Artifacts 下载完整报告。机器验收不重新运行模型、解码 tokenizer 或计算水印检测率。

## B 需要回传什么

在发起方建立的交接 Issue 中回复：已收到；使用的代码提交；测试报告链接或附件；接收／需要修改；若有问题则列出 sample_id、方法、种子和现象。验收通过后由 B 关闭 Issue。

当前仓库只有模板和本页交接说明，尚未代发起方创建交接 Issue，也未向 B 发送通知。B 加入仓库后，由发起方使用“双人项目交接”表单发布，按实际账号指定接收方。
