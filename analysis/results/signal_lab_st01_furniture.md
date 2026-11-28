# Signal lab: Construction notice -> fit-out call (furniture and other fit-out) (`st01_furniture`)

Registry status of the idea: **calibrated**. Frozen spec hash `05c7a726dde943b4` (`signal_lab_st01_furniture_frozen.json`, written before the test split was scored). Dataset ends 2026-11-26.

**Hypothesis.** When a buyer publishes a whole-building construction notice for a furniture-relevant building (new build, extension or renovation), the same buyer later publishes a fit-out call (CPV 39, 30, 32, 33, 37, 38, 44) for the same project, inside a window learned from earlier buildings.

## Setup
- Alert (trigger): prior_info, competition, award notices, CPV ['4521', '45453', '45454'], work type ['new build', 'extension', 'renovation']; anchor = notice_date.
- Follow-on: prior_info, competition, award notices, CPV ['39', '30', '32', '38', '33', '44', '37']; linkage = same buyer (matcher v3); strict level adds the title-token project rule.
- Horizon: 20..1100 days from the anchor. Primary linkage: **project**.
- Train: anchors earliest..2021-12-31 (n=41 alerts).
- Test: anchors 2022-01-01..2023-11-22 (windows closed by the dataset end; latest closed anchor 2023-11-22).
- **Frozen window: 256..943 days (8.4..31.0 months) from the anchor** (fitted p10..p90 of the first matched lag on train alerts). Stated likelihood on train: 20/41 = 49%.

## What can be scored
The dataset yields 356 alerts in all. 20 are scored; 0 more are in the test period but excluded (reasons below); 41 precede the test period (used for fitting, or not at all when the window is fixed); **295 are right-censored: their windows close after the dataset end (2026-11-26), so they cannot be scored yet** (by anchor year: 2023: 2, 2024: 23, 2025: 54, 2026: 216).

## Headline (test split, frozen window)
Test candidates 20; scored 20.

| Metric | Value |
|---|---|
| Alerts (n) | 20 (from 16 distinct buyers; alerts of one buyer are not independent) |
| Precision: alerts followed by a matching tender inside the window | **6/20 = 30%** (Wilson 15-52%) |
| Recall (coverage): all follow-on tenders in the test period that an alert foresaw | 8/4120 = 0% (Wilson 0-0%) |
| Recall among buyers we alerted: their follow-on tenders that an alert foresaw | 8/58 = 14% (Wilson 7-25%) |
| Median lead time, alert to follow-on tender (hits) | 858 d = 28.2 mo (bootstrap 399-870 d) |
| Placebo A: same-width window at a random offset | 27% |
| Placebo B: alert paired with a random other buyer | 0% |
| Simulated p(placebo A >= observed hits) | 0.48 |
| Variant: first matched follow-on (not any) inside the window | 6/20 |
| Calibration: stated on train vs observed on test | 49% vs 30% |

**Verdict: the window does NOT clearly beat the placebos (random-offset p>=0.05, or not >2x the shuffled-buyer control). Treat the timing as unproven; the linkage evidence is in placebo B.**

## Tuning table (descriptive, not pre-registered: same test alerts, other knob settings)
The row marked * is the frozen primary. Precision = alerts with a follow-on in the window; recall = follow-on tenders foreseen; placebo = same-width random-offset window.

| Linkage | Window (days) | Alerts | Precision (Wilson) | Recall, alerted buyers | Recall, all | Median lead | Placebo A | Placebo B |
|---|---|---|---|---|---|---|---|---|
| buyer only | IQR (p25..p75) 348..851 | 20 | 3/20 = 15% (5-36%) | 7/58 = 12% | 7/4120 = 0% | 568 d | 28% | 6% |
| buyer only | p10..p90 256..943 | 20 | 8/20 = 40% (22-61%) | 20/58 = 34% | 20/4120 = 0% | 767 d | 35% | 10% |
| buyer only | full horizon (20..1100) 20..1100 | 20 | 12/20 = 60% (39-78%) | 44/58 = 76% | 44/4120 = 1% | 858 d | 60% | 26% |
| same project | IQR (p25..p75) 348..851 | 20 | 1/20 = 5% (1-24%) | 1/58 = 2% | 1/4120 = 0% | 492 d | 19% | 0% |
| same project* | p10..p90 256..943 | 20 | 6/20 = 30% (15-52%) | 8/58 = 14% | 8/4120 = 0% | 858 d | 27% | 0% |
| same project | full horizon (20..1100) 20..1100 | 20 | 11/20 = 55% (34-74%) | 12/58 = 21% | 12/4120 = 0% | 867 d | 55% | 0% |

Recall is measured on one fixed set of follow-on tenders (all in the test period; and those of the buyers we alerted), so rows are comparable. Placebo B draws the other buyer from buyers that have any follow-on notice, so it is an upper-side control. Windows reaching before the dataset covers the source give a floor for precision.

### What to turn
- For fewer false negatives (missed follow-on tenders), widen the window to full horizon (20..1100) (recall 14% -> 21%; precision 30% -> 55%, placebo 27% -> 55%) or loosen linkage from same-project to buyer-only (recall 14% -> 34%; precision 30% -> 40%, placebo 27% -> 35%). Cost: more alerts that fire without a matching tender, and each extra point of precision gained that the placebo also reaches is not real.
- For fewer false positives (alerts with no follow-on), narrow the window to IQR (p25..p75) (precision 30% -> 5%, recall 14% -> 2%). Cost: recall falls, so more follow-on tenders are missed.

## Reading guide
- A **false positive** is an alert with no matching tender inside the window; a **false negative** is a follow-on tender that no alert foresaw.
- Misses count. The window, linkage and split were fixed before scoring; the tuning table only shows what other settings would have done.
