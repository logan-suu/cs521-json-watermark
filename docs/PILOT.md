# Unwatermarked pilot: generation, logging, and verification

[Back to README](../README.md) · [Receiver guide](HANDOFF_WORKFLOW.md)

## Implemented scope

- Two fixed schema families: flat order objects and nested support-ticket objects, with 10 inputs and reference answers per family.
- LM Format Enforcer applies schemas during token-by-token decoding; JSON is not repaired after generation.
- Field order is fixed and structural whitespace is disabled. Samples within each family share a schema; allowed categories and IDs are not narrowed to the correct answer.
- One model and one sampling seed; temperature 0.8, no top-k/top-p truncation, and a maximum of 128 output tokens.
- Each record preserves the raw output, tokens, entropy of the constrained distribution, timing, stop reason, and basic validity checks.
- The model's resolved revision, dependency versions, and data fingerprints are recorded. Runs can resume in the same directory, but incompatible configurations cannot be mixed.

All 20 records have `split=pilot` and `constraint_level=pilot`. **Do not include them in the final test set.** This pilot has no weak/medium/strong conditions, watermark, or detection-rate evaluation. Reference answers are used for checking and are not sent to the model.

## Historical verification results (2026-10-24)

The real model generated all 20 records in `outputs/pilot-seed42/`: 10 per family, with JSON parsing, schema validity, and exact reference-field matching all at 20/20. Additional checks covered compact formatting, field order, consistency between tokens, text, and EOS, finite entropy logs, and idempotent reruns. After receiver-side verification was added, all 12 local tests passed; the lightweight receiver environment and CI ran 10 of those tests. These are pipeline checks on simple controlled inputs, not evidence of model generalization or watermark performance.

## Run the pilot

Run all commands from the repository root, which contains README.md. Python 3.10 or newer is required; the macOS system Python 3.9 is unsuitable. The initial model download is about 3.1 GB. Weights are cached in this project's `.cache/huggingface` without replacing other models.

```bash
uv --cache-dir .cache/uv venv --python 3.11 .venv
uv --cache-dir .cache/uv pip install --python .venv/bin/python -e .
.venv/bin/python -m json_watermark_pilot prepare
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m json_watermark_pilot run --device auto
```

Installation uses an isolated project environment with pinned versions and does not modify the system environment. On macOS, automatic device selection prefers MPS; CUDA-capable machines prefer CUDA; otherwise it uses CPU. Model loading and one warm-up are excluded from per-record generation times. A schema's first use can still incur parser-cache overhead, so these pilot timings do not support strict performance claims.

The local pilot used Python 3.13.5 and MPS BF16. On this machine, FP16 forward passes produced nonfinite logits, whereas BF16 worked; the generator therefore selects BF16 explicitly for MPS. CPU uses FP32; CUDA prefers BF16 when supported by the hardware.

LM Format Enforcer 0.11.3 overwrites the supplied parser configuration when constructing a token enforcer. This project reapplies the field-order and whitespace policies after construction. Regression checks that require no model download verify that multi-character whitespace tokens and out-of-order fields are excluded.

All strings in the current schemas are whitespace-free enumerations. Before adding natural-language or free-string fields, recheck whitespace handling inside strings; the current zero-whitespace policy is not a general rule for text fields.

Rerunning the same command skips recorded inputs without appending duplicates. Fully saved lines survive interruption. Failed records are also retained rather than silently retried and replaced. After inspection, use a new output directory for a rerun. A damaged final line caused by interruption triggers an explicit error and is not deleted automatically.

```bash
.venv/bin/python -m json_watermark_pilot run --seed 43 --output-dir outputs/pilot-seed43
```

## Handoff files

Read `data/` and `runs/pilot-no-watermark-seed42/` directly from the shared repository. The original local generation directory is `outputs/pilot-seed42/`; `runs/` contains a verified snapshot of the same results. Model caches and virtual environments are not handed over.

- `data/pilot.jsonl`: inputs, reference answers, schema families, and unique IDs.
- `data/schemas/*.json`: the two original schemas.
- `manifest.json`: configuration, fingerprints, resolved model revision, device, and dependency versions.
- `results.jsonl`: one real generation record per line, joined to the input by `sample_id`.
- `summary.json`: counts, completion status, formatting checks, exact reference matching, and other integration checks.

`output_text` is the model's direct output; it has not been parsed and rewritten or repaired. `token_ids` correspond to that raw text and exclude the stopping EOS; `generated_token_ids` additionally retain EOS. `token_trace` includes every sampling step, including EOS, with its token ID, entropy in natural-log units, and number of legal candidates with positive probability. `entropy_summary` excludes EOS. Entropy is measured after the grammar mask and temperature; this version has neither subsequent top-k/top-p truncation nor watermark bias.

`json_valid`, `schema_valid`, and `reference_exact_match` are separate checks. A well-formed answer can still extract the wrong fields. Exact matching is appropriate for these controlled tasks but does not replace the final semantic evaluation led by B (Haiyue Liu). `status=truncated` means the length limit was reached without EOS; even parseable output is not counted as normally completed.

The sampling seed and configuration are recorded, but different devices, dependencies, or execution versions are not guaranteed to produce identical tokens. Resuming a run checks the execution version; strict reproduction requires the same environment.

## First-stage acceptance criteria

1. All 20 unique inputs have generation records, with 10 from each family.
2. Every record is readable, and generation failures or truncation have explicit statuses.
3. Generated text passes JSON and schema checks; content correctness is reported separately.
4. Repeating the command does not regenerate records, and the receiver can independently read the handoff files.

Implementation references: [Qwen model documentation](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), [LM Format Enforcer](https://github.com/noamgat/lm-format-enforcer).
