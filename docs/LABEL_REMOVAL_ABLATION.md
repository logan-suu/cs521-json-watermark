# Input-label removal ablation

This is A's next development experiment after B accepted the original 90-output delivery. It tests whether an explicit canonical label in the input affects expression selection and grammar-conditioned entropy. It does not calibrate a watermark or estimate TPR/FPR.

**Completed development run:** both arms now have 30 published outputs. Explicit inputs are correct in 30/30 cases; label-removed inputs in 20/30, including four correct alternative expressions. [Results, error cases, and B/C handoff](handoffs/label-removal-v1.md). Human semantic/evaluation acceptance remains pending.

## Design fixed before generation

- Ten independent development inputs, one schema family, original 3/3/2/2 class distribution.
- Three constraint levels, two input arms, one unwatermarked seed: **60 fresh outputs**.
- Both arms share the same event description, order ID, quantity, instruction, reference, scoring rules, and schemas. The `explicit` arm adds only ` The recorded status is <canonical>.` to the `label_removed` input.
- Fixed Qwen2.5-1.5B-Instruct revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, seed 42, temperature 0.8, maximum 128 new tokens, no top-k/top-p truncation, compact JSON and fixed field order.
- Run both arms at the same committed source revision, on the same explicit device. The initial local execution uses MPS BF16. CPU FP32 requires a separate paired execution and its own run IDs.

[Data and exact fingerprints](../data/label-removal-v1/README.md) are versioned separately from the original data. Event descriptions are an exploratory draft for B's semantic review. Old data, published runs, and comparisons remain unchanged; old outputs are not substituted for the fresh explicit arm.

## Prepare, inspect, and execute

Commands run from the repository root. The lightweight environment prepares and tests the data; actual generation needs the [generation environment](PILOT.md) and cached model weights.

```bash
PYTHONPATH=src .venv-review/bin/python scripts/prepare_label_ablation.py
PYTHONPATH=src .venv/bin/python scripts/run_label_ablation.py
```

The second command prints the plan without starting the model. It should contain two runs of 30 records, identical settings, different dataset fingerprints, and the same schema fingerprint. Commit the implementation and data before execution:

```bash
PYTHONPATH=src .venv/bin/python scripts/run_label_ablation.py --device mps --execute
```

The runner uses offline cached weights, records a plan under `outputs/label-removal-v1/`, and invokes the existing generator once per arm. An explicit `--limit 30` prevents the generator's default limit of 20 from dropping pairs. Each arm excludes one warmup from recorded latency. The runner preserves existing records, stops on generation errors, and rejects a changed plan or source revision. Inspect any failure; do not silently discard or selectively rerun it.

Expected local directories:

- `outputs/label-removal-v1/label-removal-v1-explicit-no-watermark-v03-seed42/`
- `outputs/label-removal-v1/label-removal-v1-label-removed-no-watermark-v03-seed42/`

## Compare and publish

The paired comparator recomputes task correctness from raw text and reports expression use, output changes, and pre-bias entropy. It validates coverage and matched settings. Failures remain in accuracy denominators; task correctness is separate from artifact integrity.

```bash
PYTHONPATH=src .venv-review/bin/python scripts/inspect_label_ablation.py \
  --explicit-run outputs/label-removal-v1/label-removal-v1-explicit-no-watermark-v03-seed42 \
  --label-removed-run outputs/label-removal-v1/label-removal-v1-label-removed-no-watermark-v03-seed42 \
  --report-dir reports/label-removal-v1
```

For optional token-position diagnostics, use the generation environment and add `--with-tokenizer`. The script enables offline mode before importing Transformers and loads the pinned tokenizer from the local cache, without model weights. The lightweight report explicitly marks these diagnostics unavailable when no tokenizer is provided.

Publish complete local runs with new IDs, preserving their original producer commit:

```bash
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py \
  --source outputs/label-removal-v1/label-removal-v1-explicit-no-watermark-v03-seed42 \
  --run-id label-removal-v1-explicit-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py \
  --source outputs/label-removal-v1/label-removal-v1-label-removed-no-watermark-v03-seed42 \
  --run-id label-removal-v1-label-removed-no-watermark-v03-seed42
```

Then verify each published path with `python -m json_watermark_pilot verify --run runs/<run_id>`. Do not require every model answer to be correct to publish an honest development result.

## Interpretation and handoff

Compare JSON/schema validity, semantic correctness, canonical versus approved alternative expressions, and paired entropy changes. Summaries are descriptive for ten independent inputs. The three levels and two arms are repeated versions of those tasks, not 60 independent tasks.

An input-label effect is one possible explanation for the old low-diversity result. The schema still names canonical classes and expressions, and `status` is generated before `status_text`; this experiment does not isolate those other copying opportunities. The label clause also changes prompt length, so latency is descriptive and cannot establish watermark overhead.

A supplies immutable raw records, the paired report, settings, and producer revision. B reviews event meanings and correctness. C can inspect diversity/entropy diagnostics and later apply the detector. Further methods, seeds, or parameter tuning follow an explicit development decision; formal generation still requires the agreed data and calibration freeze.
