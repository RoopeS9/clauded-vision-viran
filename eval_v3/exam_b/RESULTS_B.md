# eval_v3 exam B results (PROTOCOL_B.md)

Run once on 29 Nov 01:59–02:01 Helsinki with the rules frozen at `668550b` (protocol and script committed first, `5b299a1`).
Data: `eval_v3/exam_b/results.json` (every unit, truth, predictions and reasons).

## Population
750 CPV 39 award notices 2023-01..2026-11 → 590 by practice buyers, 35 by central purchasing bodies, 96 not furniture by the frozen
filter, 3 set up the buyer's own framework/DPS → **26 purchases by exam buyers** (truth by the frozen labeller: **DPS 17, OPEN 9**).
They're mostly state agencies (Vaasa University 7, Customs 4, Defence Forces logistics 3, Criminal Sanctions Agency 3) plus Kajaani,
Siikajoki, Raisio vocational college, Somero, Satakunta wellbeing county, Aalto, Police, Fintraffic, University of Jyväskylä.

## Scores (n = 26, all scored)
| Predictor | Right | DPS precision | OPEN precision | Says "don't know" |
|---|---|---|---|---|
| **v3** (frozen) | **11/26** (42%, CI 26–61%) | 8/13 (0.62, CI 0.36–0.82) | 3/3 | 9 (+1 error) |
| v2 | 14/26 (54%, CI 35–71%) | 8/10 (0.80) | 6/6 | 9 (+1 error) |
| always-OPEN | 9/26 (35%, CI 19–54%) | – | 9/26 | 0 |

- **Pre-registered criterion (1):** v3 DPS precision ≥ 0.6 with ≥ 5 predictions: **8/13 = 0.62, pass** (barely; the interval is wide).
  Framework call-offs: 0 predictions, not testable (published purchases rarely are framework call-offs).
- **v3 beats always-OPEN (11 vs 9) but loses to v2 (14).**
- **One error:** Hilma answered 503 for one unit (Fintraffic); exam B has no retry, so it counts as wrong for both rules. Not re-run.

## Why v3 lost to v2 (read after the run; the rules were not changed)
- **3 of the gap:** the Defence Forces' bed and military-furniture purchases were open calls; v3's past-call-off step looks for *any*
  call-off in the last 4 years and found a 2022 DPS order, while v2 follows the *last* purchase. On practice buildings the two
  settings gave identical scores (TRAIN.md), so the choice was untested; exam B says "last" is safer for buyers that mix routes.
- **Kajaani's own school-furniture DPS** (2020–2024) was active a year before an upper-secondary furniture purchase that went to an
  open call: both rules said DPS.
- **9 "don't know"** for both: first-ever DPS call-offs by buyers with no furniture history in Hilma (Customs, Vaasa University's
  first orders, Raisio). A route rule that reads the buyer's history can't see a first purchase.
- **Coverage:** of the 6 "yes", 2 were DPS call-offs and 4 open calls (all 4 the Defence Forces and Kajaani cases above); of the 19
  "possible", 14 were DPS call-offs.
