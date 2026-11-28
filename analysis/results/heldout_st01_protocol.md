# Held-out test of ST01: pre-registration

Written 28 Nov 2026, **before** the test split was scored. Frozen parameters are in `heldout_st01_frozen.json` (training split only). Script: `analysis/heldout_st01.py`.

## Claim under test
ST01: when a buyer publishes a whole-building construction notice (CPV 4521x / 45453 / 45454) for a furniture-relevant building, a same-project fit-out call (CPV 39, 30, 32, 33, 37, 38, 44) from the same buyer follows inside a window derived from the training split, with the stated likelihood.

## Data and why this split
- `notices.parquet`, last `published_at` = **2026-11-26**. Notices per year: 2017-2024 hold 4-30 whole-building starts a year (100 eligible in 8 years); 2025 has 54 and 2026 has 216 because TED history starts Dec 2025. Pre-2025 is thin, so the split has to sit inside 2017-2023.
- **Train:** eligible buildings whose first construction notice is 2017-01-01 to 2021-12-31 (n=41, 26 followed).
- **Test:** first construction notice 2022-01-01 to **2023-11-22** (= dataset end minus the 1,100-day matcher cap), so every test window has closed by the dataset end, including the 36-month cap used by the naive rule.
- **Not scored (exploratory only):** starts after 2023-11-22 (windows not closed). Reported as a right-censored forward read; no hit rate is claimed from them.
- Eligibility (known at signal time): `q11` class is new build / extension / renovation (not "unclear"), title does not match the low-furniture-asset list (pool, sports hall, depot, parking, bridge).

## Frozen matcher (matcher_v3)
- Buyer identity: union-find over normalised business ID (country prefix, spaces, dashes stripped; placeholder IDs excluded) and full normalised name.
- Title rule: unchanged from matcher_v2 (>=3 shared 6-char stems, or >=2 including a distinctive stem, or one distinctive stem of >=6 chars), fit-out 20..1,100 days after the first construction notice.
- Disclosure: the matcher thresholds were tuned earlier on pre-2025 data that includes the test years, and I had seen per-year hit counts (not per-case outcomes) before choosing the split. So this is a held-out test of the **window and likelihood**, not of the matcher. The matcher is not changed after this point.

## Window and stated likelihood (from training only)
First fit-out lag among the 26 followed training buildings: p10 = 255.5 d (8.4 mo), p25 = 348 d (11.4 mo), median 648 d (21.3 mo), p75 = 851 d (28.0 mo), p90 = 943 d (31.0 mo).
- **Primary prediction:** window = p10..p90 = **255.5-943 days after the first construction notice**. Stated likelihood = share of *all* training buildings whose first fit-out fell in that window = 20/41 = **0.49**.
- **Secondary:** window = IQR = 348-851 days, stated likelihood 12/41 = 0.29.

## Metrics (all with n)
1. Hit rate: first matched fit-out falls inside the window (primary). Variants: any matched fit-out inside the window; CPV 39 only.
2. Median lead time signal -> call, for test hits and for all followed buildings (vs training median 648 d).
3. Baselines: (a) placebo: same-width window at a uniformly random offset in [20, 1100-W] days, same matcher (expected hit rate by simulation, plus one-sided simulated p); (b) buyer-only: any fit-out-division notice by the same buyer inside the real window, no project match; (c) naive no-window rule: "followed within 36 months" hit rate; (d) negative control: the test building's title against a randomly drawn other buyer inside the real window.
4. Calibration: stated likelihood vs observed hit rate, absolute gap, Brier score of the stated constant vs always-0.5 vs the naive followed rate.
5. CIs: bootstrap over buildings (10,000 resamples, seed 20261128) and Wilson intervals.

## What counts as a pass (stated in advance)
- Observed primary hit rate is within its 95% interval of the stated 0.49 (calibrated), **and** clearly above the placebo and negative-control rates. Failing either is reported as a fail. Misses are listed. Nothing is re-run with other parameters.
- Small n is expected (~20 test buildings); intervals will be wide and that is part of the result.
