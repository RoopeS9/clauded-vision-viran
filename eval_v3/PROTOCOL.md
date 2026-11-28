# eval_v3 protocol: route, coverage and re-tender prediction for building fit-outs

Written and committed **before any test building or test re-tender is investigated**. The commit that adds this file is the
time stamp. The rules themselves are developed on train only and frozen in git under the tag **`eval_v3-frozen`** before the
single test run. Nothing in `route_test/` or `cases/heldout/` is edited; they are history.

## Question
For a Finnish public building being built or renovated, can we say a year before completion **through which door its loose
furniture will be bought**, whether an existing framework or DPS **covers** that buyer, and **when a buyer's own furniture
framework will be re-tendered**?

## Units
1. **Building units** (`units.json`): Finnish schools, daycares, libraries, health/hospital, care and rescue buildings with a
   stated or noticed completion between 2023-01 and 2026-10, found from Hilma construction notices (CPV 45, whole-building or a
   building word), plus the 29 held-out buildings. Each unit has owner IDs and, where verified, user IDs (e.g. Senaatti + the
   hospital; Suomen Yliopistokiinteistöt + the university; a municipality + the wellbeing county for a fire station).
   **Prediction date = completion − 12 months.** Only evidence published by that date may be used by a predictor.
2. **Re-tender units** (`retender_units.json`): a buyer's own furniture framework or DPS whose contract period ends 2024-01..2026-10.
   Prediction date = end − 12 months.

## Split (no contamination)
- Route is a buyer habit, so the split is **by buyer**: a business ID is **test** iff `int(sha1(id), 16) % 3 == 0`, else train.
- **Forced into train** (`forced_train.json`): every buyer we have already studied: the 29 held-out buildings (incl. the 18
  silent ones), the 9 buildings in `route_test/framework_check.md`, the buyers of the 98 route-test purchases, and every live and
  replay project.
- A building unit is test iff its primary buyer is test and none of its IDs is forced-train. Straddling units are logged.
- The population was built from construction notices only; nobody looked at a test unit's furniture outcome before the freeze.

## Ground truth (same for train and test)
Sources, in this order: (1) Hilma calls, awards and DPS call-offs for the owner and user IDs, with parent-notice resolution
(`eval_v3/pipeline.py`); (2) officeholder decisions and board minutes (paatokset.hel.fi API, CloudNC by site; Tweb and Dynasty
keep only recent decisions, noted per unit); (3) purchase-invoice open data (avoindata "ostolaskut", tutkihankintoja); (4) news
and supplier references. Every label carries its evidence (URL, date, verbatim quote, whether the document was opened).

| Label | Meaning |
|---|---|
| `OPEN` | the buyer's own competition for this building's furniture (incl. a building-specific open call under its own name) |
| `DPS` | a call-off under a dynamic purchasing system |
| `FRAMEWORK_CALL_OFF` | a call-off / mini-competition under a framework (own, joint or central) |
| `INSIDE_CONSTRUCTION_CONTRACT` | furniture inside the construction contract ("kalusteineen") |
| `LEASE_OR_LIFECYCLE` | leased building or life-cycle (elinkaari/leasing) contract that includes or bypasses the furniture purchase |
| `USER_BOUGHT` | the user organisation (not the owner) bought it, route otherwise unknown |
| `SMALL_DIRECT` | a direct purchase under the threshold |
| `NOT_YET` | no purchase yet and the building isn't finished / furnished yet |
| `UNKNOWN` | searched, not found. Allowed. Never replaced by a guess |

A unit may carry several purchases (e.g. lots); the **label is the route of the main loose-furniture purchase** (largest value, or
first if values are unknown); the others are listed.

## Predictors (all run as of the prediction date)
- **Baseline:** always `OPEN`.
- **v2** (`route_test/route_predict.predict`, frozen 00aca4c), with the leakage fixes of `eval_v3/pipeline.py`.
- **v3** (developed on train, frozen at `eval_v3-frozen`): v2's own-system and past-purchase steps, plus (a) the joint and central
  framework step v1 had, counted only with evidence that this buyer used it (a past call-off, or the buyer named in the framework
  notice); (b) silent-reason rules: an active framework → `FRAMEWORK_CALL_OFF`, "elinkaari"/"leasing" in the construction notice →
  `LEASE_OR_LIFECYCLE`, "kalusteineen" in the construction scope → `INSIDE_CONSTRUCTION_CONTRACT`; (c) `UNKNOWN` when nothing applies.
- **Coverage check** (frozen with v3): every active framework or DPS covering this buyer, this product and this date (own, joint,
  central) with holders and expiry → `covered: yes` (with evidence of use) / `possible` (exists, no evidence of use) / `no`.
- **Re-tender timing** (frozen with v3): predicted call window = framework end − lag, the lag calibrated on train re-tender units.

## Metrics (reported with n, failures kept)
1. Per predicted class: precision (right / predicted), with counts. Truth `UNKNOWN` and `NOT_YET` units are reported separately
   and excluded from precision denominators (shown, not hidden).
2. Coverage of commitment: share of units where the predictor committed (not `UNKNOWN`), and share of `UNKNOWN` predictions.
3. Coverage-check accuracy: `covered yes / possible / no` against what happened (a call-off under a covering system counts as yes).
4. Re-tender timing: share of re-tender calls inside the predicted window (and how early/late the misses were).
5. Silent buildings (no named open call): how many get the right reason label, against always-`OPEN`.
6. v3 against v2 and against always-`OPEN`, on the same units.

**Pass criteria (fixed now):** (1) v3's precision on its committed `DPS` and `FRAMEWORK_CALL_OFF` predictions is at least 0.6 each
(if it makes at least 5 of them); (2) v3 explains more silent test buildings correctly than always-`OPEN`; (3) re-tender windows
contain at least half of the observed re-tender calls. Results are reported whatever they show.

## One test run
After the tag, `eval_v3/run_test.py` runs once on test units. Test truths are then investigated with the same sources and labels.
If anything is changed after the test run, both results are reported.

## Population as frozen (Priority 2, committed before any test investigation)
- **Building units:** 134 (`units.json`): **109 train, 25 test**. Train: school 68, daycare 22, other 6, health 4, rescue 4, library 3,
  care home 2; test: school 11, daycare 5, rescue 4, care home 3, health 2. Built from 23,602 Hilma CPV 45* notices (2020-06..2025-10)
  plus the 29 held-out buildings (forced train). Completion basis: date in notice text, eForms contract-period end, start + duration,
  duration from publication (weak, ±3 months), web news (5 test units), held-out stated completion. 484 candidate projects had no
  completion date and were dropped (the population leans towards projects that publish dates). One candidate (Sorrila, Valkeakoski)
  was dropped because a search result showed a furniture reference page; nothing else about outcomes was seen.
- **Forced-train buyers:** 76 business IDs (`forced_train.json`). No unit straddles the split.
- **Re-tender units:** 126 (`retender_units.json`): **114 train, 12 test** (73 DPS, 53 frameworks); 48 end dates assumed as
  publication + 4 years (5 of the 12 test ones).
- **Thin test set:** 25 building units and 12 re-tender units; every test number is reported with n and an interval.
- Details: `population.md`.
