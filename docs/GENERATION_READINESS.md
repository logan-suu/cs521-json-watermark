# Generation queue and compute budget

A can start the family smoke test when B supplies one calibration input with three constraint variants. C can test the text interface immediately using the example below. The [generation methods draft](GENERATION_METHODS.md) is ready to use in the report.

## Run order

| When | A runs | Output |
| --- | --- | --- |
| First calibration family available | One example from each available family, three levels, one seed, no watermark | Up to 15 development smoke outputs. Inspect raw text, stop reason, validity, correctness and output length before scaling. |
| Calibration inputs, base decoding settings and seeds agreed | 50 inputs × 3 levels × 3 seeds, no watermark | 450 negative examples to B and C. The detector, watermark key, bias and entropy threshold can arrive later. |
| C supplies candidate settings and key | KGW and entropy-aware KGW on calibration inputs as requested | Reuse the matching baseline. The complete three-method calibration matrix has 1,350 outputs for one configuration per method. Additional candidates add work. |
| Test data, scoring rules and settings frozen | 150 held-out inputs × 3 levels × 3 methods × 3 seeds | 4,050 raw test outputs to B and C. Reserve the separately planned second-key subset for the agreed settings. |

## Prepare a queue

For new smoke, calibration and test runs, use a clean producer checkout that includes the [boolean enum decoder fix](https://github.com/logan-suu/cs521-json-watermark/pull/12). From the repository root, `git merge-base --is-ancestor 878325ac950e602c1cf6ac21768d35081f97acbd HEAD` exits successfully when the fix is present. The generator records the actual checkout SHA as `source_commit` in each run manifest. Use that SHA when handing off results.

Use the existing generation environment. The planner accepts the project's samples.jsonl and schemas/ layout. Pass one combined directory or repeat --data-dir for separate packages. Each sample carries sample_id, input_id, split (calibration or test), constraint_level, schema_family, reference and input_text. Use schema_id when a family has multiple schemas. The split check groups variants by input_id. Formal test planning requires both split memberships so overlap can be checked. Use calibration data alone for early work.

The paths below are examples. Seed 42 is the existing development seed for the smoke test. S1, S2 and S3 are shell variables for the team's three formal seeds. Run in a shell with PYTHONPATH=src. All queue commands assume the repository root.

```bash
export PYTHONPATH=src
.venv/bin/python scripts/plan_generation.py
.venv/bin/python scripts/plan_generation.py --data-dir data/formal-v1 --smoke --seeds 42
.venv/bin/python scripts/plan_generation.py --data-dir data/formal-v1 --seeds "$S1" "$S2" "$S3"
```

The first command reproduces the budget. The other commands validate the input data, stage a content-addressed split under data/generation-splits/, and print one generation command per batch. Run the printed commands sequentially on the same device. Each command supplies the exact sample limit, model revision and output path. Smoke outputs have separate IDs. Existing identical split snapshots are reusable. Keep the staged data path with the run so receiver verification can resolve it.

### Single-seed calibration checklist (proposal in [#18](https://github.com/logan-suu/cs521-json-watermark/pull/18))

Each batch below uses the same 50 calibration inputs at all three constraint levels. These commands print the queue. Run the printed generation commands only after the team agrees on the data and settings and A checks the five-family smoke outputs.

| Batch | Seeds | δ | τ | Outputs |
| --- | --- | --- | --- | ---: |
| No-watermark baseline | 101, 202, 303 | — | — | 450 |
| KGW | 101 | 2, 4 | — | 300 |
| Entropy-aware KGW | 101 | 2, 4 | q50 and q75 at each δ | 600 |

1. **A prepares the baseline.** Run from the repository root in Bash. Keep the seed-101 baseline for paired comparisons and share its traces with C. All three seeds provide calibration negatives.

   ```bash
   export PYTHONPATH=src
   planner=(.venv/bin/python scripts/plan_generation.py --data-dir data/formal-v1)
   "${planner[@]}" --method no_watermark --seeds 101 202 303
   ```

2. **C returns two numeric thresholds.** Compute q50 and q75 from pre-bias entropy over seed-101 unwatermarked calibration steps with more than one legal token. Set `TAU_Q50` and `TAU_Q75` to those values. Use the SHA-256 identifier of the agreed primary key for `KEY_ID`. Supply the private `WATERMARK_KEY` only in the generation environment.

3. **A prepares the candidate queue.** Continue in the same Bash session. Both methods use γ = 0.25. KGW can be prepared before the quantiles arrive. When both quantiles represent the same numeric threshold, list it once in `taus` and record the tie.

   ```bash
   candidate=("${planner[@]}" --calibration-candidate --seeds 101 --gamma 0.25 --key-id "${KEY_ID:?set the agreed key ID}")
   for delta in 2 4; do
     "${candidate[@]}" --method kgw --delta "$delta" || break
   done

   taus=("${TAU_Q50:?set q50}" "${TAU_Q75:?set q75}")
   for delta in 2 4; do
     for tau in "${taus[@]}"; do
       "${candidate[@]}" --method entropy_kgw --entropy-delta "$delta" --tau "$tau" || break 2
     done
   done
   ```

4. **Check coverage and hand off.** With distinct thresholds, expect three baseline batches plus six candidate batches, each with 150 records (1,350 total). A shares verified run IDs with B for correctness and C for detection. Compare candidates with the seed-101 baseline on matching sample IDs and retain a same-δ comparison between methods. Keep held-out generation pending until the joint freeze.

### Frozen test queue

Set WATERMARK_KEY in the execution environment and supply its agreed SHA-256 identifier in KEY_ID. The command checks the identifier before invoking a watermarked batch. Temperature 0.8, maximum 128 tokens and MPS are development defaults. Supply --temperature, --max-new-tokens and --device if agreed settings differ. The planner uses the pinned development model revision.

```bash
.venv/bin/python scripts/plan_generation.py --data-dir data/formal-v1 \
  --phase test --method all --seeds "$S1" "$S2" "$S3" --gamma "$GAMMA" \
  --delta "$KGW_DELTA" --entropy-delta "$ENTROPY_DELTA" --tau "$TAU" --key-id "$KEY_ID"
```

Rerun the planner with the same inputs to inspect recorded versus expected counts, failure statuses and semantic failures. Invalid or duplicate IDs stop the check. The generator resumes missing records and preserves previously recorded failures. Use one process per output directory and the same producer checkout across a resumed run. Publish the exact staged inputs, raw records, manifests and hashes with the producer SHA. Use the publisher once per completed batch. Keep the default development purpose for smoke runs and use --purpose calibration or --purpose test for formal deliveries. For a marked run add --watermark-key "$WATERMARK_KEY".

```bash
.venv/bin/python scripts/publish_run.py --source "outputs/$RUN_ID" --run-id "$RUN_ID" --purpose calibration
.venv/bin/python -m json_watermark_pilot verify --run "runs/$RUN_ID"
```

## Compute budget

The accepted 90-output development batch used Qwen2.5-1.5B-Instruct, MPS/BF16, one seed, one order family and batch size one. Mean measured generation time was 2.114 seconds/output without a watermark, 2.034 for KGW and 2.014 for entropy-aware KGW. The baseline batch of 450 would take about 16 minutes at the observed rate. The complete 1,350 calibration and 4,050 test outputs project to 0.77 and 2.31 hours of decoding respectively, about 3.08 hours total. The formal families may have longer prompts or outputs. Measure launch-to-finish time in the family smoke run and first full batch before booking the remaining compute. These estimates exclude startup, warmup, verification, extra calibration candidates and the second key. Method timing differences in sequential development runs do not estimate watermark overhead.

## C can check the interface now

Use row dev-order-01-strong from the [development KGW package](../runs/development-kgw-v03-seed42/results.jsonl). Use the tokenizer revision and watermark descriptor in its manifest, the public development key in [KGW.md](KGW.md), and tokenize output_text with add_special_tokens=False.

```json
{"order_id":"D100","status":"pending","quantity":1,"status_text":"pending"}
```

Expected text token IDs are [4913, 1358, 842, 3252, 35, 16, 15, 15, 2198, 2829, 3252, 28210, 2198, 13523, 788, 16, 1335, 2829, 4326, 3252, 28210, 9207]. Scoring distinct adjacent token pairs with the shared key gives 5 green out of 20. Applying the same counting routine to the stored generation token IDs gives 6 out of 20. This example catches accidental use of generation traces during text scoring. It requires no calibrated threshold.
