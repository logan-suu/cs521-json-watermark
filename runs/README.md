# Published runs

| Run ID | Method | Data | Seed | Status |
| --- | --- | --- | --- | --- |
| [pilot-no-watermark-seed42](pilot-no-watermark-seed42/) | Original unwatermarked pilot | 20 pilot inputs, two schema families | 42 | Producer checks passed; no separate manual acceptance recorded for this historical pilot |
| [pilot-no-watermark-v02-seed42](pilot-no-watermark-v02-seed42/) | v0.2 paired unwatermarked control | The same 20 pilot inputs | 42 | Automated verification passed; no separate manual acceptance recorded for this historical pilot |
| [pilot-kgw-v02-seed42](pilot-kgw-v02-seed42/) | v0.2 standard KGW, gamma=0.25, delta=2 | The same 20 pilot inputs | 42 | Automated verification passed; no separate manual acceptance recorded for this historical pilot |
| [development-no-watermark-v03-seed42](development-no-watermark-v03-seed42/) | v0.3 unwatermarked | 10 development inputs × three constraint levels | 42 | Independently verified and accepted by B |
| [development-kgw-v03-seed42](development-kgw-v03-seed42/) | v0.3 standard KGW | The same 30 pairs | 42 | Independently verified and accepted by B |
| [development-entropy-kgw-v03-tau010-seed42](development-entropy-kgw-v03-tau010-seed42/) | v0.3 entropy-aware KGW, tau=0.1 | The same 30 pairs | 42 | Independently verified and accepted by B |

Each run directory preserves raw results, configuration, summaries, and handoff checksums. Keep published directories immutable; create a new directory when parameters or data change.

B's acceptance applies to the three development batches (90 outputs in total); see the [acceptance record](../docs/handoffs/development-v1.md). The older pilots remain historical integration checks. No formal detector, calibrated TPR/FPR evaluation, or formal experiment is complete yet.
