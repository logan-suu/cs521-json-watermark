# Development handoff: three synonym constraints and three generation methods

Original direction: A, Weipeng Su (`logan-suu`) → B, Haiyue Liu ([Heyweol](https://github.com/Heyweol)). **Status: accepted by B.** All 90 outputs were generated and automatically verified; B then independently verified and accepted all three batches in the [Issue #1 acceptance reply](https://github.com/logan-suu/cs521-json-watermark/issues/1#issuecomment-6480028789). The merged audit implementation is recorded at commit `c3ee66888e90c46787b4576cc83a369e7f521d6a`. The issue remaining open does not mean acceptance is pending.

Current ownership: A maintains generation and has completed the first input-label ablation; B owns formal data and scoring; C, Vaibhav Mattoo, owns the planned text-based detector, calibration, detection statistics, and reserialization robustness tests. The formal detector and calibration remain unimplemented.

**Follow-up:** A has completed the [fresh 60-output input-label ablation](label-removal-v1.md). Its semantic/evaluation acceptance is pending and separate from B's accepted 90-output delivery below.

## Delivered material

- [Development data](../../data/development-v1/README.md): 10 independent inputs, one schema family, and three constraint levels with 1/4/8 approved expressions per meaning, for 30 pairs. `input_id` joins the three versions of a task; all are marked development.
- Three batches of 30 raw records: [unwatermarked](../../runs/development-no-watermark-v03-seed42/), [standard KGW](../../runs/development-kgw-v03-seed42/), and [entropy-aware KGW](../../runs/development-entropy-kgw-v03-tau010-seed42/). Earlier pilots remain unchanged.
- [Implementation and complete run instructions](../DEVELOPMENT.md), [semantic-scoring tests](../../tests/test_handoff_development.py), [comparison script](../../scripts/inspect_development.py), and [machine-readable comparison](development-v1.comparison.json).

Shared settings: pinned Qwen2.5-1.5B-Instruct revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, seed 42, and temperature 0.8. Watermarked methods share gamma=0.25, delta=2.0, and the same public experimental key. Entropy-aware gating fixes tau=0.1 nats for this development experiment; it has not been calibrated.

## Results and interpretation

Every method has 10 outputs per constraint level. JSON validity, schema validity, semantic correctness, and canonical-expression exact matching were all 10/10 per condition, or 90/90 across the three batches. The comparison replayed grammar/support-set checks for 2,106 generation steps and verified that all output tokens decode to the saved text.

| Constraint | Candidates per meaning | Mean pre-bias entropy, nats/token | Entropy-aware gate-open fraction |
| --- | --- | --- | --- |
| strong | 1 | 0.01152 | 0.45% |
| medium | 4 | 0.01493 | 3.18% |
| weak | 8 | 0.01797 | 7.69% |

Entropy and gate fractions are first computed per output, excluding EOS, then averaged over the 10 outputs in each condition. The gate condition is H > tau. An open gate does not guarantee that green candidates exist and is not a measure of watermark capacity. Pre-bias entropies are identical across the three methods in this experiment because the underlying distributions and generation paths coincide.

**For a given input and constraint, all three methods produced identical final text.** The model always chose the canonical label rather than another legal synonym. The mean retokenized green-bigram fraction was 0.17405 for every method/constraint, so no detection-score difference was observed.

More candidates increased measured entropy in this experiment, but its absolute value remained low. The current data and fixed parameters did not produce a visible text-watermark difference. This does not establish failure for other tasks or parameters, or superiority of entropy-aware KGW over standard KGW. It provides no TPR/FPR estimates. More candidates cannot be treated directly as greater embedding capacity.

All outputs tokenize differently when retokenized than during generation. C's final-text evaluation must use a consistent retokenization procedure rather than treating the generation-token logs as the received text's token sequence.

## Independent acceptance and scorer audit

B independently verified all three 30-record batches and explicitly accepted them. B also contributed data-design checks, boundary cases, paired-output analysis, and an exhaustive scorer audit with **345,600 candidate-output evaluations on the development cases and no discrepancies**. This count is not the number of distinct outputs legal under every schema: it includes candidate combinations that fail the corresponding constraint level.

The audit suggests that explicitly providing canonical labels in the inputs may encourage near-deterministic copying. This remains a hypothesis to test with an ablation, not an established cause. At the relevant expression-choice steps under the medium and weak constraints, the current entropy-aware gate opened only 4/24 times. The next stage should test label removal, revise the formal data as needed, inspect measured entropy, and recalibrate tau before freezing formal settings.

Audit code: [data/scorer audit and paired-output analysis](../../scripts/audit_development_data.py). The acceptance reply links B's independent reports and explains the findings.

## Reproduce receiver verification

Prepare the [lightweight environment](../HANDOFF_WORKFLOW.md) and run all three commands from the repository root; no model or GPU is required:

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-kgw-v03-seed42
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-entropy-kgw-v03-tau010-seed42
```

All three should return PASS. Each `reports/<run_id>/REPORT.md` should show 30 semantically correct outputs. Verification recomputes semantic results from the raw JSON and synonym groups and checks watermark colors, gating, and summaries.

Reproduce the comparison with the generation environment's tokenizer/LMFE dependencies, without loading model weights:

```bash
PYTHONPATH=src .venv/bin/python scripts/inspect_development.py
```

The output `reports/development-v1-comparison.json` should match the attached JSON. Actual generation used MPS BF16; the timings do not support method-overhead claims.

## Next handoffs

1. **A → B and C:** run the small label-removal ablation and provide raw outputs, configurations, entropy logs, and a paired comparison.
2. **B → A and C:** review synonym equivalence and scoring, revise formal inputs/schemas, and deliver the agreed calibration/test split. Wrong business fields or an expression from the wrong category must remain incorrect.
3. **A → C:** provide the shared watermark/tokenizer contract and development outputs. C implements and tests text-based detection and reports token-boundary diagnostics.
4. **C → A and B:** return calibration results and proposed parameters using calibration data only. Freeze the formal data, split, statistical rules, and settings together before scaling generation.

These 10 inputs are development-only. B's completed acceptance and scorer audit do not imply that formal data, detection thresholds, or final evaluation are complete.
