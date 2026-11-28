# ST01 coverage: how many CPV 39 calls could the rule have flagged?

Script `analysis/st01_coverage.py`, numbers in `st01_coverage.json`. Dataset last notice 2026-11-26.

Definition: a CPV 39 call (tender with a CPV 39 code and no CPV 45 code, notice types prior_info/competition/award) counts as **flagged** if the same buyer (matcher_v3) has an eligible whole-building construction tender (CPV 4521x/45453/45454, known work type, not a pool/sports hall/depot/parking/bridge) published 20-1,100 days earlier whose title shares the matcher_v2 stems with the call.

| Group | CPV 39 calls | Flagged | Share | Median lead (earliest flag) | IQR |
|---|---|---|---|---|---|
| All | 633 | 53 | **8.4%** | **16.3 mo** (nearest flag 15.7) | 9.1-27.8 |
| Calls up to 2024 | 155 | 22 | 14.2% | 20.5 mo | 10.8-28.2 |
| Calls in 2025 | 52 | 11 | 21.2% | 28.3 mo | 12.5-35.0 |
| Calls in 2026 | 426 | 20 | 4.7% | 10.0 mo | 4.9-21.0 |
| Calls naming a building type in the title (school, hospital, library...) | 191 | 42 | 22.0% | 20.6 mo | 11.6-28.4 |
| Any whole-building notice (incl. unclear type, low-furniture assets) | 633 | 78 | 12.3% | 20.5 mo | 10.1-28.0 |
| Finland | 110 | 9 | 8.2% | 12.5 mo | 9.0-15.7 |
| Norway / France / Portugal | 77 / 62 / 33 | 13 / 9 / 6 | 17% / 15% / 18% | 27 / 25 / 21 mo | |
| Poland / Latvia | 37 / 33 | 0 / 0 | 0% | | |

## Reading
- About **1 in 12 CPV 39 calls** could have been flagged ahead of time by ST01; for calls that name a building type, about **1 in 5**. Median warning is 16 months (building-named calls 21 months).
- The 8.4% is a **floor** and understates the rule: (a) most 39 calls are generic supplies (cleaning, catering, framework restocking) with no building behind them; (b) the dataset samples construction notices thinly before Dec 2025, so 2026 calls, 67% of the base, mostly have their construction notice outside the data (flag share 4.7% in 2026 vs 14-21% before). The lead of the 2026 flags (10 months) is truncated by the same limit.
- Coverage is also bounded by the rule: it needs the same buyer, a repeated project word and a CPV 45 notice that sits in TED or the national portal. Projects bought by a different entity (central body, property company) are invisible.
- Not a precision figure: see `st01_recomputed.md` (18/20 matches correct).
