# Grammar feasibility check: formal-v2

This is the B → A check that the formal-v2 schemas can be executed under the real constrained decoder, done without model weights. It shows the grammar can express every correct answer and enforces each level's alias set. It does **not** show that the model answers correctly. That is the job of the 15-output smoke run.

| Check | Result |
| --- | --- |
| Compact reference accepted token by token by the LMFE mask, then EOS | 600 / 600 |
| Every other alias allowed at the sample's level accepted | 2,800 / 2,800 |
| First alias outside the level's enum rejected (strong, medium) | 560 / 560 |

The same counts held on formal-v1; v2 changes only the record-ID schema (pattern instead of enum), which the reference replay covers.

Settings: pinned Qwen tokenizer `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, `grammar.constrained_prefix` (forced field order, no whitespace), lm-format-enforcer 0.11.3, torch 2.8.0 CPU. The boolean `open` field in `account_mixed` passes, consistent with the merged boolean-enum fix (#12). Raw counts are in [formal-v2-grammar-feasibility.json](formal-v2-grammar-feasibility.json).

Reproduce (generation environment; CPU is enough; about 4 minutes):

```bash
PYTHONPATH=src .venv/bin/python scripts/check_grammar_feasibility.py --output docs/handoffs/formal-v2-grammar-feasibility.json
```
