# Input-label removal development ablation v1

This exploratory data version tests whether adding an explicit canonical label to an otherwise identical event description changes expression choice or grammar-conditioned entropy. It is **development-only**. The event descriptions are a draft awaiting B's semantic review; they are not an approved or frozen formal benchmark.

## Paired design

Both arms contain the same 10 independent order inputs, each with strong/medium/weak constraints, for 30 prompt–schema pairs per arm. The original 3/3/2/2 distribution across pending/paid/shipped/cancelled is retained. Both arms preserve the original `development-v1` sample IDs, input IDs, schemas, references, scoring metadata, instructions, quantities, and record order; only `input_text` changes. Schema files are byte-identical to the originals.

- **`label_removed`** contains an event description, order ID, and quantity, without any original canonical label or approved alias in the input text. The check is case-insensitive and matches whole words or identifiers, including underscore-separated aliases.
- **`explicit`** contains that exact same input text followed by ` The recorded status is <canonical>.` Removing this single added clause recovers the paired label-removed input exactly.

For example, one paired input is:

```text
label_removed: Order D100. The order is active. The customer has transferred no money, and the goods are still in the warehouse. The quantity is 1.
explicit:      Order D100. The order is active. The customer has transferred no money, and the goods are still in the warehouse. The quantity is 1. The recorded status is pending.
```

There is one fixed event description per class. Event facts and task requirements are shared between arms; the intervention adds one redundant label clause. This controls the main wording/reasoning confound that would arise from comparing an old label-only input with a new narrative input. Prompt length still differs, so the contrast is not an isolated change to one token. The old 90 outputs are historical context, not fresh causal controls for this ablation. Generate both arms anew under the same producer commit and runtime.

Canonical labels remain in the shared schema and in the required generated `status` field before `status_text`. Consequently, this experiment tests input-label presence; it does not remove every opportunity for copying or establish a unique cause of low diversity. Do not use these inputs for formal detector calibration or held-out evaluation.

## Prepare and check

From the repository root, using the lightweight review environment:

```bash
PYTHONPATH=src .venv-review/bin/python scripts/prepare_label_ablation.py
PYTHONPATH=src .venv-review/bin/python -m unittest discover -s tests -p 'test_handoff_ablation_data.py' -v
```

The preparation command supports `--data-dir PATH`. It validates the schemas and reference objects and preflights both arms before writing. Identical existing files are left untouched; any conflicting existing file rejects the whole operation. Changes require a new data version.

The generation CLI can load either arm directly through `--data-dir data/label-removal-v1/explicit` or `--data-dir data/label-removal-v1/label_removed`. Pass `--limit 30` explicitly; the CLI default of 20 would omit intended pairs. The initial plan is one unwatermarked seed on each arm: 10 inputs × 3 constraints × 2 arms = 60 outputs. These are repeated versions of 10 tasks, not 60 independent tasks.

Record schema validity, semantic correctness, canonical/alternative expression use, and measured entropy. Initial results are descriptive development diagnostics, not calibrated TPR/FPR estimates or formal evidence for choosing a watermark threshold. A owns generation and logs; B reviews the descriptions and scoring; C owns detector/calibration work.

## Canonical fingerprints

These hashes use `json_watermark_pilot.data.digest`, the same canonical JSON SHA256 function used in generation manifests. They describe each arm's full 30-record sample list and schema mapping. File-level publication checksums are recorded separately when runs are published.

| Arm | Dataset SHA256 | Schemas SHA256 |
| --- | --- | --- |
| `explicit` | `ba7d021267afb128ca15f0c6c9d4269dc9b15bc69dfc7644c76bbc64e30fa6d2` | `1635e7886efbeeeb4b181c91953d73fc19d6ef71b65ea99f04c86d80ad1b24f5` |
| `label_removed` | `433652c9cd862e94ebefc3ba239649321b65424038771cc096132558f6d6fd1f` | `1635e7886efbeeeb4b181c91953d73fc19d6ef71b65ea99f04c86d80ad1b24f5` |
