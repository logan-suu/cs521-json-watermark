# Formal benchmark v1 (draft)

**Status: draft for B's review and agreement by all three members. Not frozen.** Data is B's area (Haiyue Liu, `Heyweol`). C proposed this draft so that A's smoke run and C's calibration plumbing can start. Do not generate calibration or test outputs from it until it is frozen.

Generated deterministically by `PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot prepare-formal` from [`formal.py`](../../src/json_watermark_pilot/formal.py). Conflicting existing files are never overwritten; any change needs a new data version.

## Size and split

5 schema families × 40 independent inputs × 3 constraint levels = **600 prompt–schema pairs** (200 inputs). For each family, inputs `00`–`09` are **calibration** (50 in total) and `10`–`39` are **test** (150). All levels of an input share its split, input text, task instruction, reference and scoring.

| Family | Structure (scope §3) | Task | Alias fields (classes) | Max output tokens* |
| --- | --- | --- | --- | ---: |
| `order_flat` | flat object | rule classification of status | `status_text` (4) | 30 |
| `ticket_nested` | nested objects | two rule classifications | `triage.category_text` (3), `handling.priority_text` (3) | 38 |
| `shipment_items` | array of 2–3 objects | extraction + per-item condition | `items[*].condition_text` (3) | 83 |
| `account_mixed` | string, integer, boolean | extraction + numeric risk rule | `risk_text` (3) | 46 |
| `incident_multi` | three enumeration fields | two rule classifications + channel | `severity_text` (3), `impact_text` (3) | 38 |

\*Pinned Qwen tokenizer, compact JSON, with the longest allowed alias in every alias field. All are below the 128-token generation default.

Strong / medium / weak schemas allow **1 / 4 / 8** expressions per class. They differ only in the alias-field enums. Each schema lists every ID and every class, never just one input's answer.

## Responses to B's development audit (Issue #1)

| Audit finding | This draft |
| --- | --- |
| Inputs said the canonical status word, so the model could copy it | Inputs describe facts only. The task instruction states explicit rules for every class. A test fails if any input contains a class label or approved alias, as a word, an identifier, or a space-separated phrase. It already caught and removed two leaks during drafting. |
| One sentence pattern | Three templates per family, several fact phrasings per class. A test checks that no two inputs are identical once IDs are removed. |
| Class imbalance (3/3/2/2) | Classes rotate. Across a family, counts differ by at most 3 per field (order statuses are exactly 10 each). Every class appears in both calibration and test. |
| Ambiguous aliases (`sent`, `not_yet_paid`) | Aliases are whitespace-free identifiers, unique within a field. No alias contains another class's canonical label as a word (tested). |
| `quantity: 1.0` was accepted | `alias_paths_v1` (in `audit.py`, same PR) requires the reference's exact JSON type: `1.0 ≠ 1`, `1 ≠ true`. |
| One alias field gave little watermark capacity | Two alias fields in three families, plus one per item in the array family. |

The scoring metadata is not shown to the model. Its prompt contains the input, the task instruction (rules plus a neutral synonym note) and the schema.

## Known limitations for B to review

- The fact phrasings are C's drafts. B should review them for ambiguity, especially ticket priority (cues such as "work is slowed" vs "cannot work at all") and incident impact.
- `account_mixed` risk follows directly from `overdue_days`, so it tests rule application, not language understanding.
- Inputs are synthetic and template-based. Conclusions apply to these controlled tasks only.
- Candidate counts are design labels. Actual grammar-conditioned entropy must be measured from generation.
