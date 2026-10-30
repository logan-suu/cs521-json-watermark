# Synonym-choice development experiment and entropy-aware gating

[Back to README](../README.md) · [Development data](../data/development-v1/README.md) · [Shared KGW rules](KGW.md)

## Scope and rules

This development experiment uses 10 independent inputs, one schema family, and three candidate-set sizes. The first 60 generations compare unwatermarked and standard KGW generation; another 30 use entropy-aware KGW on the same pairs, for 90 outputs in total. B (Haiyue Liu / `Heyweol`) independently accepted all 90 outputs and audited the data and scorer; see the [acceptance record](handoffs/development-v1.md). These inputs neither expand the agreed formal experiment nor enter its calibration or test sets.

All three methods share the same model revision, prompt–schema pairs, seed 42, temperature 0.8, and maximum length 128. Watermarked methods also share `gamma=0.25`, `delta=2.0`, and the public development key.

The entropy-aware method adds only a gate: it applies the same bias as standard KGW when `H > tau` and preserves the unwatermarked distribution when `H <= tau`. H is the entropy after the grammar mask and temperature, measured before watermark bias and recorded in nats. This experiment explicitly fixes `tau=0.1` to test the interface; it is a development setting, not a formally calibrated choice.

Detection uses the same green-list rule and does not alter green counts using entropy logs. Final-text analysis retokenizes all outputs consistently; generation-token diagnostics are reported separately. C (Vaibhav Mattoo) owns the planned text-based detector, calibration, detection statistics, and reserialization robustness tests. The formal detector and calibration are not yet implemented.

## Reproduce generation

Use the [generation environment](PILOT.md) from the repository root. First run `python -m json_watermark_pilot prepare-development` to prepare the data, then execute:

```bash
.venv/bin/python -m json_watermark_pilot run --data-dir data/development-v1 --method no_watermark --limit 30 --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --device auto --seed 42 --output-dir outputs/development-no-watermark-v03-seed42
.venv/bin/python -m json_watermark_pilot run --data-dir data/development-v1 --method kgw --limit 30 --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --device auto --seed 42 --output-dir outputs/development-kgw-v03-seed42
.venv/bin/python -m json_watermark_pilot run --data-dir data/development-v1 --method entropy_kgw --entropy-threshold 0.1 --limit 30 --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --device auto --seed 42 --output-dir outputs/development-entropy-kgw-v03-tau010-seed42
```

The published local runs explicitly used `--device mps`. To resume an existing directory, the device and other arguments must match the original configuration. Use a new directory when the configuration, version, or source-file fingerprints differ. Generation times exclude model loading and one warm-up but may include subsequent schema or partition cache overhead.

## Publish and verify without a model

The generator saves a snapshot of the actual environment in its local output directory. Create a new published run with the model-free publishing script, for example:

```bash
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py --source outputs/development-no-watermark-v03-seed42 --run-id development-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py --source outputs/development-kgw-v03-seed42 --run-id development-kgw-v03-seed42
PYTHONPATH=src .venv-review/bin/python scripts/publish_run.py --source outputs/development-entropy-kgw-v03-tau010-seed42 --run-id development-entropy-kgw-v03-tau010-seed42
```

Existing published directories cannot be overwritten. Each snapshot contains checksums for the data, schemas, and outputs, along with the generation-code commit. Publication automatically checks the raw outputs and logs; `ready` alone does not mean a receiver has accepted the handoff.

After preparing the [lightweight environment](HANDOFF_WORKFLOW.md), receivers can verify each batch, for example:

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-entropy-kgw-v03-tau010-seed42
```

PASS here means data-consistency checks passed. Semantic correctness and exact canonical-expression matching are reported separately. With `--require-all-correct`, v0.3 requires every result to be semantically correct and normally completed; older pilots retain exact reference matching as their acceptance criterion. Incorrect model observations are preserved rather than removed before accuracy is calculated.

## Reproduce the comparison

This requires tokenizer/LMFE dependencies from the generation environment, but no model weights:

```bash
PYTHONPATH=src .venv/bin/python scripts/inspect_development.py
```

The default output, `reports/development-v1-comparison.json`, includes correctness counts by method and constraint, measured entropy, output length, green fractions for original and retokenized outputs, gate fractions, and paired text changes. The script also replays the grammar and checks token decoding and support sets.

Green fractions are uncalibrated diagnostics and cannot be read as TPR/FPR. Each condition has only 10 independent inputs and one seed; the three constraint versions of an input are not three independent tasks. The team must still agree on formal data, splits, parameters, and detection thresholds: B owns data and scoring, A (Weipeng Su) owns generation, and C owns detection and calibration.
