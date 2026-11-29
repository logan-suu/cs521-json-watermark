# Formal experiment freeze: proposal

[Back to README](../README.md) · [Project scope](PROJECT_SCOPE.md) · [Handoff workflow §7](HANDOFF_WORKFLOW.md#7-milestones-and-shared-freeze)

**Status: frozen by C on 2026-11-29 before any test generation (see "Frozen configuration" below). A's and B's sign-off is still pending; the frozen values were chosen by the rules below on calibration data only.** Originally: Scope and shared experimental rules need all three members' agreement (CONTRIBUTING.md). Each member should comment on the PR, change any value, and tick their box below. Once all three agree, record the merged commit as the freeze revision. Generate formal test outputs only after that.

Values marked *proposed* are suggestions meant to start the discussion. Values marked *existing* are already in use and are listed so they are frozen explicitly.

## 1. Data (owner B)

| Item | Proposal |
| --- | --- |
| Dataset | `data/formal-v2`: B's formal-v1 revision (#21) with record IDs as a format pattern instead of a 40-value enum, after the smoke run showed ID copying from the enum (data/formal-v2/README.md) |
| Split | Inputs 00–09 per family = calibration (50); 10–39 = test (150). All levels of an input stay together. *proposed* |
| Scoring | `alias_paths_v1` with strict JSON types, run contract `exact-or-alias-rules-v2`. Generator, receiver and B's correctness evaluator share one predicate (`audit.score_parsed`). Invalid or truncated outputs count as incorrect and are never removed. *proposed* |
| Metrics | Whole-record accuracy (primary) and per-field accuracy. JSON parse rate and schema compliance reported separately. *existing scope* |

## 2. Generation (owner A)

| Item | Value |
| --- | --- |
| Model / revision | **Qwen2.5-3B-Instruct `aa8e72537993ba99e69dfaafa59ed015b17504d1`**, selected by the model check below (development work used 1.5B `989aa79…`). Same Qwen2.5 tokenizer and 151,936-token vocabulary. |
| Model check (calibration only) | The formal-v2 smoke run was 3/15 correct with 1.5B (rule-classification errors, not format errors). Before any watermarked run, generate the seed-101 no-watermark baseline on all 150 calibration samples with both Qwen2.5-1.5B-Instruct and Qwen2.5-3B-Instruct (scope allows 1B–3B). **Rule, fixed before seeing the outputs:** use 3B only if its whole-record calibration accuracy is at least 5 percentage points higher; otherwise keep 1.5B. Test inputs are never used. **Result (A40, job 24773048):** 1.5B 59/150 (39.3%), 3B 118/150 (78.7%), all schema-valid, so **3B is selected**. |
| Decoding | temperature 0.8, top_k 0, top_p 1.0, max_new_tokens 128, forced field order, no whitespace, batch size 1 *existing* (worst-case formal output is 83 tokens) |
| Producer code | A clean `main` checkout that includes formal-v2. Record `source_commit` per run. *existing* |
| Device | One NVIDIA A40 (NCSA Delta, bf16) for every calibration and test run, recorded in each manifest. Device-level numerical differences are not mixed within the experiment. *proposed* |
| Seeds | 101, 202, 303 *proposed*; any three agreed integers, fixed before calibration |
| Primary key | A new private key, not the public development key, kept out of the repository. `key_id` = `58d032cddca0a2ab315196608477bd40dd7eecf708a7481c74122c8e8f0e52ad`. The planner checks it before every watermarked batch. |
| Second key | Another private key for the second-key subset (§5). `key_id` = `5fb2ba90a461af5921a884f296b80af27d94caa70a0a82e08bd6462f25a334d7`. |
| gamma | 0.25 *existing* |
| delta candidates | {2.0, 4.0} *proposed*. The development value 2.0 produced identical texts on the accepted runs, so a stronger option is included. |
| tau candidates | The 50th and 75th percentiles (nearest rank) of pre-bias `entropy_nats`, pooled over text steps (EOS excluded) with `allowed_token_count > 1` in the seed-101 no-watermark calibration traces. C computes them with `scripts/entropy_quantiles.py` and posts both numbers here. If q50 = q75, record the tie and run that configuration once. *proposed* |

## 3. Calibration and selection (A + C, calibration data only)

1. A generates the no-watermark baseline on calibration inputs: 50 × 3 levels × 3 seeds = **450 outputs**. All 450 are negatives for threshold selection. The seed-101 subset (150) is the paired baseline for correctness comparisons.
2. A generates the candidates on seed 101 only, using the queue in #23 (`docs/GENERATION_READINESS.md`, single-seed calibration checklist): KGW at δ∈{2, 4} and entropy-aware KGW at δ∈{2, 4} × τ∈{q50, q75}. That is 6 configurations × 150 = **900 outputs** (fewer if q50 = q75). Total tuning is 1,350, slightly above the scope's guide of about 1,000, because the 450 baseline doubles as the required negatives. The KGW batches can run before the quantiles are posted.
3. C scores everything with detector `kgw-text-zscore-v1` (docs/DETECTOR.md). Thresholds are set per constraint level from the 450 negatives at a 5% target FPR (`evaluate_detection.py calibrate`). B scores correctness.
4. **Selection rule** (*proposed*), applied separately to each method: choose the configuration with the highest mean calibration TPR across levels, provided its whole-record accuracy is no more than 2 percentage points below the seed-101 baseline on the same sample IDs. On a tie, choose the smaller δ, then the higher τ. If no configuration meets the accuracy bound, choose the one with the best accuracy and report that.
5. Also keep KGW and entropy-aware KGW at the **same δ** as a direct comparison (scope §4), whichever δ is selected.
6. Freeze the selected configurations, thresholds file, seeds and key IDs in this document before any test generation.

**Measured τ (3B seed-101 baseline, 5,984 multi-choice steps, `scripts/entropy_quantiles.py`).** q50 = 1.97e-8 nats and q75 = 5.67e-6 nats. At these values the gate opens on almost every step where a bias can change the token, so entropy-aware KGW would be nearly identical to KGW. Following the contingency noted in #18 before any data existed, and still before any watermarked output was scored, the candidate set is **extended** with q90 = 2.35e-3 and q95 = 8.58e-2 nats. Only 4.9% of multi-choice steps exceed 0.1 nats. The selection rule in step 4 applies to all four τ values, and the q50/q75 results are reported as pre-registered. That adds 600 calibration outputs, 1,950 in total.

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

## Frozen configuration (calibration result, 2026-11-29)

Calibration ran on one A40 (NCSA Delta) with Qwen2.5-3B-Instruct `aa8e725`: 13 packages and 1,950 outputs, in #30. Detector `kgw-text-zscore-v1` with the primary key. Files are in `docs/handoffs/freeze/`: scores, `thresholds-formal-v2-3b.json`, `selection-formal-v2-3b.json`. Reproduce with `scripts/select_configuration.py`.

**Thresholds** (450 negatives, 150 per level, 5% target FPR; flag if z > threshold): weak 0.891, medium 1.202, strong 1.202.

| Configuration | Accuracy | Mean calibration TPR | Eligible (≥ 0.767) |
| --- | ---: | ---: | --- |
| no watermark, seed 101 (baseline) | 0.787 | — | — |
| KGW δ2 | 0.793 | 0.047 | yes |
| KGW δ4 | 0.747 | 0.060 | no |
| entropy-aware δ2, τ q50/q75/q90/q95 | 0.793 each | 0.047 each | yes |
| entropy-aware δ4, τ q50 / q75 / q90 | 0.747 / 0.747 / 0.753 | 0.060 each | no |
| entropy-aware δ4, τ q95 | 0.767 | 0.053 | yes |

**Selected (rule in §3.4):** KGW **δ = 2**; entropy-aware KGW **δ = 4, τ = q95 = 0.0857764333486557 nats**.

**Same-δ comparisons (§3.5).** The selected deltas differ, so both same-δ partners are also run as secondary conditions:
- entropy-aware δ2 τ q95, compared with KGW δ2. On calibration its 150 texts were identical to KGW δ2.
- KGW δ4, compared with entropy-aware δ4 τ q95. On calibration 22/150 texts differ.

**Test generation (§5), updated.** 150 test inputs × 3 levels × 3 seeds (101, 202, 303) × 5 conditions = **6,750 outputs**. The conditions are no watermark, KGW δ2, entropy-aware δ4 q95 (the primary pair), and the two same-δ partners. The second-key subset is test inputs 10–15 of each family × 3 levels × the primary pair × seed 101 = 180 outputs, with the second key `5fb2ba90…` and thresholds recalibrated for that key on the calibration negatives. The primary comparison is the selected pair; the same-δ comparisons are secondary.

**Calibration finding, recorded before testing.** Every configuration's calibration TPR is 0.04–0.08, the same as the 5% FPR, with mean z near 0. At γ = 0.25 and δ ≤ 4, these 25–100-token JSON outputs carry too little watermark evidence for the text-side detector. The test run measures this formally; no setting is retuned.

## Agreement

- [ ] A — Weipeng Su (`logan-suu`)
- [ ] B — Haiyue Liu (`Heyweol`)
- [x] C — Vaibhav Mattoo (`vaibhav-mattoo`)

Freeze revision (filled in after merge): `<full SHA>`
