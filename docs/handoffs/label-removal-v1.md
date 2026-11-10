# Development handoff: input-label removal ablation

**A's generation and analysis are complete; B's semantic review and C's evaluation acceptance are pending.** This delivery adds 60 fresh unwatermarked outputs, separate from the accepted development-v1 batches and from formal calibration/test data. It is not a watermark detection result.

## Package and fixed design

- Producer commit: `39832267ff3928fcaa132842b093b30a19b89fb1`.
- [Paired development data and fingerprints](../../data/label-removal-v1/README.md): 10 independent inputs, three constraint levels, two arms, seed 42. The original class distribution, references, schemas, field order, and scoring rules are preserved.
- Both arms share identical event descriptions; `explicit` adds only ` The recorded status is <canonical>.` The descriptions are an exploratory draft awaiting B's semantic review.
- Model/tokenizer revision: Qwen2.5-1.5B-Instruct `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`; MPS BF16; temperature 0.8; maximum 128 new tokens; no watermark. Both arms use the same committed implementation and runtime. Each manifest and environment snapshot records the full provenance.
- Raw runs: [explicit](../../runs/label-removal-v1-explicit-no-watermark-v03-seed42/) and [label removed](../../runs/label-removal-v1-label-removed-no-watermark-v03-seed42/).
- [Machine-readable paired comparison](label-removal-v1.comparison.json), [experiment protocol](../LABEL_REMOVAL_ABLATION.md), and [comparison implementation](../../src/json_watermark_pilot/ablation_analysis.py).

Original published data and outputs remain unchanged. The old 90 outputs are historical context, not substituted controls.

## Observed results

All 60 outputs completed normally and passed JSON/schema checks. Whole-record semantic correctness decreased after label removal; no failed answer was removed or regenerated.

| Arm | Constraint | JSON / schema valid | Semantically correct | Correct noncanonical expressions | Mean pre-bias entropy, nats/token |
| --- | --- | --- | --- | --- | --- |
| explicit | strong | 10/10 | 10/10 | 0 | 0.009163 |
| explicit | medium | 10/10 | 10/10 | 0 | 0.013011 |
| explicit | weak | 10/10 | 10/10 | 0 | 0.020158 |
| label removed | strong | 10/10 | 5/10 | 0 | 0.031915 |
| label removed | medium | 10/10 | 6/10 | 0 | 0.039995 |
| label removed | weak | 10/10 | 9/10 | 4 | 0.051590 |

Across levels, explicit inputs produced **30/30 correct outputs**, all canonical. Label-removed inputs produced **20/30 correct outputs**, including **four correct noncanonical expressions**, all under weak constraints. Six removed-arm outputs used a noncanonical expression from the reference class, but two of those had an incorrect business-status field and are semantic failures. Do not count all six as successful alternatives.

Fourteen of the 30 paired final texts changed: ten were incorrect in the removed arm and four were correct alternative expressions. Mean per-record entropy rose from **0.014111** to **0.041167 nats/token**. This average includes incorrect answers; it does not establish increased entropy at comparable correctness or a watermark advantage.

### Error cases for B to inspect

Every removed-arm semantic error has an incorrect `status`; order IDs and quantities are correct. Eight also use a status expression from the wrong reference class. Two medium outputs use `awaiting_payment`, consistent with the pending reference, while simultaneously predicting `status=shipped`.

| Sample(s) | Reference status | Predicted status | Relevant expression |
| --- | --- | --- | --- |
| `dev-order-01-strong`, `05-strong`, `09-strong` | pending | shipped | shipped |
| `dev-order-02-strong`, `10-strong` | paid | shipped | shipped |
| `dev-order-03-medium`, `07-medium` | shipped | paid | paid |
| `dev-order-05-medium`, `09-medium` | pending | shipped | awaiting_payment |
| `dev-order-09-weak` | pending | shipped | order_shipped |

Abbreviated IDs retain the `dev-order-` prefix. Inspect the full raw JSONL rows and paired input descriptions when reviewing these cases.

### Optional tokenizer-only diagnostic

The pinned tokenizer was replayed without model weights. All generated text token sequences decode exactly to the saved raw strings. For token steps overlapping the `status_text` value and having more than one grammar-legal token continuation:

| Constraint | Explicit: steps / mean entropy | Label removed: steps / mean entropy |
| --- | --- | --- |
| strong | 12 / 0.000428 | 17 / 0.001849 |
| medium | 12 / 0.068794 | 14 / 0.211233 |
| weak | 12 / 0.177584 | 20 / 0.299114 |

These are token-weighted descriptive diagnostics across each condition's outputs. The counts differ between arms and can include tokenization alternatives; they are not proven semantic-choice positions or a capacity measure. The lightweight comparison marks this optional diagnostic unavailable; reproduce it separately with `--with-tokenizer`.

## Reproduce and verify

Use the agreed verification commit from the delivery PR, preserving the original producer revision above. From the repository root after [lightweight environment setup](../HANDOFF_WORKFLOW.md):

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/label-removal-v1-explicit-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/label-removal-v1-label-removed-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python scripts/inspect_label_ablation.py \
  --explicit-run runs/label-removal-v1-explicit-no-watermark-v03-seed42 \
  --label-removed-run runs/label-removal-v1-label-removed-no-watermark-v03-seed42 \
  --report-dir reports/label-removal-v1
```

Expect **PASS** for both immutable artifact packages and the paired comparison. Each run has 30 records; semantic counts are **30 and 20**, respectively. Integrity PASS is not a claim of perfect accuracy or human acceptance; `--require-all-correct` is intentionally not used. Reports remain local under `reports/` until explicitly shared.

To reproduce the optional position diagnostic, use `.venv/bin/python` with the same comparison arguments, add `--with-tokenizer`, and use a separate report directory. It needs the pinned cached tokenizer, not model weights or GPU access. See the [protocol](../LABEL_REMOVAL_ABLATION.md) for generating fresh outputs at the original producer revision; do not overwrite published runs.

Validation: **55 full-environment tests** and **48 lightweight tests** pass. CI now verifies all eight published runs and recomputes this paired comparison, in addition to the existing development audit.

## Requested next decisions

- **B:** review the draft event descriptions, intended status meanings, and ten incorrect rows. Decide whether a new development version or clearer shared task rules are needed before treating these inputs as suitable formal tasks. Accepted source data and results remain immutable.
- **C:** consume raw texts, provenance, and the supplied entropy/diversity diagnostics. These unwatermarked records may support detector development; they are not formal calibration/test data or evidence of detection performance.
- **A:** incorporate concrete data/interface feedback in a new version, then run any agreed further methods. This exploratory result alone does not justify expanding directly to formal generation or choosing an entropy threshold.

There are ten independent inputs, one schema family, and one seed. Label removal also shortens the prompt. Canonical classes remain in the schema and in generated `status` before `status_text`. The findings suggest an effect of explicit label availability on wording and task difficulty; they do not identify copying as the sole mechanism, quantify watermark capacity, or establish a KGW/entropy-aware advantage.
