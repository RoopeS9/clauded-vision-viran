# Held-out test of ST01: results

Pre-registered in `heldout_st01_protocol.md` (frozen parameters in `heldout_st01_frozen.json`) before scoring. Script `analysis/heldout_st01.py`, numbers in `heldout_st01.json`. Dataset last notice 2026-11-26.

## Result in one paragraph
Fit-outs *do* follow construction (11 of 20 held-out buildings, 55%, 95% Wilson 34-74%; training 26/41 = 63%). But the **timing window did not hold**: 6 of 20 fell inside the frozen 8.4-31 month window (30%, Wilson 15-52%, bootstrap 10-50%) against a stated 49%. A random-offset placebo window of the same width hits 27%, so the window is **not distinguishable from chance on this test** (simulated p = 0.48). By the criteria written in advance this is a **fail on "clearly above placebo"**; calibration is borderline (the stated 49% sits just inside the Wilson interval). Held-out calls came later than in training (median 28.5 vs 21.3 months). This is a small, honest test, not proof of the window.

## Setup (from the protocol)
- Train: first construction notice 2017-2021, n=41 (26 followed). Test: 2022-01-01 to 2023-11-22 so every 1,100-day window had closed, **n=20** (17 distinct projects: Tromsø, Savoie and Clichy appear twice).
- Window p10-p90 from training: **255.5-943 days (8.4-31.0 months)**; stated likelihood 20/41 = 0.49. IQR window 348-851 days, likelihood 0.29.

## Primary results (window p10-p90, n=20)
| Metric | Value |
|---|---|
| Hit: first fit-out inside window | **6/20 = 30%** (Wilson 15-52%; bootstrap 10-50%) |
| Same, CPV 39 only | 5/20 = 25% |
| Any follow-up within 36 months (naive no-window rule) | 11/20 = 55% (34-74%) |
| In window, given followed | 6/11 = 55% |
| Median lead time signal to call, in-window hits | 858 d = 28.2 mo (n=6, bootstrap 399-870 d) |
| Median lead time, all 11 followed | 867 d = 28.5 mo (bootstrap 492-989 d); training median 648 d |
| Placebo: same-width window at random offset | 27% expected (interval 14-41%); simulated p(placebo >= 6/20) = 0.48 |
| Buyer-only baseline: any fit-out-division notice by same buyer in window, no project match | 8/20 = 40% |
| Negative control: title vs a random other buyer | 0.03% |
| Calibration | stated 0.49, observed 0.30, gap 0.19; Brier 0.245 vs 0.250 for always-0.5 |
| By type (hits/n) | new build 4/9, extension 2/4, renovation 0/7 |

## Secondary: IQR window (348-851 d, stated 0.29)
1/20 = 5% (Wilson 1-24%), placebo 20%. Fail: the narrow window is not usable.

## Reading
- **What holds:** the buyer-and-project matcher is specific (negative control about 0%); a fit-out follows a whole-building notice in roughly 55-60% of cases (50/86 pooled recomputation; 11/20 held out).
- **What does not hold:** a dated window. With 11 followed cases the spread (1-36 months) is too wide to beat a random window of the same width. The training window p10-p90 spans 23 months, so being inside it proves little; and the placebo shows that.
- Honest framing for the Proof slide: "In held-out buildings, 55% were followed by a same-project fit-out call within three years, median 28 months after the first construction notice; our stated 8-31 month window caught 30%, no better than a random window." The dated predictions (ST02, completion-date based) are the route to a tight window; ST01 alone gives a likelihood and a broad horizon.

## Weaknesses
- n=20 (17 projects); a single case moves the rate 5 points. Renovation 0/7 (stated renovation share in training 9/19 inside window).
- The matcher thresholds were developed on pre-2025 data that includes the test years (disclosed in the protocol). This tests the window and likelihood, not the matcher.
- Eligibility lets in non-furniture works (library ventilation replacement x2, a museum model lot): these can never produce a furniture call and count as misses. A stricter "building type" filter would probably lift the rate, but it was not applied after seeing results.
- Coverage drift: late fit-outs for 2022-23 buildings fall in 2025-26, where the dataset is dense (TED from Dec 2025), while training fit-outs fall in sparse years. This alone can push test lags later and explains part of the median shift.
- Training outcomes were observed up to 2025, i.e. after some test signals; this is a temporal split on signal date, not a strict as-of replay.

## Exploratory forward read (not scored)
295 eligible buildings started after 2023-11-22 (2025: 54, 2026: 216), windows not closed. 36 have a same-project fit-out already, against 31.9 expected from the training lag distribution given elapsed time. In line, but right-censored and inflated by TED density; no claim made.

## Misses
All 20 rows with lags and hit flags are in `heldout_st01.json` (`rows`). Misses: Mantova 945 d (just late), OYS 989 d, Tromsø 1,088 d, Clichy 1,065 d (late); Villeneuve-lès-Avignon 223 d (early); 9 never followed in the dataset (library ventilation x2, Helsinki Pihlajisto renovation, Savoie museum x2, Cholet boarding school, Bergamo hospital, Elche classroom block, Madrid 12 de Octubre).
