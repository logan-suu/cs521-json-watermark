# Formal experiment freeze: proposal

[Back to README](../README.md) · [Project scope](PROJECT_SCOPE.md) · [Handoff workflow §7](HANDOFF_WORKFLOW.md#7-milestones-and-shared-freeze)

**Status: proposal by C. Nothing here is agreed.** Scope and shared experimental rules need all three members' agreement (CONTRIBUTING.md). Each member should comment on the PR, change any value, and tick their box below. Once all three agree, record the merged commit as the freeze revision. Generate formal test outputs only after that.

Values marked *proposed* are suggestions meant to start the discussion. Values marked *existing* are already in use and are listed so they are frozen explicitly.

## 1. Data (owner B)

| Item | Proposal |
| --- | --- |
| Dataset | `data/formal-v1`, once B approves it (draft in #15) or a B revision |
| Split | Inputs 00–09 per family = calibration (50); 10–39 = test (150). All levels of an input stay together. *proposed* |
| Scoring | `alias_paths_v1` with strict JSON types (#15). Invalid or truncated outputs count as incorrect and are never removed. *proposed* |
| Metrics | Whole-record accuracy (primary) and per-field accuracy. JSON parse rate and schema compliance reported separately. *existing scope* |

## 2. Generation (owner A)

| Item | Value |
| --- | --- |
| Model / revision | Qwen2.5-1.5B-Instruct `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` *existing* |
| Decoding | temperature 0.8, top_k 0, top_p 1.0, max_new_tokens 128, forced field order, no whitespace, batch size 1 *existing* (worst-case formal output is 83 tokens) |
| Producer code | A clean checkout that includes #12. Record `source_commit` per run. *existing* |
| Seeds | 101, 202, 303 *proposed*; any three agreed integers, fixed before calibration |
| Primary key | A new private key, not the public development key. Commit only its SHA-256 `key_id`. A shares the value with C out of band. *proposed* |
| Second key | Another private key for the second-key subset (§5). *proposed* |
| gamma | 0.25 *existing* |
| delta candidates | {2.0, 4.0} *proposed*. The development value 2.0 produced identical texts on the accepted runs, so a stronger option is included. |
| tau candidates | The 50th and 75th percentiles of pre-bias entropy, taken over steps with more than one legal token in the seed-101 no-watermark calibration traces *proposed* |

## 3. Calibration and selection (A + C, calibration data only)

1. A generates the no-watermark baseline on calibration inputs: 50 × 3 levels × 3 seeds = **450 outputs**. These are also the negatives for threshold selection.
2. A generates the candidates on seed 101 only: KGW at δ∈{2, 4} and entropy-aware KGW at δ∈{2, 4} × τ∈{q50, q75}. That is 6 configurations × 150 = **900 outputs**. Total tuning is 1,350, slightly above the scope's guide of about 1,000, because the 450 baseline doubles as the required negatives.
3. C scores everything with detector `kgw-text-zscore-v1` (docs/DETECTOR.md). Thresholds are set per constraint level from the 450 negatives at a 5% target FPR (`evaluate_detection.py calibrate`). B scores correctness.
4. **Selection rule** (*proposed*), applied separately to each method: choose the configuration with the highest mean calibration TPR across levels, provided its whole-record accuracy is no more than 2 percentage points below the seed-101 baseline. On a tie, choose the smaller δ, then the higher τ. If no configuration meets the accuracy bound, choose the one with the best accuracy and report that.
5. Also keep KGW and entropy-aware KGW at the **same δ** as a direct comparison (scope §4), whichever δ is selected.
6. Freeze the selected configurations, thresholds file, seeds and key IDs in this document before any test generation.

## 4. Detection and statistics (owner C)

| Item | Proposal |
| --- | --- |
| Detector | `kgw-text-zscore-v1`: retokenized received text, distinct adjacent pairs, z-score. Generation traces are never used. |
| Decision | Flag if z > the frozen per-level threshold. Unscoreable outputs are not flagged but stay in denominators. |
| Primary metric | TPR at a 5% target FPR, plus the actual test FPR, per method × level. Per-family results also reported. |
| Intervals | 95% percentile bootstrap, 2,000 resamples of test `input_id`s. All levels, methods and seeds of an input are resampled together. |
| Robustness | `compact`, `indent2` and `sort_keys`, applied identically to watermarked and no-watermark outputs. Thresholds stay frozen. Report token-change fraction and parse failures. Any recalibrated recovery analysis is reported separately. |
| Length | Repeat the main comparison within output-length tertiles. |
| Claims | Claim a detection advantage only at comparable correctness. A null result is valid. |

## 5. Test generation (owner A) and second key

- Main experiment: 150 test inputs × 3 levels × (no watermark + the two frozen methods) × 3 seeds = **4,050 outputs**.
- Second-key subset: test inputs `10`–`15` of each family (30 inputs) × 3 levels × 2 marked methods × seed 101 = **180 outputs**. These reuse the matching no-watermark outputs as negatives, and the thresholds are recalibrated for that key on its own calibration negatives. *proposed*
- No reruns of individual conditions after seeing results. Any deviation becomes a redefined experiment and is reported as such.

## Agreement

- [ ] A — Weipeng Su (`logan-suu`)
- [ ] B — Haiyue Liu (`Heyweol`)
- [ ] C — Vaibhav Mattoo (`vaibhav-mattoo`)

Freeze revision (filled in after merge): `<full SHA>`
