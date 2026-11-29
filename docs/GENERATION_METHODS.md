# Generation methods and development evidence

## Methods text for the course report

We generated structured outputs with Qwen2.5-1.5B-Instruct, using the same pinned model and tokenizer revision (989aa7980e4cf806f80c7fef2b1adb7bc71aa306). Each prompt contained the input record, the task instruction when present, and the target JSON Schema. LM Format Enforcer restricted each decoding step to tokens permitted by the schema and prefix. We enforced the required field order and compact formatting. The development runs used batch size one, temperature 0.8, seed 42, a 128-token output limit and sampling over the full remaining support.

We compared three generation methods. The baseline sampled from the grammar-masked distribution. KGW used the previous token and a shared key to select a green list from the full model vocabulary. The implementation uses HMAC-SHA256 and a seeded Python sampler. For each step we added a bias to the raw logits of grammar-legal green tokens before temperature scaling. The entropy-aware method applied the same bias only when the Shannon entropy of the grammar-masked, temperature-scaled distribution exceeded a threshold. Entropy was measured before applying the bias and reported in nats. Our development values were a green fraction of 0.25, a bias of 2.0 and an entropy threshold of 0.1. Formal parameters are selected on calibration data.

We stored the raw text, token IDs, per-step entropy and allowed-token counts, stop reason and validation results. Generation time covered the synchronized model generation call after an excluded warmup. The per-output entropy summary excluded the stopping token. JSON validity, agreement with the schema and correctness against the reference were assessed separately. Runs were identified by their input and schema fingerprints, source revision, model revision, parameters, seed and runtime environment.

## Observed development results

The accepted comparison covered ten order inputs, each with three constraint levels, under all three methods at one seed. All 90 outputs were valid and semantically correct. For each input and constraint level, all three methods produced identical text. A separate paired experiment used two unwatermarked arms with the same event descriptions. Adding an explicit canonical status clause yielded 30/30 correct records. Removing the clause yielded 20/30. Four records used a correct alternative expression and remained correct as whole records. These observations describe one family and seed. The paired experiment awaits independent review. [Accepted development comparison](handoffs/development-v1.md) · [Paired ablation delivery](https://github.com/logan-suu/cs521-json-watermark/pull/6)

## Fixed-output boundary and decoder compatibility

We tested one required string property with a single allowed value under the fixed compact serialization. For each of the three methods, one fresh GPU generation returned exactly `{"outcome":"pass"}`. All three passed JSON, schema and reference checks. A detector that reads only the final string receives the same evidence in each case. Multiple token continuations were available at some positions, and the baseline mean pre-bias entropy was 0.04824 nats per output token. A fixed string can still admit different tokenizations.

In the original boolean diagnostic, the schema allowed only `true`. All three methods emitted `{"ok":True}`, which failed strict JSON parsing. LM Format Enforcer 0.11.3 used Python’s spelling for boolean enum entries. The table below links the original runs, including those three failures.

We corrected the allowed literals in the decoder and tested both singleton schemas through the generation CLI. With the same pinned Qwen model, seed 42 and MPS/BF16 runtime, each of the three methods emitted `{"ok":true}` for the true-only schema and `{"ok":false}` for the false-only schema. All six raw outputs passed strict JSON parsing and validation against their original schemas. [Decoder fix and verification (PR #12)](https://github.com/logan-suu/cs521-json-watermark/pull/12)

| Run group | Input and schema | Raw packages, seed 42 |
| --- | --- | --- |
| Boolean enum diagnostic | [boundary-v1](../data/boundary-v1/) | [Baseline](../runs/boundary-v1-no-watermark-seed42/) · [KGW](../runs/boundary-v1-kgw-seed42/) · [Entropy-aware](../runs/boundary-v1-entropy-kgw-seed42/) |
| Fixed string | [boundary-v2](../data/boundary-v2/) | [Baseline](../runs/boundary-v2-no-watermark-seed42/) · [KGW](../runs/boundary-v2-kgw-seed42/) · [Entropy-aware](../runs/boundary-v2-entropy-kgw-seed42/) |

The fixed-output case is a boundary example by construction. Ordinary strong schemas can admit multiple correct or incorrect values. Neither these checks nor the timing measurements provide formal detection rates.
