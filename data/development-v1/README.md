# Synonym-choice development set v1

Ten independent order inputs, each with strong/medium/weak versions, produce 30 prompt–schema pairs. There is one schema family, and every sample has `split=development`; none belongs to the formal calibration or test sets.

B (Haiyue Liu / `Heyweol`) independently accepted the 90 generated outputs and audited the data and scorer. See the [development handoff](../../docs/handoffs/development-v1.md) for the acceptance evidence and remaining data-design limitations. Acceptance of this development batch does not freeze the formal data design.

| Version | Allowed expressions per status | Total expressions in the schema |
| --- | --- | --- |
| strong | 1 | 4 |
| medium | 4 | 16 |
| weak | 8 | 32 |

The three versions preserve the input, business-field reference answers, fields, order, and task instructions. Only the candidate set for `status_text` changes. Different samples reuse the same three schemas. Each schema includes every order ID, every status category, and the expressions for each category; it is not narrowed to a sample's correct answer.

- `samples.jsonl`: `input_id` joins the three versions of one input; `sample_id` uniquely identifies a pair; `schema_id` points to its schema file.
- `reference`: business fields and one canonical expression, used for exact-match counts.
- `scoring`: the controlled task's approved synonym groups, audited by B. The generation prompt includes neither this scoring metadata nor the reference answer; the model sees the input, shared task instruction, and corresponding schema.
- `semantic_correct`: the output passes the schema, all business fields are correct, and its expression belongs to the approved group for the correct status. A noncanonical expression can still be correct; an expression from another status category fails even if it is schema-legal.
- `reference_exact_match`: exact equality with the canonical reference object. This separate metric is not the accuracy of all acceptable synonymous answers.

This version uses whitespace-free labels such as `payment_received`, following the existing zero-whitespace grammar policy. Whitespace and key order are not watermark carriers. Candidate counts are design labels; actual entropy must be measured from the generation distribution.

The data are generated deterministically by `PYTHONPATH=src .venv-review/bin/python -m json_watermark_pilot prepare-development`. Conflicting existing contents cannot be overwritten; changes require a new data version.
