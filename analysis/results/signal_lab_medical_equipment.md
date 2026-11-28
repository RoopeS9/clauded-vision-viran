# Signal lab: Whole-building health construction -> medical-equipment call (CPV 331) (`medical_equipment`)

Registry status of the idea: **hypothesis**. Frozen spec hash `612b26b4cfcc5b86` (`signal_lab_medical_equipment_frozen.json`, written before the test split was scored). Dataset ends 2026-11-26.

**Hypothesis.** When a buyer's first whole-building construction notice is for a health building (hospital, clinic, health centre), the same buyer publishes a medical-equipment call (CPV 331, not consumables 3314) afterwards, inside a window learned from earlier buildings.

## Setup
- Alert (trigger): competition, award notices, CPV ['4521', '45453', '45454'], title /hospital|sairaala|terveys|health|klinik|clinic|sykehus|sykehjem|sjukhus|vårdcentral|ospedal|hôpital|hopital|ziekenhuis|szpital|spital|krankenhaus|lääkäri|poliklin|centre hospitalier|\bchu\b|\bchr\b|salud|sanit|saude|saúde/; anchor = notice_date.
- Follow-on: competition notices, CPV ['331']; linkage = same buyer (matcher v3); strict level adds the title-token project rule.
- Horizon: 20..365 days from the anchor. Primary linkage: **buyer**.
- Train: none (window fixed in the spec).
- Test: anchors 2025-01-01..2025-11-26 (windows closed by the dataset end; latest closed anchor 2025-11-26).
- **Frozen window: 150..365 days (4.9..12.0 months) from the anchor** (fixed in spec (a pre-registered prior, not fitted on data)).

## What can be scored
The dataset yields 72 alerts in all. 4 are scored; 8 more are in the test period but excluded (reasons below); 12 precede the test period (used for fitting, or not at all when the window is fixed); **48 are right-censored: their windows close after the dataset end (2026-11-26), so they cannot be scored yet** (by anchor year: 2025: 2, 2026: 46).

## Headline (test split, frozen window)
Test candidates 12; scored 4. Excluded: 8 left-censored (window opens before the dataset covers this source).

| Metric | Value |
|---|---|
| Alerts (n) | 4 (from 4 distinct buyers; alerts of one buyer are not independent) |
| Precision: alerts followed by a matching tender inside the window | **1/4 = 25%** (Wilson 5-70%) |
| Recall (coverage): all follow-on tenders in the test period that an alert foresaw | 1/1207 = 0% (Wilson 0-0%) |
| Recall among buyers we alerted: their follow-on tenders that an alert foresaw | 1/1 = 100% (Wilson 21-100%) |
| Median lead time, alert to follow-on tender (hits) | 363 d = 11.9 mo |
| Placebo A: same-width window at a random offset | 0% |
| Placebo B: alert paired with a random other buyer | 64% |
| Simulated p(placebo A >= observed hits) | 0.02 |
| Variant: first matched follow-on (not any) inside the window | 1/4 |

**Verdict: only 4 scoreable alerts; too few for a verdict. The numbers are descriptive and the intervals are wide.**

## Tuning table (descriptive, not pre-registered: same test alerts, other knob settings)
The row marked * is the frozen primary. Precision = alerts with a follow-on in the window; recall = follow-on tenders foreseen; placebo = same-width random-offset window.

| Linkage | Window (days) | Alerts | Precision (Wilson) | Recall, alerted buyers | Recall, all | Median lead | Placebo A | Placebo B |
|---|---|---|---|---|---|---|---|---|
| buyer only | frozen window, middle half 204..311 | 4 | 0/4 = 0% (0-49%) | 0/1 = 0% | 0/1207 = 0% | - | 0% | 34% |
| buyer only* | frozen window 150..365 | 4 | 1/4 = 25% (5-70%) | 1/1 = 100% | 1/1207 = 0% | 363 d | 0% | 64% |
| buyer only | full horizon (20..365) 20..365 | 4 | 1/4 = 25% (5-70%) | 1/1 = 100% | 1/1207 = 0% | 363 d | 25% | 66% |
| same project | frozen window, middle half 204..311 | 4 | 0/4 = 0% (0-49%) | 0/1 = 0% | 0/1207 = 0% | - | 0% | 0% |
| same project | frozen window 150..365 | 4 | 1/4 = 25% (5-70%) | 1/1 = 100% | 1/1207 = 0% | 363 d | 0% | 0% |
| same project | full horizon (20..365) 20..365 | 4 | 1/4 = 25% (5-70%) | 1/1 = 100% | 1/1207 = 0% | 363 d | 25% | 0% |

Recall is measured on one fixed set of follow-on tenders (all in the test period; and those of the buyers we alerted), so rows are comparable. Placebo B draws the other buyer from buyers that have any follow-on notice, so it is an upper-side control. Windows reaching before the dataset covers the source give a floor for precision.

### What to turn
- For fewer false negatives (missed follow-on tenders), widen the window to full horizon (20..365) (recall 100% -> 100% - no gain on this data; precision 25% -> 25%, placebo 0% -> 25%). Cost: more alerts that fire without a matching tender, and each extra point of precision gained that the placebo also reaches is not real.
- For fewer false positives (alerts with no follow-on), narrow the window to frozen window, middle half (precision 25% -> 0%, recall 100% -> 0%) or require the same project (title tokens) as well as the same buyer (precision 25% -> 25%, recall 100% -> 100%). Cost: recall falls, so more follow-on tenders are missed.

## Reading guide
- A **false positive** is an alert with no matching tender inside the window; a **false negative** is a follow-on tender that no alert foresaw.
- Misses count. The window, linkage and split were fixed before scoring; the tuning table only shows what other settings would have done.
