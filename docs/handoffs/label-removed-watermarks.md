# Watermark comparison on label-removed order inputs

**Development result.** Standard KGW and entropy-aware KGW produced identical text and generated token IDs on all 30 paired conditions. Each changed 12 texts relative to the unwatermarked baseline. Eight incorrect records became correct, two correct records became incorrect, and two changed only the expression of a correct answer. Each method therefore scored 26/30 for whole-record correctness, compared with 20/30 for the baseline. All 90 outputs completed and passed JSON and schema checks.

| Constraint | Baseline correct | KGW correct | Entropy-aware correct | Texts changed per marked method | Wrong → correct | Correct → wrong | Correct rewordings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strong | 5/10 | 10/10 | 10/10 | 5 | 5 | 0 | 0 |
| Medium | 6/10 | 8/10 | 8/10 | 2 | 2 | 0 | 0 |
| Weak | 9/10 | 8/10 | 8/10 | 5 | 1 | 2 | 2 |
| All | 20/30 | 26/30 | 26/30 | 12 | 8 | 2 | 2 |

For example, both methods changed dev-order-01-strong from shipped to its reference status pending. For dev-order-03-weak both changed the correct status shipped to paid. On dev-order-02-weak they kept the status paid and changed its correct expression from fully_paid to paid. All changed values were in status or status_text.

## Where the gate opened

Across 668 output tokens (EOS excluded) standard KGW allowed bias at all 668 positions. Both green and red legal candidates existed at 387 of those positions. The entropy-aware gate opened at 62/668 and a bias could change relative probabilities at 57/668. At the first differing token from the baseline in each of the 12 changed texts, the entropy-aware gate was open and both candidate colors were available. In six of these records the later status_text value also changed even though the gate was closed throughout that value. The model was already conditioning on a different prefix. This distinction matters when interpreting field-level differences.

## Matched design

We reused the 30 published label-removed baseline records and generated 30 records for each watermarked method. All runs used the same generator commit 39832267ff3928fcaa132842b093b30a19b89fb1. We verified the complete ordered sample list, source/data/schema fingerprints, model and tokenizer revision, runtime metadata and byte-identical environment snapshots. The only configuration differences were the method and its watermark settings. All runs used MPS/BF16, temperature 0.8 and seed 42. Both marked methods used the same public key, green fraction 0.25 and raw-logit bias 2.0. The entropy-aware gate threshold was 0.1 nats.

This is one development family, ten independent inputs, three correlated constraint variants, one seed and one key. The status names remain visible in the schemas. The higher observed correctness depends on this sample and key. Here a detector using the same text, key and scoring rule will give both marked methods identical paired raw scores. Formal TPR/FPR, general correctness effects and calibrated parameter selection require separate evidence.

## Reproduce and reuse

C can join the three [baseline](../../runs/label-removal-v1-label-removed-no-watermark-v03-seed42/), [KGW](../../runs/label-removed-kgw-v03-seed42/) and [entropy-aware KGW](../../runs/label-removed-entropy-kgw-v03-seed42/) results.jsonl files by sample_id. Score output_text after consistent retokenization. Use the pinned tokenizer in the manifests and the public development key in [KGW.md](../KGW.md). B can audit raw texts, whole-record scores and the original reference in [the input package](../../data/label-removal-v1/label_removed/). Receiver acceptance is pending.

The [60-row CSV](label-removed-watermarks.csv) contains raw text for each pair, the semantic transition, changed fields, the first differing generated token position (1-based) and the marked trace at that step. For each changed value, the final diagnostic counts gate-open / effective-bias / total overlapping token steps, measured on the marked output. Effective means that both legal green and red candidates existed under a positive bias and an open gate. A step may be a tokenization choice within a field. These counts describe where a bias could act and cannot attribute each later field change to a single token.

From the delivery branch, run the comparison with the repository's lightweight review environment. The command verifies all three published packages and recomputes whole-record scores. Its model-free output leaves the tokenizer-based field-count column empty. To reproduce the entire CSV, use the generation environment and the previously cached tokenizer. Model weights are unnecessary for these two commands.

```bash
export PYTHONPATH=src
.venv-review/bin/python scripts/inspect_label_removed_watermarks.py > /tmp/marked-pairs.csv
.venv/bin/python scripts/inspect_label_removed_watermarks.py --with-tokenizer > /tmp/marked-pairs-full.csv
diff docs/handoffs/label-removed-watermarks.csv /tmp/marked-pairs-full.csv
```

For a generation replay, use a clean checkout of producer commit `39832267ff3928fcaa132842b093b30a19b89fb1` in the documented MPS/BF16 generation environment. The baseline was reused from this same commit. Run from the repository root using the original cached model. Use fresh local output directories.

```bash
export PYTHONPATH=src HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
for method in kgw entropy_kgw; do
  extra=()
  if [[ "$method" == entropy_kgw ]]; then extra=(--entropy-threshold 0.1); fi
  .venv/bin/python -m json_watermark_pilot run \
    --data-dir data/label-removal-v1/label_removed --method "$method" "${extra[@]}" \
    --model Qwen/Qwen2.5-1.5B-Instruct --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 \
    --device mps --limit 30 --seed 42 --temperature 0.8 --max-new-tokens 128 \
    --gamma 0.25 --delta 2.0 --output-dir "outputs/replay-label-removed-$method"
done
```
