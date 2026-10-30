# Contribution and handoff rules

Use the [handoff guide](docs/HANDOFF_WORKFLOW.md) for delivery notices, receiver checks, and report templates. Human acceptance is recorded in a handoff Issue.

## Ownership and contribution balance

- **A — Weipeng Su (`logan-suu`):** model integration, constrained decoding, KGW/entropy-aware generation, configurations, logs, and execution.
- **B — Haiyue Liu ([Heyweol](https://github.com/Heyweol)):** formal tasks/schemas/references, data splits, semantic scoring, and task-error analysis.
- **C — Vaibhav Mattoo:** text detector, calibration analysis, detection statistics, confidence intervals, robustness tests, and figures.
- **All three:** shared interfaces, frozen experimental rules, cross-reproduction, conclusions, report, and presentation. C's GitHub handle has not been recorded; use the actual account when assigning work.

A's generation work and B's accepted development audit count toward cumulative contribution. C owns a larger share of the remaining core work. Agree effort weights and reviewers before tasks start; credit accepted outputs, substantial review, and integration. Review the balance weekly and rotate coordination/final editing. Each member writes and presents their module.

## Working language

Maintain documentation, new Issues/PRs, code comments, and default human-readable reports in English. Translate existing documentation in place so links keep working. Optional translation resources and explicitly named translated reports may remain. Preserve original data, published runs, comparison JSON, commits, and authored historical comments for reproducibility.

## Task branches

Use shared `main` plus **one short-lived branch per task**. Start from current `main`; use `a/<task>`, `b/<task>`, or `c/<task>` to identify its owner.

| Example | Purpose |
| --- | --- |
| `main` | Shared reproducible version; development changes arrive through PRs |
| `a/generation-queue` | Generation work |
| `a/results-development-v2` | A new batch of published outputs |
| `b/formal-data-v1` | Formal data and scoring |
| `c/text-detector` | Text-side watermark detection |

Each branch is maintained by its task owner. Coordinate before editing someone else's branch and flag shared-interface/data/protocol changes in the PR.

### Minimal development workflow

Save or commit current work first. For example, C starts a detector task with:

```bash
git switch main
git pull --ff-only
git switch -c c/text-detector
```

After a reviewable change and the relevant tests:

```bash
git status --short
git add src/json_watermark_pilot tests
git diff --cached
git commit -m "feat: add text watermark detector"
git push -u origin c/text-detector
```

Adjust staged paths to this task. Open **Pull requests → New pull request**, base `main`, compare your task branch. Fill the template, inspect the diff and Checks, and use a Draft PR for early feedback. A and B follow the same flow with their prefixes.

### Review and merge

| Change | Merge condition |
| --- | --- |
| Generation/detection code, data, scoring, watermark protocol, formal parameters | CI passes; another member reviews and approves before the author merges |
| Scope, collaboration rules, or shared experimental interfaces | All three members agree |
| Documentation layout, typos, and links clarifying existing instructions | Author may merge after content/link checks and CI |

Wait for **Handoff checks** on every PR. Changes to generation, grammar, or watermark logic also need the full suite in the generation environment:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The lightweight review environment runs receiver/data checks without model dependencies:

```bash
PYTHONPATH=src .venv-review/bin/python -m unittest discover -s tests -p 'test_handoff*.py' -v
```

Add relevant tests for new detector logic. Merge using **Create a merge commit** so producer SHAs referenced by experiments stay in `main` history. Delete the completed task branch and start the next task from updated `main`.

If a reviewer is unavailable, continue independent work on the task branch and open a Draft PR. Freeze formal data, interfaces, and parameters by team agreement before using them in formal testing. These are team conventions; server-side branch protection is a separate decision.

### Syncing and conflicts

Save local work, then run on your task branch:

```bash
git fetch origin
git merge origin/main
```

The branch owner resolves conflicts. Confirm shared fields, scoring, and watermark rules with the other affected owners; stage resolutions, complete the merge commit, rerun relevant checks, and push. Preserve shared commit history.

## PRs and handoff Issues

A PR reviews and merges a change. A handoff Issue records a coherent delivery, receiver reports, and human acceptance. Link related PRs with `Related to #1` or the relevant Issue URL. Avoid automatic closing keywords such as `Closes #1`, `Fixes #1`, or `Resolves #1` for handoffs. One handoff can span several PRs; routine edits do not each require a new delivery Issue.

## Three-member execution flow

1. B supplies versioned inputs, schemas, references, scoring rules, and split IDs. A checks grammar feasibility; C checks evaluation metadata.
2. A runs a small matched label-removal ablation. B checks correctness; C checks diversity, entropy, gate activation, and detection scores.
3. A publishes calibration outputs. C proposes bias/entropy-threshold candidates and detection calibration; A executes required generation. B checks data separation, and all three freeze the formal configuration.
4. A publishes the complete test outputs. B recomputes correctness; C combines those results with detection statistics, input-level intervals, robustness, and plots.
5. C returns diagnostics to A and detection/error results to B directly. Each owner supplies reproducible commands; the team cross-reproduces results before writing conclusions.

Formal generation starts from agreed, merged code with fixed code SHA, data version, and configuration. Publish results in a separate task branch/PR and record the producer revision. Development runs remain separate from calibration/test data. Existing targets are formal data by November 4 and detector by November 11; confirm feasibility with the expanded team.

## Required run package

- `manifest.json`: model revision, tokenizer, generation settings, seeds, method, key identifier, and input/schema fingerprints.
- `results.jsonl`: unmodified raw text, IDs, generated tokens, entropy, latency, stop reasons, and failures.
- `summary.json`: planned/recorded/success/failure counts and basic checks.
- `environment-freeze.txt`: actual environment snapshot.
- `handoff.json`: run ID, file hashes, and automated readiness.

Keep referenced data/schemas at their original paths and contents. New versions use a new directory such as `data/formal-v1/`; new outputs use a new `runs/<run_id>/`. Data/method/parameter changes require a new run ID. Keep `outputs/`, caches, virtual environments, and temporary reports local under `.gitignore`.

The original `pilot-no-watermark-seed42` contains 20 inputs, two schema families, no watermark, and seed 42; its three basic checks passed 20/20. These are pilot inputs, not formal test data. The later 90-output development delivery was independently accepted by B in [Issue #1](https://github.com/logan-suu/cs521-json-watermark/issues/1#issuecomment-6480028789).

## Before publishing

- Cover every planned sample exactly once; preserve explicit failures and truncations.
- Keep raw text and token logs aligned, without post-hoc repair or formatting.
- Match manifest settings to execution; distinguish JSON validity, schema validity, and semantic correctness.
- Tune only on calibration data and freeze thresholds before testing; report actual test FPR.
- Require automated readiness and the named receivers' acceptance conclusions; evaluate the same immutable raw records.

Small published runs may remain in Git. Larger results can use shared storage with run ID, location, configuration, and hashes retained here.

## Watermark and detector interface

Generation and detection reuse the actual key, key derivation, green-list construction, context length, and tokenizer configuration. A `key_id` alone cannot reproduce detection. A and C first check fixed token vectors; B reviews evaluation rules. Consistently retokenize final output text for text-side detection; generated token boundaries can differ.

The three generation methods and [development experiment](docs/DEVELOPMENT.md) are complete. C owns the next detector/calibration work through the [shared KGW interface](docs/KGW.md); B owns formal data and scoring. The accepted development audit does not establish formal detection performance.

Reference: [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow).
