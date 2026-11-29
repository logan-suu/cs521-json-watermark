# CS521: Statistical Watermarking of JSON

We study how JSON grammar constraints affect watermark detection, and whether entropy-aware KGW improves the tradeoff between detection and task correctness.

**Status:** all three generation methods work; B independently accepted the 90-output development handoff. Every output passed validity and semantic checks, but paired texts were identical across methods, so no detection advantage has been established. A text-side detector prototype is available ([detector guide](docs/DETECTOR.md)). Formal data and calibration are next.

**New development result:** the [60-output input-label ablation](docs/handoffs/label-removal-v1.md) is complete. Removing the label clause produced four correct alternative expressions and higher mean entropy, while semantic correctness fell from 30/30 to 20/30. B's semantic review and C's detection analysis remain pending.

## Scope and team

Core plan: one small model, five schema families, 200 independent inputs (50 calibration / 150 test), three constraint levels, three methods, and three seeds: about 5,400 generations. Report TPR at a target 5% FPR, actual FPR, accuracy, entropy, length, latency, and reserialization robustness. No training is required.

| Member | Task branch | Primary ownership |
| --- | --- | --- |
| A: Weipeng Su (`logan-suu`) | `a/<task>` | Generation, watermark injection, execution, raw logs; methods and implementation |
| B: Haiyue Liu ([Heyweol](https://github.com/Heyweol)) | `b/<task>` | Formal data, schemas, references, scoring, task correctness; data and error analysis |
| C: Vaibhav Mattoo (`vaibhav-mattoo`) | `c/<task>` | Detector, calibration, detection statistics, robustness, figures; detection and results |

**Branch workflow:** update `main` → create one task branch → commit and push → open a PR to `main` → checks and required review → **Create a merge commit** → delete the completed branch. Examples: `b/formal-data-v1`, `c/text-detector`. Code/data/protocol changes need peer review; shared experiment rules need all three members' agreement. Full rules: [CONTRIBUTING.md](CONTRIBUTING.md).

English is the maintained language for documentation, new Issues/PRs, and default report output. Historical records remain intact; optional Chinese report translations are explicitly labeled.

## Start here: verify the accepted development runs

Python 3.10+ and Git are sufficient for these receiver checks; no GPU or model weights are needed. Windows instructions and version pinning are in the [handoff guide](docs/HANDOFF_WORKFLOW.md).

```bash
git clone https://github.com/logan-suu/cs521-json-watermark.git
cd cs521-json-watermark
python3 -m venv .venv-review
.venv-review/bin/python -m pip install -r requirements-review.txt
for run in development-no-watermark-v03-seed42 \
           development-kgw-v03-seed42 \
           development-entropy-kgw-v03-tau010-seed42; do
  PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run "runs/$run"
done
PYTHONPATH=src .venv-review/bin/python scripts/audit_development_data.py
```

Expect three **PASS** results, 30 semantically correct records per run, and a passing data audit. Reports are generated under `reports/` and are not uploaded automatically. Default `REPORT.md` and the audit HTML are English; `REPORT.en.md` remains a compatibility copy.

C's text-side detector prototype scores these texts by retokenizing the final text. Equal paired texts receive equal scores. See the [detector guide](docs/DETECTOR.md) for the proposed rule, the reproduction commands (tokenizer only, no model weights), and the development scores. The [KGW shared rules](docs/KGW.md) define the partition.

A can prepare the next batches using the [generation queue and compute budget](docs/GENERATION_READINESS.md). The [methods draft and boundary results](docs/GENERATION_METHODS.md) include the raw experiment packages.

## Handoffs

**B supplies data → A generates → B checks correctness and C evaluates detection.** C returns calibration recommendations to A and detection/error results to B. Each delivery uses one [handoff Issue](https://github.com/logan-suu/cs521-json-watermark/issues/new?template=handoff.yml).

1. Sender supplies versioned files, run IDs, commands, expected results, and named receivers.
2. Receivers acknowledge the delivery, inspect [Actions](https://github.com/logan-suu/cs521-json-watermark/actions/workflows/handoff-checks.yml), and run their checks.
3. Receivers attach reports and reply **Accepted** or **Changes needed** in that Issue. Close it after the required human acceptance; a merged PR or CI PASS alone is insufficient.

[Issue #1](https://github.com/logan-suu/cs521-json-watermark/issues/1) contains the accepted development handoff and B's audit. [Step-by-step handoff instructions](docs/HANDOFF_WORKFLOW.md) cover setup, notifications, reports, and troubleshooting.

## Documentation and results

| Topic | Entry point |
| --- | --- |
| Experimental scope and milestones | [Project scope](docs/PROJECT_SCOPE.md) |
| Formal freeze (proposal awaiting all three members) | [Freeze proposal](docs/FREEZE_PROPOSAL.md) |
| Three-member responsibilities and contribution balance | [English team guide](https://docs.google.com/document/d/1bdZ6UaIWbAEgOqs7ezmQIMLCP_1creqb6HwpGRzAb-Y) · [Contribution rules](CONTRIBUTING.md) |
| Current development results and acceptance | [Development handoff](docs/handoffs/development-v1.md) · [Development design](docs/DEVELOPMENT.md) |
| Next development experiment | [Input-label removal ablation](docs/LABEL_REMOVAL_ABLATION.md) |
| Generation setup and log format | [Pilot implementation](docs/PILOT.md) |
| Watermark/tokenizer protocol | [KGW implementation](docs/KGW.md) |
| Text detector, calibration helpers, development scores | [Detector guide](docs/DETECTOR.md) |
| Data, schemas, and published outputs | [Development data](data/development-v1/README.md) · [Run index](runs/README.md) |

Linked Google Docs are maintained manually. The older scope source records the original two-member plan; the current English scope and team guide describe three-member ownership.
