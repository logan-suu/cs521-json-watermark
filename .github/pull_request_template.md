## Change

Describe the problem, resulting behavior, and what reviewers should inspect.

- Owner / task branch:
- Changes to shared interfaces, splits, scoring, watermark protocol, or formal parameters:

## Handoff

- Delivery Issue: link or `Related to #<number>`; write `Not applicable` if there is no delivery.
- Run IDs / data or evaluation version:
- Raw results and configuration:
- Producer code SHA (for new run packages):
- Required reviewer / receiver checks:

## Validation

- Local commands and results:
- GitHub Actions: inspect Checks below.
- Acceptance report: Actions Summary / Artifacts, or a link in the delivery Issue.

After automated checks, named receivers record their human acceptance conclusion in the handoff Issue.

## Before merging

- [ ] Only task-related files are included; new data/results use new versions and preserve published records.
- [ ] Relevant local checks and GitHub Actions pass.
- [ ] Required peer review from CONTRIBUTING.md is complete; explain when a documentation-only change does not need it.
- [ ] Shared experiment-rule changes are agreed by all three members.
- [ ] Use Create a merge commit to preserve original SHAs; delete the completed task branch.

Receivers close handoff Issues after acceptance. Use `Related to` rather than `Closes` / `Fixes` / `Resolves` to associate them.
