# ST02 calibration proxy

Script `analysis/st02_calibration.py`, numbers in `st02_calibration.json`. Dataset last notice 2026-11-26.

## Method
- Planned completion proxy E = latest `contract_end` over a construction tender's lots (else `contract_start` + duration, else `ted_fields.duration_end`). Construction = any tender with a CPV 45 code; frameworks and maintenance titles excluded.
- Outcome = first same-project **CPV 39** call from the same buyer (matcher_v3, 20-1,100 days after the construction notice), measured as (call date - E) in months. Negative = call before completion. ST02's hypothesis is a call 0-9 months before completion, i.e. -9 to 0.
- Split: construction notice published up to 2026-03-31 (train) vs after (test), because contract end dates exist almost only on 2025-26 notices.

## Result: the data is too thin to calibrate
- 266 construction tenders have a completion proxy (216 are 2026 notices). **Only 12 have a matched CPV 39 call** (about 9 distinct projects: Karmsund x2, Coburg x2, Amplonius x2, others single), and only 5 of the 12 are whole-building notices.
- Of 26 construction tenders whose proxy completion date has already passed, 4 have a matched CPV 39 call.

| Months relative to completion (negative = before) | n | p10 | p25 | median | p75 | p90 |
|---|---|---|---|---|---|---|
| All matched | 12 | -13.5 | -10.2 | -3.4 | -0.1 | +2.2 |
| Train (notice <= 2026-03-31) | 4 | -13.5 | -2.9 | -2.1 | -1.4 | +2.2 |
| Test (notice after) | 8 | -12.4 | -10.2 | -6.4 | -0.1 | +1.0 |
| Whole-building notices only | 5 | -13.5 | -3.8 | -1.4 | -0.1 | +2.7 |
| Finland | 1 | -12.4 (Alakylä school: call 378 days before the proxy end) | | | | |

Read-outs: 9 of 12 calls came **before** the proxy completion; 5 of 12 (42%) fall inside the hypothesised 0-9 months before; 4 came more than 9 months earlier (-24.4, -13.5, -12.4, -10.2); 3 came after (+1.0, +2.2, +2.7 months). Quartiles of a 4-case train split are not percentiles; the table is a sanity check, not a calibration.

## Why it can't be taken at face value
1. **Right-censoring:** calls after completion that have not happened yet are missing, so observed lags skew early. The dataset ends 2026-11-26 and most proxy completion dates are in 2027-28.
2. **The proxy is not the stated opening date.** Contract end of a trade package (plastering, electrical) is earlier than building completion; of the 12, only 5 are whole-building.
3. **n is about 9 projects**, mostly Germany; Finland n=1. No Finland-only cut is possible.
4. The ST02 clock is about when a *public statement* of completion appears; here we measure a contract field. Different signal, same destination.

## Verdict and proposed registry change
Evidence is consistent with "the call comes shortly before completion" (median about 3 months before, 8 of 12 calls between 14 months before and completion) but too thin to claim a calibrated window. Keep `hypothesis`, widen the stated window to 0-14 months before completion, and keep the verifier's refusal to score ST02 as `test` until a bigger sample exists.

```yaml
ST02:
  status: hypothesis          # calibration attempted 28 Nov 2026, n=12 matched pairs (~9 projects); not enough to promote
  lag:
    months_before_completion: [0, 14]      # was [0, 9]; 5 of 12 calls fell in 0-9, 8 of 12 in 0-14 months before completion, 3 after
    observed: { n: 12, p10: -13.5, p25: -10.2, median: -3.4, p75: -0.1, p90: 2.2, unit: "months relative to contract_end (negative = before)" }
    source: "Viran dataset notices.parquet: first same-project CPV 39 call vs latest lot contract_end of the construction tender (matcher_v3). Right-censored, ~9 projects, 5 whole-building. Finland n=1. Hypothesis until n>=30 projects."
```
