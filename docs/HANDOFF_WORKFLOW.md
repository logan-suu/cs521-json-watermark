# Handoff Workflow

[Back to README](../README.md) · [Current development delivery](handoffs/development-v1.md) · [Historical first-pilot example](handoffs/pilot-no-watermark-seed42.md)

**Use one Issue for one complete delivery. Keep its files, reports, questions, fixes, and explicit acceptance decision together.** A `run_id` identifies one generation batch. Record the immutable producer revision separately from the agreed verification revision: the latter fixes the receiver tools and documentation used for acceptance. Actions runs the repository's automated checks.

## Team roles and current status

| Member | Owns | Receives from others |
| --- | --- | --- |
| **A — Weipeng Su (`logan-suu`)** | Generation, watermark implementation, ablation, formal generation, and provenance | B's data/reference/scoring contract; C's calibrated settings and generation diagnostics |
| **B — Haiyue Liu (`Heyweol`)** | Formal data, schemas, references, grouped splits, scoring, and task-correctness analysis | A's outputs and failures; C's scores and robustness/error-analysis results |
| **C — Vaibhav Mattoo (GitHub handle to be confirmed)** | Detector, calibration analysis, detection statistics, robustness, and plots | A's raw outputs and protocol; B's splits, correctness results, and error categories |

B has **independently accepted the existing 90-output development delivery** in [Issue #1](https://github.com/logan-suu/cs521-json-watermark/issues/1#issuecomment-6480028789). The audit code was merged at `c3ee66888e90c46787b4576cc83a369e7f521d6a`. The Issue is still open, but B's acceptance is explicit; do not describe it as awaiting B's review. The formal dataset, detector, calibrated settings, and formal evaluation remain unfinished.

Before onboarding, each member needs access to this private repository and GitHub authentication for cloning. C's GitHub handle is not yet recorded here; confirm it before assigning Issues or requesting access. Do not assume an invitation has been sent or accepted.

**C can start now:** use the three existing development runs below, reproduce their offline checks, then deliver a text-based detector prototype with tests and development scores. No new model generation is required for this first delivery. A answers generation/key/tokenizer questions; B answers data/scoring questions. Initial scores are diagnostic and do not establish formal TPR/FPR.

## 1. Agree on the delivery and publish its version

The sender should:

1. Start a task branch from current `main`: `a/<task>`, `b/<task>`, or `c/<task>`. Follow [CONTRIBUTING.md](../CONTRIBUTING.md) for PRs and merge rules.
2. Publish the agreed files and reviewable code changes. Put each new generation batch in a new `runs/<run_id>/`; preserve previous outputs, manifests, and checksums. A corrected or repeated batch gets a new ID.
3. Run the relevant acceptance commands and inspect Actions for the exact verification commit. Record the **full verification SHA, original producer revision, check link, and outcome**. A green result for another commit or another run is insufficient. New receiver tools can check unchanged historical artifacts without rewriting their producer provenance.
4. Open a [handoff Issue](https://github.com/logan-suu/cs521-json-watermark/issues/new?template=handoff.yml) and name its direction, deliverable, receiver, version, changes, commands, and expected results. For a delivery to both B and C, use one Issue with separate acceptance items for each receiver.
5. Assign the intended receiver when their GitHub account has access. Participants can select **Subscribe** to follow updates; email delivery depends on personal settings.

An English example for the existing development batch:

```text
Title: [Handoff] A -> C: development-v1 detector onboarding
Direction: A -> C: generation outputs and watermark protocol
Receiver: Vaibhav Mattoo; GitHub handle to be confirmed
Producer revisions: <original revisions recorded in each run manifest>
Verification version: <full agreed commit SHA with current receiver tools>
Runs:
- development-no-watermark-v03-seed42
- development-kgw-v03-seed42
- development-entropy-kgw-v03-tau010-seed42

Scope and changes:
- 90 raw outputs: 10 inputs x 3 constraint levels x 3 methods, seed 42.
- Data, schemas, references, manifests, traces, and shared watermark functions.
- B has already accepted artifact integrity and task correctness.
- Paired final texts are identical across methods; no detection advantage is claimed.

Files: <permanent links to files at the agreed SHA>
Commands: <copy the relevant commands from Section 4>
Checks: <Actions link for the exact SHA>
Expected result: each run PASS; 30 records and 30 semantic-correct records per run.
C's requested return: verification reports, detector prototype/tests,
text-tokenization convention, development scores, and known limitations.
```

For later deliveries, describe **what changed since the last accepted version**. For example, identify a new dataset version, newly generated method, altered interface, or newly calibrated parameter. "Code updated" is not enough.

The PR and Issue serve different purposes. A PR merges changes; the Issue records human acceptance. Use `Related to #...` in the PR rather than an automatic closing keyword for a handoff that still needs receiver acceptance.

## 2. The receiver acknowledges and inspects the files

Read the Issue, verify the run/version and acceptance criteria, and reply in that Issue:

```text
Received <delivery ID> at <full SHA>. I will run the stated checks and
return reports with an accepted / changes requested decision in this Issue.
```

For C's initial onboarding, inspect:

| File or directory | Purpose |
| --- | --- |
| [Development handoff](handoffs/development-v1.md) | Delivery contents, observed behavior, limitations, and acceptance commands |
| [Development data](../data/development-v1/README.md) | Inputs, three constraint versions, references, and approved expressions |
| [No-watermark run](../runs/development-no-watermark-v03-seed42/) | Raw no-watermark outputs and provenance |
| [KGW run](../runs/development-kgw-v03-seed42/) | Raw standard-KGW outputs and provenance |
| [Entropy-aware run](../runs/development-entropy-kgw-v03-tau010-seed42/) | Raw gated-KGW outputs and provenance |
| [KGW protocol](KGW.md) and [shared implementation](../src/json_watermark_pilot/watermark.py) | Key derivation, green-list behavior, and implementation boundaries |
| [B's audit script](../scripts/audit_development_data.py) | Data/scorer/paired-output checks, distinct from a completed detector |

In each run, `results.jsonl` stores one output per row, `manifest.json` records the configuration, and `summary.json`/`handoff.json` record reported counts and checksums. Join records to the data using stable sample/input IDs.

Relative links above follow the branch being viewed. Acceptance must use the agreed verification SHA in the Issue: open that commit and select **Browse files**. When sharing a file on GitHub, press `y` to create a permanent commit link.

Issue #1's original delivery revision predates B's audit and the English migration. Keep that revision as historical evidence; for C's onboarding, record a newer agreed verification SHA containing the audit and English tools. Do not check out the old delivery revision and expect the newer audit command to exist.

## 3. Read automated checks and reports on GitHub

1. Open [Actions → Handoff checks](https://github.com/logan-suu/cs521-json-watermark/actions/workflows/handoff-checks.yml), then select the run for **the Issue's exact verification SHA**, or follow the sender's direct link.
2. In **Summary**, inspect the reports. Each current development run should say `PASS`, with `planned`, `recorded`, `json_valid_count`, `schema_valid_count`, and `semantic_correct_count` all equal to **30**. Canonical exact match is a separate metric, not the general definition of semantic correctness.
3. For details, open **Jobs → Offline handoff checks (no model)**. The workflow runs lightweight tests, rechecks published generation batches, and audits development data/scoring/paired outputs. Expand any failed step.
4. Under **Artifacts**, download `handoff-report-<SHA>` and open `<run_id>/REPORT.md`; the adjacent `report.json` is the machine-readable report. The data audit has its own `development-v1-data-audit/` directory. Artifacts are retained for **14 days**, so download any that need to be retained.

CI currently covers three historical pilot runs and the three development runs, plus the development audit. Adding a run directory does not automatically add it to CI: its sender must supply a local acceptance report or add an explicit workflow check. CI does not download the model, regenerate text, or calculate formal watermark TPR/FPR. Inspect the workflow for the pinned commit rather than assuming future changes are covered.

## 4. Reproduce checks locally

Offline artifact verification needs **Git and Python 3.10 or newer**. It does not need a GPU, model weights, PyTorch, or Transformers. The following commands run from a macOS/Linux terminal.

### First-time setup

Accept the repository invitation and configure GitHub Git authentication, then:

```bash
git clone https://github.com/logan-suu/cs521-json-watermark.git
cd cs521-json-watermark
python3 --version
python3 -m venv .venv-review
.venv-review/bin/python -m pip install -r requirements-review.txt
```

Check that `python3 --version` is at least 3.10; macOS's Python 3.9 is insufficient. If `uv` is already available, these commands can replace the environment-creation and installation commands:

```bash
uv --cache-dir .cache/uv venv --python 3.11 .venv-review
uv --cache-dir .cache/uv pip install --python .venv-review/bin/python -r requirements-review.txt
```

### Pin the agreed version for each acceptance

Commit or otherwise save your own work first. Replace `<full-SHA>` with the Issue's agreed verification SHA, removing the angle brackets. It must contain the commands below; keep original producer revisions in the run manifests unchanged:

```bash
git fetch origin
git switch --detach <full-SHA>
git rev-parse HEAD
```

The output must match the Issue's verification SHA. Detached mode is appropriate for checking a fixed version. To resume development, switch back to your task branch; to update your main branch, use `git switch main` followed by `git pull --ff-only`. Do not edit published outputs while accepting them.

### Verify the existing 90 development outputs

From the repository root containing `README.md`:

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-no-watermark-v03-seed42
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-kgw-v03-seed42
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/development-entropy-kgw-v03-tau010-seed42
```

Each command should return exit code 0 and `PASS`. Read `reports/<run_id>/REPORT.md` and `report.json`: each development run has 30 unique records and 30 semantic-correct outputs. `FAIL` or exit code 1 requires investigation in the report's issues section.

To run the lightweight tests and B's independent audit:

```bash
PYTHONPATH=src .venv-review/bin/python -m unittest discover -s tests -p 'test_handoff*.py' -v
PYTHONPATH=src .venv-review/bin/python scripts/audit_development_data.py --report-dir reports/development-v1-data-audit
```

The audit is a data/scorer check, not a watermark detector. Its 345,600 count refers to candidate-output evaluations on development cases, not distinct schema-legal outputs. See the audit output for detailed findings.

The historical first pilot remains verifiable separately:

```bash
PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot verify --run runs/pilot-no-watermark-seed42 --require-all-correct
```

That pilot expects 20 records and 20 exact reference matches. `--require-all-correct` is its deliberately simple acceptance criterion. Formal experiments may contain incorrect model answers: use their agreed integrity/performance criteria and report accuracy honestly, rather than deleting failures to make a check pass.

<details>
<summary>Windows PowerShell setup and an example verification command</summary>

After accepting access, cloning, and entering the repository, use Python 3.10 or newer:

```powershell
py --version
py -m venv .venv-review
.venv-review\Scripts\python.exe -m pip install -r requirements-review.txt
$env:PYTHONPATH = "src"
.venv-review\Scripts\python.exe -m json_watermark_pilot verify --run runs/development-no-watermark-v03-seed42
.venv-review\Scripts\python.exe -m unittest discover -s tests -p 'test_handoff*.py' -v
```

Repeat verification with the other two development run paths. Git version-pinning commands are the same as above.

</details>

`reports/` is local and Git-ignored; **it is not automatically shared with anyone**. Attach a ZIP containing `REPORT.md` and `report.json` to a comment in the handoff Issue, or paste the report and link the matching Actions run.

The verifier recomputes correctness from raw JSON, references, and schemas, and checks checksums, coverage, and trace structure. It does not load a tokenizer, replay token decoding, or recompute model probabilities. Reproducing the tokenizer/grammar comparison in [DEVELOPMENT.md](DEVELOPMENT.md) needs the generation environment; do not describe lightweight verification as a fresh model-generation reproduction.

## 5. Return an explicit decision

For an accepted delivery, reply in the same Issue:

```text
Delivery: <run IDs / data version / detector version>
Checked commit: <full output of git rev-parse HEAD>
Method: <exact local commands; or state that only Actions reports were reviewed>
Reports: <attachments, output paths, and matching Actions link>
Observed result: <counts, tests, metrics, and comparison to the agreed criteria>
Decision: Accepted for <specific next use>.
Limitations / remaining work: <for example, no formal TPR/FPR yet>
```

If you only read the web report, say so; do not call it independent local reproduction. Mark the receiver's checklist item. Close the Issue once all named receivers have accepted and no blocking follow-up remains. **An explicit acceptance is the substantive decision; an open Issue or unchecked administrative box does not undo it.** `ready` means the sender is ready, and `PASS` means automated checks passed; neither substitutes for the receiver's decision.

For changes requested, keep the Issue open and use:

```text
Delivery / commit: <ID> / <full SHA>
Decision: Changes requested; not yet accepted for <intended use>.
Location: sample_id=<ID>, method=<method>, seed=<seed>, or file/line=<location>.
Reproduction command: <copy exactly>
Observed / expected: <specific difference; include logs for environment failures>
Reports or logs: <attachments / links>
Action needed from <owner>: <specific missing file, mismatch, bug, or explanation>
```

The sender fixes the problem and posts a new version/report in the same Issue. New generated outputs use a new run ID. The receiver reruns the relevant checks and records the new decision.

## 6. All six handoff directions

| Direction | Sender provides | Receiver verifies or returns |
| --- | --- | --- |
| **B → A** | Versioned inputs, schemas, references, scoring rules, counts, and grouped split | IDs/fields are compatible; a small generation batch runs; grammar and task semantics remain usable |
| **A → B** | Ablation or formal outputs, manifests, coverage, and failures | Reference/scorer agreement, semantic correctness, error categories, and concrete data-design feedback |
| **A → C** | Raw text, run/configuration IDs, model/tokenizer revision, key/green-list protocol, traces, and calibration/test metadata | Consistent text-side tokenization, protocol tests, scorable coverage, and detector diagnostics |
| **C → A** | Calibration analysis, selected generation settings, frozen thresholds/rules, and a precise missing/rerun list | Generation settings match the agreed configuration; any required batch is produced and traceable |
| **B → C** | Input grouping, split labels, references/scoring interface, per-record correctness, and error categories | Joins and denominators are correct; calibration/test data stay separate; failures are retained |
| **C → B** | Detection scores, actual TPR/FPR, confidence intervals, false positives/negatives, robustness results, and plots | Reproduce an agreed result, examine task-error relationships, and review interpretations/limitations |

Each delivery needs its own complete reproduction command from the repository root and its output location. The current `verify` command accepts existing generation records; it does not automatically validate new formal datasets, detector implementations, calibration decisions, or figures. Their owners must provide appropriate checks.

## 7. Milestones and shared freeze

| Stage | Delivery and interaction |
| --- | --- |
| **Now: C onboarding** | C verifies the existing 90 outputs and develops a detector prototype. A explains generation/protocol details; B explains the accepted audit. |
| **Label-removal ablation and data revision** | A shares a small controlled batch with B and C. B checks semantics/data design; C checks text diversity, entropy-related diagnostics, and scores. Copying labels remains a hypothesis until tested. |
| **Calibration** | B freezes grouped data/splits; A generates calibration outputs; C analyzes detector thresholds and candidate settings with A. All three agree on the final configuration using calibration data only. |
| **Before formal testing** | Freeze data versions, splits, δ, τ, detector/tokenization/repeated-context rules, thresholds, seeds, and statistical rules. Record a source commit and planned-run list. |
| **Formal evaluation** | A delivers the same immutable output batches to B and C. B returns correctness/error analysis; C combines it with detection, uncertainty, robustness, and plots. Check pairing, missing/duplicate outputs, and failures. |
| **Before submission** | B reproduces a small generation batch, A reproduces an evaluation/figure, and C reproduces the relevant data/scoring checks. Each member writes their module and reviews the full conclusions. |

Do not tune against formal test outcomes or selectively rerun favorable conditions. Resolve configuration changes explicitly and redefine the affected experiment when necessary. Check progress and blockers every 2–3 days, and review cumulative accepted contributions weekly.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Repository returns 404 or cloning fails | Confirm the invited account is signed in and access has been accepted; cloning also requires GitHub Git authentication. |
| `No module named json_watermark_pilot` | Run from the repository root and include `PYTHONPATH=src`; in PowerShell, set the environment variable as shown above. |
| `.venv-review` or `jsonschema` is missing | Create the lightweight environment and install `requirements-review.txt`. |
| Actions fails or verification says `FAIL` | Open the failing step and report issues, and attach logs to the original handoff Issue. |
| Report says the working tree is modified | Inspect `git status`, record the changes, and rerun against the agreed committed version. |
| Reports are missing or artifacts have expired | Local reports are in `reports/` and must be shared explicitly. Reproduce them locally, or ask a member with access to rerun the workflow. |
| A green Actions run omits a newly added batch | Run its explicit verification command and attach the report; update CI coverage where appropriate. |
