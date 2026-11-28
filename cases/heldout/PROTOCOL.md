# Held-out test of ST02 (completion date announced → furniture tender): pre-registered protocol

Frozen on 28 Nov 2026, before the lead had seen any held-out outcome. The commit that adds this file is the time stamp;
the scorer (`score.py`) reads only `frozen_rule.json` and the raw case files.

## Why a second test
The dataset test of ST01 (`analysis/results/heldout_st01.md`) showed that fit-outs follow construction (11/20 within
36 months) but that a construction-anchored window does not beat a random window (6/20 vs 27% placebo). ST02 anchors on
a stated completion date instead. This test asks whether that gives a usable window, on cases nobody tuned the rule on.

## Cases (selection, done by two agents under the same instructions)
- Finnish public buildings; `t1_` schools and daycare, `t2_` other buildings (low-furniture assets excluded).
- Selected **by announcement only**: a public text published 2023-01-01 .. 2025-06-30 stating a planned completion or
  opening between 2025-01 and 2026-06. Proof-grade publication date (in-document or Wayback). Every project considered
  is logged in `candidates_log_t1.md` / `candidates_log_t2.md`; rejection is never based on the outcome.
- Known worked examples (Noodi, Ikaalinen, Mankala, Kauramäki, Neumarkt, Alter do Chão) are excluded.

## Frozen rule
- **Prediction date** (`made_as_of`): publication date of the selected completion statement. Later statements are not used.
- **Anchor**: last day of the stated period. Month → its last day; spring/kevät → 31 May; summer/kesä → 31 Aug;
  autumn/syksy → 30 Nov; winter/talvi Y–Y+1 → 28/29 Feb of Y+1; early year/alkuvuosi → 30 Apr; end of year/loppuvuosi,
  a bare year, or "during Y" → 31 Dec; H1 → 30 Jun; quarter → its last day; school start/autumn term/syyslukukausi → 31 Aug.
- **Primary window**: anchor − 14 months .. anchor + 3 months (inclusive). Source: p10..p90 of the dataset proxy
  calibration (`analysis/results/st02_calibration.md`: −13.5 .. +2.2 months, n = 12 pairs), rounded outward to whole
  months: the same p10..p90 rule the ST01 test used. This proxy is independent of these cases.
- **Secondary window**: anchor − 9 months .. anchor (the registry's ST02 hypothesis, committed in ed699d0 before this test).
- **Outcome**: the first furniture call (CPV 39*, a call for competition) from the buyer or a body procuring on its
  behalf whose title or description names the project or building. A prior-information notice or market consultation is
  reported as an early signal but is not the call.
- **Categories**: `hit` (call inside the window); `early` / `late` (call before / after it); `none` (no call found by
  28 Nov 2026). `framework` is a sub-label of `none` when the buyer had a furniture framework or DPS that existed on
  `made_as_of` (a call under it may be invisible in Hilma).

## Metrics (all reported, whatever they show)
1. Primary: hit rate in the primary window over all accepted cases, with a Wilson 95% interval.
2. Same for the secondary window.
3. Follow-on rate: share of cases with a matching furniture call by 28 Nov 2026.
4. Lead time: median days from `made_as_of` to the call, for followed cases, against the dataset's median bid window
   (30 days from call to deadline).
5. Baseline: hit rate of a window of the same length (17 months) placed at a uniformly random offset between
   `made_as_of` and `made_as_of` + 36 months (10,000 draws per case).
6. Sensitivity: rates excluding `framework` cases.

**Pass criterion (pre-registered):** the primary window is called useful if its hit rate is at least 50% and beats the
random-offset baseline by 15 percentage points or more. Otherwise we report it as not shown, as we did for ST01.
