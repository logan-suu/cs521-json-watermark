# Standard KGW: implementation and reproduction

[Back to README](../README.md) · [Shared rules](../src/json_watermark_pilot/watermark.py) · [Fixed test vectors](../tests/test_handoff_watermark.py)

## Implementation contract

The implementation uses the random green-list and soft-bias construction from the [KGW paper](https://arxiv.org/abs/2301.10226), adapted to a JSON grammar mask. The [authors' implementation](https://github.com/jwkirchenbauer/lm-watermarking/blob/main/watermark_processor.py) informed the full-vocabulary partition, logit bias, and repeated-bigram handling.

- The context is the previous token. A set of `floor(gamma × vocab_size)` green tokens is sampled from the model's full logit vocabulary, then intersected with the grammar-allowed set. The green list is not repartitioned over the legal candidates at each step.
- This project's partition version is `kgw-hmac-sha256-python-sample-v1`: HMAC-SHA256 is computed over the version and previous-token ID; its result seeds an independent Python `Random`, whose `sample` selects a fixed-size subset. Token-level partitions differ from the authors' `torch.randperm/simple_1`; this is an explicitly documented KGW instance.
- Partitioning does not consume the model sampling RNG and requires no GPU, PyTorch, or model. Fixed test vectors check consistency across Python environments.
- Processing order: grammar mask → add `delta` to the raw logits of legal green tokens → temperature → sampling. Illegal tokens remain at `-inf`. At temperature 0.8, `delta=2` corresponds to a temperature-scaled bias of 2.5.
- `entropy_nats` is always the entropy of `softmax(grammar-masked logits / temperature)`, measured before watermark bias; summaries exclude EOS.
- The first generated token uses the prompt's last token as context, which is logged. Output-side diagnostics read only `token_ids`, skip the first token, exclude EOS, and count each distinct bigram once. Formal detection rules still need to be frozen with C (Vaibhav Mattoo), who now owns detection and calibration.

Development runs fix `gamma=0.25`, `delta=2.0`, and sampling seed 42. These parameters have not been selected through calibration. The public experimental key is `cs521-public-pilot-key-v1`, enabling team reproduction; **it is not a private deployment key**. The manifest stores the partition description and a SHA256 key identifier. Custom keys are supplied through `--watermark-key`; team members must share the actual value separately.

## A: run the paired pilot

Install generation dependencies using the [pilot environment guide](PILOT.md). Run these commands in order from the repository root. Both batches use the same pinned model revision, inputs, seed, and base sampling settings:

```bash
.venv/bin/python -m json_watermark_pilot run --method no_watermark --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --seed 42 --output-dir outputs/pilot-no-watermark-v02-seed42
.venv/bin/python -m json_watermark_pilot run --method kgw --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --seed 42 --gamma 0.25 --delta 2.0 --output-dir outputs/pilot-kgw-v02-seed42
```

These historical runs use pipeline version 0.2.0, whose configuration includes source-file fingerprints. Retain older directories and use a new directory when the configuration or code changes. Rerunning the same configuration skips existing samples; a completed batch does not reload the model.

## Receiver: inspect and verify offline

After preparing `.venv-review` according to the [handoff guide](HANDOFF_WORKFLOW.md):

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-v02-seed42 --require-all-correct
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-kgw-v02-seed42 --require-all-correct
```

Alongside file checks, JSON validation, and recomputed correctness, KGW verification recomputes green flags, context continuity, and deduplicated bigram counts from token IDs and the actual key. It checks log structure and consistency; it does not rerun the model or independently establish the logged logits or probabilities.

C's detector can reuse this interface without copying generation internals:

```python
import json
from pathlib import Path
from json_watermark_pilot.watermark import KGW, PILOT_KEY

run = Path("runs/pilot-kgw-v02-seed42")
manifest = json.loads((run / "manifest.json").read_text())
watermark = KGW.from_descriptor(manifest["watermark"], key=PILOT_KEY)
for line in (run / "results.jsonl").read_text().splitlines():
    row = json.loads(line)
    print(row["sample_id"], watermark.token_diagnostic(row["token_ids"]))
```

`watermark_diagnostic` contains only the number of distinct bigrams, green count, and green fraction; it does not give a calibrated detection decision. Text-based detection and reserialization tests must retokenize the complete output with the same tokenizer and check token boundaries. Existing generation-token logs cannot substitute for detecting the transformed text.

## Additional log fields

| Field | Meaning |
| --- | --- |
| `manifest.watermark` | Full vocabulary size, partition version, gamma, delta, key_id, and processing order |
| `token_trace[].previous_token_id` / `is_green` | Sampling context and selected token's color, including the stopping EOS |
| `allowed_green_count` / `green_probability_before_bias` | Number of green candidates after grammar constraints and their pre-bias probability mass |
| `watermark_bias_applied` | A positive bias was added to at least one finite green logit at this step |
| `watermark_effective` | Finite green and red candidates both exist and the bias is positive; the bias can change the distribution at this position |
| `watermark_summary` | Fractions of the preceding two types of positions, excluding EOS |
| `watermark_diagnostic` | Deduplicated green-bigram counts for output tokens, independent of entropy logs |

This pilot validates implementation and integration interfaces only. Twenty controlled short outputs cannot establish detection thresholds or formal TPR/FPR estimates. Latency records come from sequential local runs without repetition or run-order control.

See the [paired handoff](handoffs/pilot-kgw-v02-seed42.md) for the measurements and retokenization findings. Rerun the comparison using `PYTHONPATH=src .venv/bin/python scripts/inspect_kgw_pilot.py`; the script loads only the tokenizer, not model weights.
