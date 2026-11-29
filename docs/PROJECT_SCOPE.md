# Statistical Watermarking in JSON-Constrained Generation

CS521 Trustworthy AI Systems — Course Project Scope

The [original scope document](https://docs.google.com/document/d/1e4QaFRrZUhxy1eXmLjob3UcY-0oss8w9QlDTrXnkP30) records the earlier two-person design. The [current English team guide](https://docs.google.com/document/d/1bdZ6UaIWbAEgOqs7ezmQIMLCP_1creqb6HwpGRzAb-Y) describes the three-person division of work. This file is the repository scope reference, updated on 2026-11-10; the Google Docs and repository do not synchronize automatically. Update the relevant documents together when the agreed scope changes.

This is a controlled experimental project on the relationship between JSON generation constraints and statistical watermark detection, including a simple entropy-aware KGW variant. The core contribution is a reproducible evaluation and an explanation of failure conditions. Completion does not require model training, a complex theorem, or outperforming the baseline.

## 1. Goals and research questions

While preserving JSON schema compliance and correct task answers, measure how constraint strength affects watermark detection, and test whether deciding when to inject a watermark from the remaining token choices improves the tradeoff between detection and task correctness.

- **RQ1:** Across weak, medium, and strong constraints on the same task, how do standard KGW detection, task correctness, and grammar-conditioned entropy change?
- **RQ2:** Does entropy-aware injection reduce correctness loss relative to standard KGW? At comparable correctness, how does detection compare?
- **RQ3:** How much watermark evidence survives a change in JSON representation that preserves its data?

Detection is limited to the presence of a watermark associated with a known key. The results must not be interpreted as general human-versus-AI text classification.

## 2. Required scope

Complete the core pipeline, scoring, and statistical checks before starting extensions.

| Component | Required scope |
| --- | --- |
| Model | One open-weight model with access to logits and constrained decoding; begin in the 1B–3B range. The current development model is Qwen2.5-1.5B-Instruct. |
| Tasks and data | Five schema families; approximately 200 independent inputs with automatically checkable reference answers. |
| Constraint versions | Weak, medium, and strong versions of each input: approximately 600 prompt–schema pairs. |
| Methods | No watermark, standard KGW, and entropy-aware KGW, with shared grammar constraints and base decoding settings. |
| Repeats and keys | Three sampling seeds for the main experiment, one fixed primary key, and a small check with a second key. |
| Generation budget | Approximately 5,400 main-experiment generations, plus limited calibration and second-key runs; measure throughput before scaling. |
| Evaluation focus | Detection at a target false-positive rate, semantic correctness, entropy and length analysis, and reserialization robustness. |

## 3. Tasks, schemas, and constraint design

Use two controlled task types with programmatically generated inputs and checkable answers: field extraction from short records, and classification using explicit rules. The five schema families cover flat objects, nested objects, arrays of objects, mixed-type fields, and multiple enumeration fields. Generate approximately 40 independent inputs per family, for a total of 200.

Provide three constraint versions of each input while preserving the business fields, correct answer, and semantic content as closely as possible. Primarily vary the number of approved expressions in explanation or expression fields. Weak constraints may allow 8–16 expressions per meaning, medium constraints approximately four, and strong constraints one. The current development dataset uses 8/4/1. Candidate expressions must cover every semantic class: the schema must not use the correct answer for an individual example to exclude incorrect classes.

The number of legal candidates and the measured entropy need not move together. Weak, medium, and strong are design labels; analyze the actual grammar-conditioned probability distribution. Keep key order and compact serialization fixed in the core experiment so whitespace and arbitrary key ordering do not become the primary watermark carriers.

This controlled design enables precise scoring and interpretation. Conclusions apply to the structured tasks tested. Free-string fields and real operational data are extensions, not required deliverables.

Include a small boundary check in which the input, correct content, and serialization are fixed and only one output string is permitted. Under those conditions, a watermark cannot be embedded by changing the string while preserving all conditions. Treat this as a boundary example, not a universal capacity theorem.

## 4. Methods and implementation boundaries

**No watermark:** Use the same model, prompt, grammar decoder, and sampling settings, with watermark bias disabled. This supplies the task-correctness baseline and negative examples for detector calibration and evaluation.

**Standard KGW:** Apply a key-driven green-list probability bias while keeping the grammar mask active. In the current implementation, the key partitions the full vocabulary and the bias can affect only grammar-legal candidates; it must never restore an illegal token. See [KGW implementation details](KGW.md) and reference [1].

**Entropy-aware KGW:** After grammar masking and before watermark bias, compute entropy H from the normalized token distribution under the fixed base decoding settings. Apply the same KGW bias δ only when H exceeds threshold τ. Keep key derivation, green-list fraction, and other settings shared with standard KGW.

Use a fixed KGW detector that does not require model probabilities, with the full output text and a consistent repeated-context policy. Entropy is used during generation and for analysis; an entropy-weighted detector is outside the core scope. Calibrate the detection thresholds for the two watermarked methods separately so their actual false-positive rates can be compared.

Choose settings only on calibration data from a small, predefined set of δ values. For the entropy-aware method, also choose τ from two predefined entropy quantiles. Retain a direct comparison at the same δ, and report the detection–correctness tradeoff. Claim a detection advantage only when correctness is comparable. Freeze all selected settings before testing; do not repeatedly tune them against test outcomes.

## 5. Experiment size and evaluation rules

**Data split:** Allocate approximately 10 inputs per schema family to tuning and threshold calibration, and 30 to final testing: 50 calibration inputs and 150 held-out test inputs. All constraint versions and repetitions of an input must stay in the same split. Schema templates may be reused across splits; the core experiment does not claim generalization to unseen schema families.

Use three predefined sampling seeds and one fixed watermark key with paired settings across methods. The main experiment is approximately:

**1 model × 200 inputs × 3 constraint levels × 3 methods × 3 seeds = 5,400 generations**, including 4,050 final-test generations. Keep additional tuning to approximately 1,000 generations or fewer.

Use a second key on approximately 30 predefined test inputs to check the main trends once. Reuse scorable no-watermark outputs and generate only the two watermarked methods, for approximately 180 additional generations. This checks obvious dependence on one key; it does not establish performance for all keys.

- **Primary: TPR at a target FPR of 5%.** Select thresholds on calibration data and report both actual TPR and actual FPR on test data. Calibrate separately for each model, constraint level, and detection scheme, and report confidence intervals. A 1% FPR target is an extension requiring enough independent negative examples.
- **Primary: semantic correctness.** Parse and check business fields; report field accuracy and whole-record accuracy. Controlled explanation fields must also match the correct class, entities, and facts. Invalid or truncated outputs count as task failures and must not be removed from accuracy statistics.
- **Explanatory: grammar-conditioned entropy.** Record average entropy after grammar constraints and before watermark bias, together with the fraction of low-entropy or forced positions. Use entropy as an explanatory variable, not as a direct measure of embeddable capacity.
- **Supporting:** JSON parse rate, schema compliance, output token count, watermark activation fraction, and generation latency relative to no watermark. Measure latency on the same hardware and batch settings, excluding model loading and initial warm-up.

Fix temperature, sampling truncation, maximum length, and grammar implementation. Report the actual length distribution and recheck key trends within comparable length ranges. Analyze models separately; token counts from different tokenizers are not directly equivalent.

Use independent inputs as the resampling units for paired bootstrap confidence intervals, carrying all constraint levels, methods, and seeds for each sampled input together. Repeated generations do not create additional independent tasks. Report per-family results as well as overall averages so localized failures remain visible.

## 6. Required robustness tests

Apply each data-preserving transformation separately to successfully parsed JSON:

- Remove optional whitespace and serialize as compact JSON.
- Serialize with a consistent alternative indentation format.
- Sort object keys where application semantics permit, preserving array order, values, and types.

Verify parsed-data equivalence before scoring. In the primary analysis, freeze the original detector and thresholds, transform both watermarked and no-watermark outputs identically, and report TPR/FPR again, along with the token-change fraction. Retain the parse-failure rate separately; robustness on successful parses does not describe all generated outputs. Recovery experiments with recalibration are optional and must be reported separately.

## 7. Deliverables and completion criteria

- A reproducible pipeline for data and reference generation, all three methods, constrained decoding, detection, automatic scoring, serialization transformations, and result aggregation. Record model/tokenizer revisions, parameters, key configuration, and seeds.
- A small task/schema benchmark that distinguishes templates, independent inputs, constraint versions, and repeated generations, retaining the calibration/test split.
- Four main result groups: constraint strength versus detection; detection versus correctness; entropy/output length versus detection; and detection before and after reserialization. Include actual false-positive rates and uncertainty.
- A course report and presentation explaining related work, experimental design, implementation assumptions, findings, failure cases, and limits.

The project is complete when controlled comparisons can answer the three research questions and the results are reproducible. Failure of entropy-aware KGW to outperform the baseline is a valid outcome. Do not increase TPR by relaxing correctness requirements, concealing false positives, or reporting only favorable settings.

## 8. Current progress and remaining sequence

### Verified development work

A has implemented the generation pipeline, all three methods, constrained decoding, and token/entropy logs. The current development experiment contains 10 independent inputs, one schema family, three constraint versions, three methods, and one seed: 90 outputs. All 90 passed JSON, schema, and semantic checks.

B independently accepted the development delivery in [Issue #1](https://github.com/logan-suu/cs521-json-watermark/issues/1#issuecomment-6480028789), and the audit code was merged at `c3ee66888e90c46787b4576cc83a369e7f521d6a`. The Issue remains open, but that administrative state does not negate the explicit acceptance. The audit found no scoring discrepancies across 345,600 candidate-output evaluations on the development cases; these are evaluations, not 345,600 distinct schema-legal outputs.

For a given input and constraint level, all three methods produced the same text. The model always selected the canonical expression. No detection advantage or formal TPR/FPR result has been demonstrated. The audit's input-copying hypothesis motivated the matched ablation below; copying is not established as the sole mechanism. The entropy threshold τ=0.1 nats is a development setting, not a calibrated formal setting.

The five-family formal dataset, final detector, calibration settings, and formal evaluation remain to be completed. See the [development handoff](handoffs/development-v1.md) for raw run references and limitations.

On November 10, A completed a separate [60-output input-label ablation](handoffs/label-removal-v1.md): the explicit-label arm was correct in 30/30 cases, versus 20/30 without the label, with four correct alternative expressions under weak constraints. Mean pre-bias entropy increased. These are exploratory, unwatermarked results awaiting B's semantic review and C's evaluation; no detection advantage is established. The core scope and formal split remain unchanged.

### Remaining implementation stages

1. **Ablation review and data revision:** B reviews the completed input-label comparison, class balance, synonyms, references, and scoring. A prepares any agreed follow-up data version or runs. C starts the detector against the existing outputs and analyzes text-side tokenization and scores.
2. **Freeze the design:** B completes the five families and approximately 200 inputs, with grouped splits. A checks constrained generation on a small batch. C defines detector and statistical rules; A and C select generation settings using calibration data only. All three freeze data, parameters, thresholds, and analysis rules before test generation.
3. **Evaluate:** A runs the frozen main experiment and second-key subset. B checks task correctness, references, and error categories. C checks coverage, computes detection statistics and confidence intervals, and runs reserialization tests. Together, check length confounding, false positives, missing runs, and duplicates.
4. **Explain and deliver:** Complete tradeoff plots, failure analysis, cross-reproduction, the report, and the presentation. Prioritize the required deliverables before extensions.

If initial throughput shows that resources are insufficient, agree to reduce the benchmark to 100 independent inputs and lock the revised split before inspecting formal test outcomes. Report the resulting wider uncertainty honestly.

Optional extensions, in order: reproduce main findings on a second small model; test real free-string tasks; add enough negative examples to study 1% FPR; only then consider larger models or additional watermark algorithms. A 7B model, 300–500 independent schemas, training/fine-tuning, a universal grammar-capacity theorem, and comprehensive attack evaluation are not required.

## 9. Three-person ownership and collaboration

Each module has one accountable owner, with implementation, verification, and writing responsibilities. The experiment size is unchanged by the addition of a third member.

| Member | Primary responsibility | Required outputs |
| --- | --- | --- |
| **A — Weipeng Su (`logan-suu`)** | Generation and watermark implementation; label-removal ablation; formal generation and run provenance | Reproducible generation commands, immutable outputs and manifests, token/entropy logs, latency records, and methods/implementation writing |
| **B — Haiyue Liu (`Heyweol`)** | Formal inputs, schemas, references, split design, scoring rules, and task-correctness analysis | Five-family benchmark, calibration/test split, scoring tests, correctness/error analysis, and data/experimental-design writing |
| **C — Vaibhav Mattoo (GitHub handle to be confirmed)** | Text-based detector, calibration analysis, detection statistics, reserialization robustness, and main plots | Detector and tests, frozen calibration results, actual TPR/FPR and confidence intervals, robustness checks, reproducible figures, and detection/results writing |

### 9.1 Shared interfaces

- **Data interface:** B provides stable input/sample identifiers, family, input, schema, references, approved expressions, and split. A checks grammar executability; C checks grouping and split metadata. Every constraint version and seed of an input stays together.
- **Generation interface:** A publishes raw output text and enough provenance for offline scoring: sample/input IDs, family, constraint level, method, seed, key identifier, model/tokenizer revision, raw output, generated token sequence, entropy summaries, latency, status, and configuration/run IDs. Preserve failures.
- **Detection interface:** A and C share key derivation, green-list generation, and tokenizer settings, verified on fixed examples. C consistently retokenizes the final received text for text-side detection. Generated token traces are diagnostic evidence, not a replacement for received-text tokenization. The detector does not silently use entropy logs or references unavailable under the agreed detection scheme.
- **Evaluation interface:** B supplies per-record correctness and error categories. C joins them to detection scores by stable IDs, documents denominators and exclusions, and publishes reproducible tables and figures. A checks that runs match the frozen generation plan.

C can begin with the existing 90 development outputs and fixed token examples; there is no need to wait for formal data or new GPU runs. B can develop data/scoring checks using hand-constructed valid and invalid outputs. Where generation hardware is shared, A manages the generation queue; machine waiting time is not personal contribution.

### 9.2 Handoff directions

The main delivery chain is **B → A → C**, with direct B–C coordination and feedback in all directions.

| Direction | Delivery |
| --- | --- |
| B → A | Versioned inputs, schemas, references, scoring rules, and grouped splits |
| A → B | Ablation/generated outputs, failures, completeness records, and grammar feasibility feedback |
| A → C | Raw text, manifests, tokenizer/key protocol, traces, calibration runs, and formal outputs |
| C → A | Calibrated settings, detector diagnostics, and a specific list of required reruns |
| B → C | Input groups, split labels, scoring program, per-record correctness, and error categories |
| C → B | Detection scores, false positives/negatives, robustness results, and analysis for joint interpretation |

Use [the handoff workflow](HANDOFF_WORKFLOW.md) for a delivery's version, files, commands, expected outcomes, and explicit receiver decision. Each task starts on a short-lived `a/<task>`, `b/<task>`, or `c/<task>` branch. Pull requests merge code or documents; handoff Issues track the receiver's acceptance and must not be closed automatically by a PR.

### 9.3 Milestones and acceptance

1. **C onboarding and interface agreement:** C independently verifies the existing three development runs and delivers a detector prototype with tests. A answers generation/protocol questions; B explains accepted data/scoring findings. Initial scores are development diagnostics, not formal TPR/FPR claims.
2. **Formal data and calibration freeze:** B delivers the benchmark and split; A completes the small-batch check and calibration generation; C completes detector validation and calibration analysis. All three record the frozen settings before formal test generation.
3. **Experiment and analysis:** A publishes complete formal records; B returns task-correctness results; C returns detection, uncertainty, robustness, and plots. Independently check pairing, coverage, and failure handling.
4. **Cross-reproduction and submission:** B reproduces a small generation batch, A reproduces an evaluation or main figure, and C reproduces the relevant data/scoring checks. Each member writes and presents their module, reviews the whole report, and can explain the main findings.

Hold a short joint acceptance at each milestone and synchronize progress/blockers every 2–3 days. Any resource-driven reduction follows Section 8. Changes motivated by test outcomes require a clearly redefined experiment; no member may selectively rerun favorable conditions.

### 9.4 Contribution balance

Balance the full project's cumulative accepted work, including A's completed generation work and B's completed independent audit. C therefore takes a larger share of the remaining core work. Estimate effort and complexity together, review actual deliveries weekly, and redistribute if a module proves substantially harder than expected. Do not equate assigned tasks, commit counts, machine runtime, or unverified claims with completed contribution.

A leads methods, implementation, run cost, and generation reproducibility writing; B leads data, design, scoring, and correctness; C leads detection, calibration, statistics, robustness, and result figures. Motivation, related work, discussion, limitations, and conclusions are shared. Maintain brief records of owners, deliverables, status, acceptance, and dependencies for coordination and the course contribution statement.

## 10. Related work and contribution positioning

Position the project as reproduction, systematic evaluation, and a lightweight method adaptation for controlled JSON outputs. Low-entropy detection and grammar-aware watermark injection have prior work; adding an entropy threshold alone must not be described as the first introduction of that idea. [2][3]

- [[1] Kirchenbauer et al. — A Watermark for Large Language Models (KGW; ICML 2023)](https://arxiv.org/abs/2301.10226)
- [[2] Huang et al. — Low-Entropy Watermark Detection via Bayes’ Rule Derived Detector (ACL Findings 2025)](https://aclanthology.org/2025.findings-acl.739/)
- [[3] Jin et al. — Grammar-Guided Code Watermarking with Green Temperature (2026 preprint)](https://arxiv.org/abs/2610.05323)
