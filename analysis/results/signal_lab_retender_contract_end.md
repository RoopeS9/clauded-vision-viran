# Signal lab: Contract end date -> same-buyer, same-division re-tender (`retender_contract_end`)

Registry status of the idea: **hypothesis**. Frozen spec hash `1f406787ad001d20` (`signal_lab_retender_contract_end_frozen.json`, written before the test split was scored). Dataset ends 2026-11-26.

**Hypothesis.** A buyer who has awarded a contract that ends on date E publishes a new call in the same CPV division, inside a window around E (typically some months before it). The end date is read from award lots (contract_end, or contract_start + duration). The window is a stated PRIOR (-180..+90 days around the end), not fitted: the dataset has no contract end dates before 2026 to train on.

## Setup
- Alert (trigger): award notices, CPV any; anchor = contract_end.
- Follow-on: competition, prior_info notices, CPV any; linkage = same buyer (matcher v3), same CPV division; strict level adds the title-token project rule.
- Horizon: -365..90 days from the anchor. Primary linkage: **buyer**.
- Train: none (window fixed in the spec).
- Test: anchors 2025-12-01..2026-08-28 (windows closed by the dataset end; latest closed anchor 2026-08-28).
- **Frozen window: -180..90 days (-5.9..3.0 months) from the anchor** (fixed in spec (a pre-registered prior, not fitted on data)).

## What can be scored
The dataset yields 1515 alerts in all. 38 are scored; 26 more are in the test period but excluded (reasons below); 6 precede the test period (used for fitting, or not at all when the window is fixed); **1445 are right-censored: their windows close after the dataset end (2026-11-26), so they cannot be scored yet** (by anchor year: 2026: 133, 2027: 575, 2028: 405, 2029: 103, 2030: 135, 2031: 42, 2032: 12, 2033: 7, 2034: 9, 2035: 5, 2036: 10, 2037: 4, 2038: 1, 2040: 2, 2048: 1, 3036: 1).

## Headline (test split, frozen window)
Test candidates 64; scored 38. Excluded: 3 alert published after its window closed. Excluded: 23 left-censored (window opens before the dataset covers this source).

| Metric | Value |
|---|---|
| Alerts (n) | 38 (from 27 distinct buyers; alerts of one buyer are not independent) |
| Precision: alerts followed by a matching tender inside the window | **11/38 = 29%** (Wilson 17-45%) |
| Recall (coverage): all follow-on tenders in the test period that an alert foresaw | 11/7717 = 0% (Wilson 0-0%) |
| Recall among buyers we alerted: their follow-on tenders that an alert foresaw | 11/41 = 27% (Wilson 16-42%) |
| Median lead time, alert to follow-on tender (hits) | 106 d = 3.5 mo (bootstrap 28-133 d) |
| Placebo A: same-width window at a random offset | 13% |
| Placebo B: alert paired with a random other buyer | 6% |
| Simulated p(placebo A >= observed hits) | 0.00 |
| Variant: first matched follow-on (not any) inside the window | 11/38 |

**Verdict: the window beats both placebos (p<0.05).**

## Tuning table (descriptive, not pre-registered: same test alerts, other knob settings)
The row marked * is the frozen primary. Precision = alerts with a follow-on in the window; recall = follow-on tenders foreseen; placebo = same-width random-offset window.

| Linkage | Window (days) | Alerts | Precision (Wilson) | Recall, alerted buyers | Recall, all | Median lead | Placebo A | Placebo B |
|---|---|---|---|---|---|---|---|---|
| buyer only | frozen window, middle half -112..22 | 38 | 7/38 = 18% (9-33%) | 6/41 = 15% | 6/7717 = 0% | 103 d | 7% | 2% |
| buyer only* | frozen window -180..90 | 38 | 11/38 = 29% (17-45%) | 11/41 = 27% | 11/7717 = 0% | 106 d | 13% | 6% |
| buyer only | full horizon (-365..90) -365..90 | 38 | 11/38 = 29% (17-45%) | 11/41 = 27% | 11/7717 = 0% | 106 d | 29% | 6% |
| same project | frozen window, middle half -112..22 | 38 | 7/38 = 18% (9-33%) | 6/41 = 15% | 6/7717 = 0% | 103 d | 7% | 0% |
| same project | frozen window -180..90 | 38 | 10/38 = 26% (15-42%) | 10/41 = 24% | 10/7717 = 0% | 104 d | 13% | 0% |
| same project | full horizon (-365..90) -365..90 | 38 | 10/38 = 26% (15-42%) | 10/41 = 24% | 10/7717 = 0% | 104 d | 26% | 0% |

Recall is measured on one fixed set of follow-on tenders (all in the test period; and those of the buyers we alerted), so rows are comparable. Placebo B draws the other buyer from buyers that have any follow-on notice, so it is an upper-side control. Windows reaching before the dataset covers the source give a floor for precision.

### What to turn
- For fewer false negatives (missed follow-on tenders), widen the window to full horizon (-365..90) (recall 27% -> 27% - no gain on this data; precision 29% -> 29%, placebo 13% -> 29%). Cost: more alerts that fire without a matching tender, and each extra point of precision gained that the placebo also reaches is not real.
- For fewer false positives (alerts with no follow-on), narrow the window to frozen window, middle half (precision 29% -> 18%, recall 27% -> 15%) or require the same project (title tokens) as well as the same buyer (precision 29% -> 26%, recall 27% -> 24%). Cost: recall falls, so more follow-on tenders are missed.

## Diagnostic: contract end vs end incl. maximum renewals (exploratory)
3 of the 38 scored alerts carry a maximum-renewals value that moves the end date. Same frozen window, anchor = base end: 0/3 = 0% (Wilson 0-56%); anchor = end with max renewals: 0/3 = 0% (Wilson 0-56%)

## Reading guide
- A **false positive** is an alert with no matching tender inside the window; a **false negative** is a follow-on tender that no alert foresaw.
- Misses count. The window, linkage and split were fixed before scoring; the tuning table only shows what other settings would have done.
