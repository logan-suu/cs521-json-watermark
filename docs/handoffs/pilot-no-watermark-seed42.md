# Historical handoff: pilot-no-watermark-seed42

Original direction: A (`logan-suu`) → B ([Heyweol](https://github.com/Heyweol)).

At publication, the producer had prepared the delivery and automated verification passed; B's manual acceptance was not yet confirmed. This page was not a sent notification and did not establish that B had begun or completed verification. It remains a historical pilot record. See the [development handoff](development-v1.md) for the later, independently accepted 90-output delivery.

## Delivered material

| Material | Location |
| --- | --- |
| Generation implementation and basic checks | [src/json_watermark_pilot/](../../src/json_watermark_pilot/) |
| 20 pilot inputs and reference answers | [data/pilot.jsonl](../../data/pilot.jsonl) |
| Two shared schema families | [data/schemas/](../../data/schemas/) |
| 20 raw outputs with token / entropy logs | [results.jsonl](../../runs/pilot-no-watermark-seed42/results.jsonl) |
| Model, sampling parameters, and data fingerprints | [manifest.json](../../runs/pilot-no-watermark-seed42/manifest.json) |
| Producer summary and handoff file checksums | [summary.json](../../runs/pilot-no-watermark-seed42/summary.json), [handoff.json](../../runs/pilot-no-watermark-seed42/handoff.json) |

This is an unwatermarked integration pilot with seed 42 and 10 examples from each of two schema families. All data are marked pilot and excluded from the formal test set. The original generation code's first repository commit was `7409269bffc2ec1d827ae7e1bd68ae2449f88124`; the full config_id in the manifest/handoff is the authoritative configuration identifier.

## Receiver verification

Prepare the [lightweight environment](../HANDOFF_WORKFLOW.md), then run from the repository root:

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-seed42 --require-all-correct
```

Expected: 20 unique records; JSON validity, schema validity, and exact reference-field matches all at 20/20; consistent file fingerprints and log structure; and a PASS result. Inspect `reports/pilot-no-watermark-seed42/REPORT.md`, which records the verification-code commit and workspace status.

For web-based checks, open the repository's Actions → Handoff checks → relevant commit. Summary shows the text report, Jobs shows logs, and Artifacts provides complete reports. Automated verification does not rerun the model, decode with the tokenizer, or calculate watermark detection rates.

## Receiver response

In the sender's handoff issue, acknowledge receipt and provide the code commit used, report links or attachments, and an accepted/changes-needed decision. For problems, list the sample_id, method, seed, and observed behavior. The receiver closes the issue after acceptance.

When this page was originally written, the repository contained only the templates and this handoff description: no handoff issue had been created and no notification had been sent to B. That historical statement does not describe the later development delivery. For new deliveries, use the current [handoff workflow](../HANDOFF_WORKFLOW.md), assign the actual receiver, and record explicit acceptance separately from automated PASS.
