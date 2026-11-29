# Text-side KGW detector (C)

[Back to README](../README.md) · [Detector code](../src/json_watermark_pilot/detector.py) · [Calibration helpers](../src/json_watermark_pilot/stats.py) · [Tests](../tests/test_handoff_detector.py) · [Development snapshot](handoffs/detector-development-v1.json)

Owner: C, Vaibhav Mattoo (`vaibhav-mattoo`). Status: **development prototype**. The rule below is a proposal; it is not frozen until A, B and C agree on it before calibration.

## Detection rule `kgw-text-zscore-v1`

| Item | Proposed rule |
| --- | --- |
| Input | The complete received `output_text`. Generation token traces are never used. |
| Tokenization | Pinned Qwen2.5-1.5B-Instruct tokenizer (revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`), `add_special_tokens=False`. Decoding the IDs must reproduce the text exactly, or scoring stops. |
| Partition | The shared [`KGW`](../src/json_watermark_pilot/watermark.py) partition `kgw-hmac-sha256-python-sample-v1`, context width 1, full vocabulary 151,936, gamma 0.25, same key as generation. The detector checks that a watermarked run's descriptor matches. `delta` and `tau` are generation-only settings. |
| Repeats | Each distinct adjacent token pair is scored once. The first token has no in-text context and is not scored. This is the same counting as `KGW.token_diagnostic`. |
| Statistic | `z = (G − γT) / sqrt(γ(1−γ)T)`, plus the exact one-sided binomial tail `P[Bin(T, γ) ≥ G]`. `T = 0` gives no score, which is never flagged but stays in the denominators. |
| Decision | Flag when `z > threshold`. The threshold comes from calibration negatives only (`stats.select_threshold`): with n negatives, at most ⌊target·n⌋ may exceed it. Calibrate separately for each method and constraint level. |
| Uncertainty | `stats.cluster_bootstrap` resamples independent `input_id`s, so all constraint levels, methods and seeds for an input move together. |
| Robustness | `detector.reserialize` produces `compact`, `indent2` and `sort_keys` variants, checks the parsed data is unchanged, then rescores with the frozen detector. It also reports the fraction of tokens that changed. Unparseable outputs are counted separately. |

Interface check ([Issue #9](https://github.com/logan-suu/cs521-json-watermark/issues/9)): `dev-order-01-strong` retokenizes to the expected 22 IDs, and scores **5/20 green** (z = 0). Its generation trace would give 6/20. Both values are fixed in the tests.

## Reproduce

Scoring needs the tokenizer only; no PyTorch, GPU or model weights. The first run downloads the tokenizer files to `.cache/huggingface`.

```bash
python3 -m venv .venv-detector
.venv-detector/bin/python -m pip install -r requirements-detector.txt
PYTHONPATH=src .venv-detector/bin/python scripts/score_detector.py --output docs/handoffs/detector-development-v1.json
PYTHONPATH=src .venv-detector/bin/python -m unittest tests.test_handoff_detector -v
```

`score_detector.py` scores the three accepted development runs by default. Pass `--run runs/<run_id>` one or more times to score other batches. Reports go to `reports/detector-development-v1/` (`REPORT.md`, `scores.json`). The committed snapshot stores each record's text hash, retokenized IDs and scores. CI (`test_handoff_detector.py`, lightweight environment) checks the hashes against the immutable runs, rescores every stored token sequence, and checks that identical texts get identical scores.

## Development results (diagnostic only)

**Accepted development runs (90 outputs).** Paired texts are identical across all three methods, and also across constraint levels. Every record therefore scores the same in every run: mean z −0.792, max z 0.000, mean green fraction 0.174, 0/30 records with p < 0.05 in each run. All 90 retokenize differently from their generation traces. `compact` changes nothing. `sort_keys` changes 18% of tokens and leaves z unchanged. `indent2` changes 36% of tokens and moves mean z to 1.739 for every method, watermarked or not. This happens because the new whitespace tokens create new pairs, not because of watermark evidence. It is one reason robustness must be judged against negatives transformed the same way.

**Label-removed runs (PR #10, not yet on `main`).** Scored from `4a4eab3a3df2bff2b35c02fdc021bd6822cec123` with the same settings:

| Run | Mean z (strong / medium / weak) | Max z | p < 0.05 |
| --- | --- | ---: | ---: |
| Label-removed, no watermark | −1.014 (−1.356 / −0.555 / −1.130) | 0.000 | 0/30 |
| Label-removed, KGW | −0.662 (−0.792 / −0.568 / −0.626) | 0.000 | 0/30 |
| Label-removed, entropy-aware KGW | −0.662 (identical texts) | 0.000 | 0/30 |

All 30 KGW / entropy-aware pairs are identical texts with identical scores, as Issue #11 requires. The 18 texts the marked runs share with the baseline also have equal scores. The marked runs average slightly higher, but no output comes close to any plausible detection threshold. With about 20 scored pairs per output, even a perfect all-green output would reach only z ≈ 7.7, and these outputs have far fewer free tokens. Detection power has to come from expression-choice positions, which this data rarely varies.

## Recommendations to A and B (for calibration planning)

1. **Detection capacity is the bottleneck, not the detector.** Most tokens in these outputs are fixed by the schema (keys, punctuation, enum IDs). Formal families should include enough free-choice positions (several aliased fields or arrays) for an output to accumulate evidence, or they should report clearly that per-output detection is infeasible at that constraint level.
2. **Consider scoring only free positions as a pre-registered secondary rule.** Many scored pairs are forced by the grammar and dilute z. A grammar-aware variant that skips forced pairs would need the schema at detection time. It is a separate scheme and must be calibrated on its own, not swapped in after seeing test results.
3. **Calibrate per constraint level and method.** No-watermark texts differ by level (strong −1.36 vs medium −0.56 mean z above). One global threshold would mix those distributions.
4. **Robustness baselines.** Always transform negatives identically. `indent2` shifts scores for unwatermarked text too.

## Not yet done

- Calibration (needs B's frozen split and A's calibration outputs), threshold freeze, test TPR/FPR with input-level intervals, second-key check, and figures.
- Agreement from all three members on the rule above before formal use.
