# Signal lab: from a customer's idea to a pre-registered backtest

`python signal_lab.py signals/<id>.yaml --dataset <notices.parquet>` (about 2 s). Code: `signal_lab.py`; specs: `signals/*.yaml`; tests: `tests/test_signal_lab.py`.

## How an idea travels
1. **Hypothesis.** The customer says it in a sentence ("when X appears, buyer B tenders Y within N months"). We write it as a spec: trigger (notice types, CPV prefixes, optional title regex / work type), follow-on (types, CPV), linkage (same buyer via matcher v3; optional same-project title-token rule; optional same CPV division), horizon cap, window (fitted p10..p90 on a train split, or fixed), train/test dates. Registry status starts as `hypothesis`.
2. **Lab backtest.** The lab fits the window on train only, writes `analysis/results/signal_lab_<id>_frozen.json` (spec, window, sha256) *before* it scores the test split, refuses test periods whose windows have not closed by the dataset end (and alerts whose window starts before the source is covered), then reports alerts, precision, recall, median lead time, two placebos (random-offset window, shuffled buyer), Wilson CIs and a tuning table. A changed spec or dataset makes the frozen hash mismatch and the run is refused unless `--refreeze` (old hash kept).
3. **Registry entry.** If the window beats both placebos on the test split, add it to `schema/signal_types.yaml` as `calibrated` with the lab numbers as `lag.source`. If not, keep `hypothesis` and state the horizon rather than a date (as for ST01).
4. **Frozen -> held-out -> verifier.** The frozen file is the pre-registration. Later dated cases use that window; `verify.py` refuses to score a `test` case whose signal is still `hypothesis`, and checks every quote against its source.

## Measured today (test split, frozen window, dataset end 2026-11-26)
| Signal | Alerts | Precision (Wilson) | Placebo A / B | Recall (alerted buyers / all) | Median lead |
|---|---|---|---|---|---|
| `st01_furniture` (project link, 8.4-31 mo) | 20 | 6/20 = 30% (15-52%) | 27% / 0% | 14% / 0.2% | 28 mo |
| `medical_equipment` (buyer link, prior 5-12 mo) | 4 | 1/4 = 25% (5-70%) | 0% / 64% | 1 of 1 / 0.1% | 12 mo |
| `retender_contract_end` (buyer + division, prior -6..+3 mo around the end) | 38 | 11/38 = 29% (17-45%) | 13% / 6% | 27% / 0.1% | 3.5 mo |

`st01_furniture` reproduces `heldout_st01.md` exactly (same window 255.5-943 d, 6/20, placebo 27%, buyer-only 8/20); the lab adds recall and the tuning table. ST01 and medical do not beat their placebo with confidence; medical has only 4 scoreable alerts (12 test-period alerts, 8 left-censored, 48 still open). Retender beats both placebos (p<0.01) but on 27 buyers and a stated prior, not a fitted window: contract ends in the data are 2026-2030, so nothing can be fitted, and 1,445 of 1,515 alerts have windows still open. It is a first look, not proof. Ends with max renewals (3 alerts) are too few to tell.

## Tuning guide (what to turn, ST01 numbers; recall = follow-ons of alerted buyers foreseen)
- **Fewer false negatives:** loosen linkage from same-project to buyer-only (recall 14% -> 34%, precision 30% -> 40%, placebo 27% -> 35%) or widen to the full 36-month horizon (recall 21%, precision 55% but placebo 55%: no real gain). Cost: more alerts that are really just "this buyer buys things".
- **Fewer false positives:** narrow to the IQR (precision 30% -> 5%, recall 14% -> 2%: too narrow) or require the same project (buyer-only 40% hits but 10% for a random buyer; same-project 0% for a random buyer). Cost: recall.
- Rule of thumb: *loosen* linkage, never the window, to catch more; *tighten* linkage, never the window, to cut noise. A window wider than the spread of lags buys precision only against a placebo that gains equally. Retender: the middle half of the window loses half the hits (18% vs 29%); widening to -12 months changes nothing because the dataset lacks pre-Dec-2025 calls.
- Per the judges, FNs weigh more than FPs: start with buyer-only linkage and the p10..p90 window, and report the same-project subset as "high confidence".

## Limits
Recall over all follow-on tenders is tiny by construction (a signal covers a sliver of all demand); read recall among alerted buyers. Alerts of one buyer are not independent. TED history starts Dec 2025, so earlier follow-ons are mostly unseen. Back-filling award end dates from the TED API would make re-tender scoreable.
