# Statistical Watermarking in JSON-Constrained Generation

CS521 Trustworthy AI Systems — course report (draft for team review)

Weipeng Su (A, generation), Haiyue Liu (B, data and scoring), Vaibhav Mattoo (C, detection and analysis)

[Project scope](PROJECT_SCOPE.md) · [Frozen design](FREEZE_PROPOSAL.md) · [Detector](DETECTOR.md) · [Test results](results/test/HEADLINES.md)

## Abstract

We measure how JSON-schema constraints interact with KGW statistical watermarking when generation is grammar-constrained and output fields have only a few approved wordings. We built a five-family benchmark of 200 independent inputs with weak, medium and strong constraint versions (600 prompt–schema pairs). We generated outputs from Qwen2.5-3B-Instruct under grammar-constrained decoding with no watermark, standard KGW and an entropy-gated KGW variant, and scored the received text with a key-based detector. All settings were chosen on 50 calibration inputs and frozen before generating 6,930 test outputs on 150 held-out inputs. Detection is null: at every constraint level, both watermarked methods are flagged at the same rate as unwatermarked text (TPR 0.04–0.09 against an actual FPR of 0.03–0.06). Accuracy is unaffected except under KGW at δ = 4 with weak constraints (−4.7 points, 95% CI [−8.0, −1.3]), a loss the entropy gate avoids. The cause is capacity, not the detector. Mean grammar-conditioned entropy is 0.01–0.03 nats per step, so the bias rarely changes a sampled token: 50–93% of watermarked outputs are byte-identical to the unwatermarked output with the same seed, and even the generator's own token trace has a green fraction of 0.25, the chance rate.

## 1. Introduction

Applications increasingly consume model output as structured data: JSON objects that must parse, match a schema and carry correct field values. Grammar-constrained decoders guarantee the format by masking every token the schema forbids. Watermarks of the KGW family [1] work in the opposite direction: they need the model to have real choices, so that a keyed bias toward a "green" part of the vocabulary leaves a statistical trace. When the grammar leaves one legal token, no bias can change the output; when the task has one correct answer, a bias that changes the output may break correctness.

We ask three questions (scope §1):

- **RQ1.** Across weak, medium and strong constraints on the same task, how do standard KGW detection, task correctness and grammar-conditioned entropy change?
- **RQ2.** Does applying the watermark only at high-entropy steps reduce correctness loss relative to standard KGW, and how does detection compare at comparable correctness?
- **RQ3.** How much watermark evidence survives a data-preserving change in JSON serialization?

Detection here means the presence of a watermark tied to a known key. It is not human-versus-AI classification.

## 2. Related work

Kirchenbauer et al. [1] introduced the green-list watermark: a hash of the previous token seeds a partition of the vocabulary, a bias δ is added to green logits, and a one-proportion z-test on the received tokens detects the mark without model access. Its strength depends on the entropy of each step; in low-entropy text such as code, few tokens can be steered. Later work targets that regime directly. Huang et al. [2] derive a Bayes-optimal detector for low-entropy text, and Jin et al. [3] adapt the watermark to grammar-guided code generation. Our entropy-gated variant follows this line and is not presented as new: it is a lightweight adaptation for schema-constrained JSON, and the contribution is a controlled, pre-registered evaluation of where the evidence goes.

## 3. Benchmark and design

**Data (owner B).** `data/formal-v2` has five schema families (flat order records, nested tickets, arrays of incident events, mixed-type records and multi-enum classification), 40 independent inputs per family, and three constraint versions of every input. Tasks are field extraction and classification with explicit rules, with programmatically generated references. The constraint level varies the number of approved expressions for each meaning in explanation fields: weak allows 8 per class, medium 4, strong 1. Every class's expressions are always present, so the schema never reveals the answer. formal-v2 differs from formal-v1 only in record-ID fields, which became `^PFX-[0-9]{4}$` patterns instead of a 40-value enum after a smoke run showed the model copying IDs from the enum ([data/formal-v2/README.md](../data/formal-v2/README.md)).

**Split.** Inputs 00–09 of each family are calibration (50 inputs, 150 samples), inputs 10–39 are test (150 inputs, 450 samples). All levels and seeds of an input stay in one split.

**Scoring.** Whole-record accuracy is primary: every business field must match the reference, and controlled explanation fields must use an approved expression for the correct class (`alias_paths_v1`, strict JSON types, run contract `exact-or-alias-rules-v2`). Invalid or truncated outputs count as incorrect. Generator, receiver and B's offline evaluator share one predicate (`audit.score_parsed`).

## 4. Methods

**Generation (owner A).** Qwen2.5-3B-Instruct at revision `aa8e725…`, bf16 on one NVIDIA A40 (NCSA Delta) for every calibration and test run. Each prompt contains the input record, the task instruction and the JSON Schema. LM Format Enforcer 0.11.3 restricts every step to schema-legal tokens with a fixed field order and compact serialization. Sampling uses temperature 0.8 over the full remaining support (top-k 0, top-p 1), batch size 1, at most 128 new tokens. The 3B model was chosen over 1.5B by a rule fixed before seeing the outputs (≥ 5 points better calibration accuracy; 1.5B scored 59/150 and 3B 118/150).

**Methods.** *No watermark* samples from the grammar-masked distribution. *KGW* uses an HMAC-SHA256 hash of the previous token and a private key to pick a green list of γ = 0.25 of the full 151,936-token vocabulary, and adds δ to the raw logits of grammar-legal green tokens before temperature scaling. The mask is applied first, so the bias can never restore an illegal token. *Entropy-aware KGW* computes the Shannon entropy of the grammar-masked, temperature-scaled distribution before the bias, and applies the same δ only when it exceeds τ.

**Detector (owner C).** `kgw-text-zscore-v1` retokenizes the received text with the pinned tokenizer, scores each distinct adjacent token pair once against the shared partition, and computes z = (G − γT)/√(γ(1−γ)T). Generation traces and entropy logs are never used. An output is flagged when z exceeds the threshold for its constraint level.

**Calibration and freeze.** On calibration inputs only, A generated 450 no-watermark outputs (3 seeds) and 1,500 watermarked candidates at seed 101: KGW at δ ∈ {2, 4} and entropy-aware KGW at δ ∈ {2, 4} × τ ∈ {q50, q75, q90, q95}. τ quantiles came from the pre-bias entropy of multi-choice steps in the seed-101 baseline: q50 = 1.97e-8, q75 = 5.67e-6, q90 = 2.35e-3 and q95 = 8.58e-2 nats. The pre-registered q50 and q75 were so small that the gate would open on almost every step, so q90 and q95 were added before any watermarked output was scored. Thresholds were set per level from the 450 negatives at a 5% target FPR: z > 0.891 (weak) and z > 1.202 (medium, strong). The selection rule, fixed in advance, was the highest mean calibration TPR among configurations within 2 points of baseline accuracy, with ties going to the smaller δ and then the higher τ. It selected **KGW δ = 2** and **entropy-aware KGW δ = 4, τ = q95**. Both same-δ partners (entropy-aware δ2 q95 and KGW δ4) were added as secondary conditions. The configuration was frozen at commit `1a6c18d` ([FREEZE_PROPOSAL.md](FREEZE_PROPOSAL.md)).

The calibration result was already recorded as a likely null before testing: every configuration's calibration TPR was 0.04–0.08, indistinguishable from the 5% FPR.

**Test experiment.** 150 test inputs × 3 levels × 3 seeds (101, 202, 303) × 5 conditions = 6,750 outputs, plus a second-key check: test inputs 10–15 of each family × 3 levels × the primary pair × seed 101 = 180 outputs under a second private key, with thresholds recalibrated for that key on the calibration negatives. Every run package was published with its manifest and verified by the receiver.

**Statistics.** TPR and actual FPR per method and level at the frozen thresholds; 95% percentile bootstrap intervals with 2,000 resamples of test inputs, moving all levels, methods and seeds of an input together. Correctness differences are paired on (sample, seed). Robustness rescoring uses `compact`, `indent2` and `sort_keys` reserializations with thresholds frozen, applied identically to marked and unmarked outputs.

## 5. Results

All numbers are on the 150 held-out test inputs at the frozen thresholds; brackets are 95% input-clustered bootstrap intervals. Full tables: [primary](results/test/primary/REPORT.md), [same δ = 2](results/test/same-delta-2/REPORT.md), [same δ = 4](results/test/same-delta-4/REPORT.md), [second key](results/test/second-key/detection/REPORT.md), [correctness and error analysis](results/test/correctness/REPORT.md), [headline summary](results/test/HEADLINES.md). Every one of the 6,930 outputs parsed as JSON and matched its schema, and none was truncated.

### 5.1 Constraint strength vs detection (RQ1)

Primary comparison: KGW δ = 2 against entropy-aware KGW δ = 4, τ = q95; 450 marked outputs per method and level, 450 negatives per level.

| Level | Threshold (z >) | KGW δ2 TPR | Entropy-aware δ4 TPR | No-watermark FPR |
| --- | ---: | --- | --- | --- |
| weak | 0.891 | 0.071 [0.033, 0.116] | 0.087 [0.047, 0.133] | 0.064 [0.029, 0.107] |
| medium | 1.202 | 0.038 [0.013, 0.069] | 0.044 [0.016, 0.080] | 0.027 [0.007, 0.053] |
| strong | 1.202 | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] | 0.042 [0.013, 0.076] |

![Constraint strength vs detection](results/test/primary/fig1_constraint_vs_detection.svg)

Every TPR interval overlaps its FPR interval. Mean z for marked text is 0.03–0.14 (0 is chance). The actual test FPRs (0.027–0.064) bracket the 5% target, so the thresholds transferred. Strong constraints remove what little signal there is: 88–93% of strong-level marked texts are identical to the unwatermarked text, and the two methods have exactly the baseline's flag rate. The same-δ comparisons agree: at δ = 2 entropy-aware KGW matches KGW, and at δ = 4 KGW reaches the highest TPR in the study (0.104 [0.062, 0.151], weak), still overlapping the FPR.

### 5.2 Detection vs correctness (RQ2)

| Condition | Weak | Medium | Strong |
| --- | --- | --- | --- |
| No watermark (accuracy) | 0.798 | 0.791 | 0.856 |
| KGW δ2, paired difference | −0.016 [−0.033, 0.002] | +0.002 [−0.016, 0.022] | −0.002 [−0.031, 0.029] |
| KGW δ4, paired difference | **−0.047 [−0.080, −0.013]** | +0.020 [−0.009, 0.051] | −0.031 [−0.069, 0.011] |
| Entropy-aware δ2 q95, paired difference | −0.007 [−0.027, 0.013] | +0.009 [−0.013, 0.033] | −0.004 [−0.033, 0.024] |
| Entropy-aware δ4 q95, paired difference | −0.013 [−0.044, 0.018] | +0.022 [−0.009, 0.056] | −0.007 [−0.040, 0.029] |

![Detection vs correctness](results/test/primary/fig2_detection_vs_correctness.svg)

Only KGW at δ = 4 under weak constraints loses accuracy with an interval that excludes zero. At the same δ, the entropy gate biases 4.7% of steps instead of 66% and keeps accuracy within 1.3 points of baseline, with a TPR that is statistically the same (0.087 vs 0.104). This is the trade-off the method is meant to buy, but it cannot be called a detection advantage, because neither method detects. Errors are dominated by multi-field business-value mistakes (`multiple_field_errors`) that the baseline makes too; per family, accuracy ranges from about 0.66 (`account_mixed`) to 0.97 (`shipment_items`).

### 5.3 Entropy and output length vs detection

| Level | Mean pre-bias entropy (nats/step) | Forced steps (one legal token) | Steps biased: KGW / entropy-aware δ4 | Marked text identical to baseline: KGW δ2 / δ4 / entropy-aware δ4 |
| --- | ---: | ---: | --- | --- |
| weak | 0.024 | 6.1% | 66% / 4.7% | 78% / 53% / 60% |
| medium | 0.023 | 6.4% | 66% / 4.4% | 74% / 50% / 54% |
| strong | 0.013 | 6.1% | 66% / 1.8% | 92% / 88% / 92% |

![Output length vs detection](results/test/primary/fig3_length_vs_detection.svg)

Outputs are short (median 35–36 text tokens; tertile edges 34 and 42). In the shortest tertile no output, marked or not, exceeds the threshold, because with about 30 scored pairs z moves in coarse steps. The middle and long tertiles show the same TPR ≈ FPR pattern. Per-output mean entropy correlates weakly and negatively with z (Spearman −0.29 for KGW, −0.23 for entropy-aware), so the higher-entropy outputs are not the detectable ones.

The table locates the bottleneck. Grammar rarely forces a token (about 6% of steps), but the model almost always puts nearly all its mass on one legal token. A bias of δ on the raw logit multiplies a green alternative's probability by e^(δ/T), about 12× at δ = 2 and 150× at δ = 4. That still leaves an alternative at 10⁻⁴ unlikely to be sampled. The generator's own trace confirms this: its green fraction is 0.247–0.258 for every marked condition, against γ = 0.25.

### 5.4 Reserialization (RQ3)

| Variant | Token change | KGW δ2 TPR / FPR | Entropy-aware δ4 TPR / FPR |
| --- | ---: | --- | --- |
| original | 0 | 0.050 / 0.044 | 0.058 / 0.044 |
| compact | 0 | 0.050 / 0.044 | 0.058 / 0.044 |
| indent2 | 33% | 0.106 / 0.102 | 0.101 / 0.102 |
| sort_keys | 34% | 0.070 / 0.062 | 0.076 / 0.062 |

(Means over levels; the per-level tables are in the primary report.)

![Reserialization](results/test/primary/fig4_reserialization.svg)

`compact` is a no-op, because generation is already compact. `indent2` and `sort_keys` change about a third of the tokens and raise the FPR above target (up to 0.176 for weak `indent2`): new whitespace and key-order pairs score as green by chance, while the thresholds stay frozen. With no evidence to begin with, there is nothing to lose; the main lesson for RQ3 is that a deployed detector must calibrate on the serialization it will receive, or its false-positive rate will drift.

### 5.5 Second key

On the 30-input second-key subset (seed 101, thresholds recalibrated for that key: z > 1.732 weak/medium, 1.890 strong), both methods have TPR 0.033 at every level, equal to the FPR. Accuracy matches the primary key's pattern (for example KGW 75/90 vs baseline 75/90 summed over levels). The null does not depend on the key.

### 5.6 Extensions (exploratory, after the freeze)

**Corpus-level capacity** ([data](results/extensions/corpus-capacity.json), `scripts/extension_pooled_detection.py`). All 6,750 test outputs together contain only 432 distinct token bigrams. Pooling every output of one condition, and counting each distinct bigram once as the detector does, gives z = 1.46 for KGW δ = 4 (1,350 outputs, 409 bigrams) and 1.29 for entropy-aware δ = 4, both below the 1.645 needed for one-sided p < 0.05. The watermark does leave a trace: KGW δ = 4 produces 38 bigrams the baseline never uses, 45% of them green against 25% by chance. There is too little distinct text for that trace to add up.

**Dose-response positive control** ([data](results/extensions/dose-response.json), `scripts/extension_dose_response.py`). On calibration inputs only (seed 101, 150 outputs per δ, frozen thresholds), KGW at δ = 0 / 2 / 4 / 8 / 16 gives TPR 0.047 / 0.047 / 0.060 / 0.073 / 0.213 and whole-record accuracy 0.787 / 0.793 / 0.747 / 0.527 / 0.253. The detector does respond once the bias overrides the model (mean z −0.14 → 0.68), but only after accuracy has collapsed. No δ in this range is both detectable and correct.

## 6. Discussion

**RQ1.** With γ = 0.25, δ ≤ 4 and 35-token JSON outputs, standard KGW leaves no detectable trace at any constraint level. Stronger constraints lower the measured entropy (0.024 → 0.013 nats per step) and make marked outputs more often identical to the baseline (≈ 75% → 92% at δ = 2), but the signal is already absent at the weak level, so the constraint gradient shows up in the mechanism columns rather than in TPR.

**RQ2.** The entropy gate does what it is designed to do on the correctness side: at δ = 4 it avoids KGW's significant 4.7-point accuracy loss under weak constraints while biasing 14× fewer steps. It does not buy detection, because there is none to buy. Following the pre-registered rule, we claim no detection advantage.

**RQ3.** Reserialization cannot remove evidence that is not there. It does show that frozen thresholds are not serialization-invariant: `indent2` nearly triples the FPR on weak outputs (0.064 → 0.176).

**Why the null is informative.** The bottleneck is the model's confidence, not the grammar mask and not the detector. The text-side detector and the generator's trace agree, and τ calibration showed that 95% of multi-choice steps have entropy below 0.086 nats. Following the scope's capacity argument, a watermark needs the model to be uncertain among acceptable outputs. Here even the "free" positions, such as which approved synonym to use, are nearly deterministic for a 3B instruction-tuned model at temperature 0.8. Detection would need far more tokens per decision, a much larger δ (at a correctness cost we expect to grow), higher temperature, or a detector that weights the few high-entropy steps [2].

**Failure cases.** (1) Strong constraints: about 90% of marked outputs are byte-identical to unmarked ones, which is the fixed-output boundary case in practice. (2) Short outputs: below about 34 tokens, the discrete z cannot exceed the threshold. (3) Reserialization with frozen thresholds inflates false positives. (4) Large δ without gating costs accuracy before it produces evidence.

## 7. Limitations

- One model (Qwen2.5-3B-Instruct) and one tokenizer; conclusions are about this controlled benchmark, not open-ended JSON or free-string fields.
- 150 test inputs; intervals are input-clustered and wide for per-family cells.
- One γ (0.25) and δ ≤ 4, chosen from a small pre-registered grid. A much larger δ would raise detection at a correctness cost we did not test on held-out data.
- The detector is the standard text-side z-test. A detector that uses entropy or model probabilities [2] could do better in this regime; that is out of the frozen scope.
- The second-key check covers 30 inputs at one seed and only tests obvious key dependence.
- A's and B's sign-off on the freeze was still pending when test generation started. The freeze values come mechanically from the pre-registered rules, and every calibration file is committed.

## 8. Reproducibility

Every run package (raw text, token IDs, per-step entropy, manifest with model, data, source and key fingerprints) is in `runs/`. Calibration and test splits are in `data/generation-splits/`. Scores, thresholds and selection are in `docs/handoffs/freeze/` and `docs/results/`. The analysis reruns offline with the tokenizer only:

```bash
PYTHONPATH=src .venv/bin/python scripts/run_test_analysis.py --results docs/results/test --out docs/results/test \
    --second-key-thresholds docs/results/test/thresholds-secondkey.json
```

## References

1. Kirchenbauer et al. A Watermark for Large Language Models. ICML 2023. https://arxiv.org/abs/2301.10226
2. Huang et al. Low-Entropy Watermark Detection via Bayes' Rule Derived Detector. ACL Findings 2025. https://aclanthology.org/2025.findings-acl.739/
3. Jin et al. Grammar-Guided Code Watermarking with Green Temperature. 2026 preprint. https://arxiv.org/abs/2610.05323
