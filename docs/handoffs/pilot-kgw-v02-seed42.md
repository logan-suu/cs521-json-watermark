# Historical paired handoff: standard KGW pilot

Original direction: A (`logan-suu`) → B ([Heyweol](https://github.com/Heyweol)). At publication, generation and automated verification were complete, manual acceptance was pending, and this page had not been sent as a notification. This is a historical pilot record. The later 90-output development handoff was [independently accepted by B](development-v1.md); that acceptance is not a separate acceptance record for these two older batches.

## Delivered material

- [v0.2 unwatermarked control](../../runs/pilot-no-watermark-v02-seed42/) and [v0.2 standard KGW](../../runs/pilot-kgw-v02-seed42/), with 20 outputs each from the same inputs and reference answers.
- Pinned Qwen2.5-1.5B-Instruct revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, seed 42, temperature 0.8, and the same grammar policy. KGW uses `gamma=0.25` and `delta=2.0`.
- [Implementation and shared interface](../KGW.md), [fixed protocol tests](../../tests/test_handoff_watermark.py), and [reproducible comparison script](../../scripts/inspect_kgw_pilot.py). Each batch's `handoff.json` records its generation-source commit.

## Measurements

| Check / metric | Unwatermarked | Standard KGW |
| --- | --- | --- |
| Records / normal completions | 20/20 | 20/20 |
| JSON / schema / reference checks | All 20/20 | All 20/20 |
| Original tokens decode to saved text | 20/20 | 20/20 |
| Per-step grammar legality / support checks | 435 steps passed | 436 steps passed |
| Mean green-bigram fraction, generated tokens | 0.2357 | 0.2391 |
| Mean green-bigram fraction, retokenized text | 0.1920 | 0.1920 |
| Total local generation seconds, excluding loading / warm-up | 38.701 | 40.101 |

**All 20 final texts are identical between methods; 19 generation-token sequences are identical.** The only difference is token segmentation for `pilot-ticket-01`, not output text. All 20 outputs in each batch tokenize differently when retokenized than during their own generation.

This pilot therefore completes KGW injection, logging, and offline checking, but **does not demonstrate a text-based detection advantage**. Changes in green fractions in generation-token logs are not evidence of a watermark in received text. Formal evaluation should retokenize all output texts consistently, including after serialization transformations, and record differences from generated tokens.

Green fractions are simple averages of per-output deduplicated bigram fractions without calibrated detection thresholds. This pilot provides no TPR/FPR estimates. Timing comes from two sequential, single-pass batches without repetition or run-order control and cannot establish strict overhead claims. Complete values are in the [comparison JSON](pilot-kgw-v02-seed42.comparison.json).

## Receiver verification

Prepare the [lightweight environment](../HANDOFF_WORKFLOW.md), then run from the repository root:

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-v02-seed42 --require-all-correct
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-kgw-v02-seed42 --require-all-correct
```

Both should return PASS. Reports are written to their respective `reports/<run_id>/` directories. KGW green flags and output-side diagnostics are independently recomputed without a model or PyTorch.

Retokenization and grammar replay require the generation environment's tokenizer/LMFE dependencies, but no model weights:

```bash
PYTHONPATH=src .venv/bin/python scripts/inspect_kgw_pilot.py
```

The output is `reports/kgw-pilot-comparison.json`. Rerunning on the same files should reproduce the structure, counts, and green fractions in the attached JSON.

For a new acceptance check, reply in the relevant handoff issue with the commit used, both reports, an accepted/changes-needed decision, and suggestions for the formal detection interface. Freeze the partition version, token handling, and repeated-bigram rule together; see [KGW documentation](../KGW.md) for the public development key.

## Subsequent work

The original next step was entropy-aware gating and data with alternative expressions; the [development experiment](../DEVELOPMENT.md) now records that work. Current ownership is A for generation, B for data/scoring, and C (Vaibhav Mattoo) for text-based detection, calibration, statistics, and robustness. Formal parameters, splits, and detection thresholds remain to be agreed. These inputs remain pilot-only.
