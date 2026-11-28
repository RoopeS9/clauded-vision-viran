# Onboarding a new industry: medical equipment (pitch section 4, "scaling")

Claim for the pitch: a new industry costs one draft playbook plus a measured evidence table, and it is never presented as calibrated until a person has reviewed it.

## What was onboarded and why this one
**Medical equipment for new and renovated hospitals and health centres (CPV 331, consumables 3314 excluded).**
Chosen on data support in the Viran dataset (28,524 notices), counting competition notices per candidate and how many of their buyers also published a whole-building construction notice:

| Candidate | Competition notices | Buyers also in a construction notice |
|---|---|---|
| Medical equipment (331, 3319) | 2,469 | 101 |
| Kitchen equipment | 187 | 29 |
| Library/archive shelving | 42 | 17 |
| Signage / wayfinding | 97 | 13 |

Caveat: only 93 of the 2,108 medical-equipment calls pre-date 2025, so long lags cannot be measured yet.

## Steps, and who did what
| # | Step | Automatic or human | Output |
|---|---|---|---|
| 1 | Pick the industry from dataset support (counts above) | Script query, human choice | Medical equipment |
| 2 | Add the supply-chain position `medical_equipment_vendor` | Human (positions are a shared catalogue) | `industries/positions.yaml` |
| 3 | Draft the playbook: four signal families, signals from the registry, one clock per signal, buying-route loop, yellow/green actions, customer questions | `onboard_industry.py` does this from two reviewed examples (furniture, lab equipment). Here done by hand in the same shape, because no `ANTHROPIC_API_KEY` was available | `industries/medical_equipment.yaml`, status `draft`, every clock `hypothesis` |
| 4 | Guardrails on the draft: schema, signals exist in the registry, no clock marked calibrated unless it copies a registry lag, framework route loops to expiry | Automatic (`verify.py` checks I01-I10) | passes, one warning (I09: draft) |
| 5 | Measure the ST01-style link in the dataset (below) | Script (`medical_equipment_st01_check.py`), human reads it | Numbers written into the clocks' `source` text, not into the windows as calibrated lags |
| 6 | Read the dataset's own framework and funding flags for the buying-route and money notes | Script | 34% of TED medical-equipment calls are frameworks; 13% EU-funded |

## The measurement (strict rule, stated)
The shared buyer matcher is being fixed elsewhere, so this check uses its own strict rule: two notices share a buyer only with the **same business ID or the same full normalised buyer name** (an id and a name seen on the same notice count as one buyer). Unit: a buyer's first whole-building construction notice (CPV 4521*, 45453*, 45454*). Follow-on: a later same-buyer competition notice with a 331 code. Placebo: the same test looking backwards, so a buyer that simply buys equipment all the time does not look like a lift.

| Cohort | n | Followed within 36 mo | Placebo (call in the 36 mo before) | Lag of followed |
|---|---|---|---|---|
| Health buildings, all first notices (right-censored) | 69 | 16 (23%) | 6 (9%) | median 8.0 mo, IQR 2.9-12.5 (biased short) |
| All building types, same rule | 359 | 31 (9%) | 13 (4%) | median 6.6 mo |
| Health buildings, at least 24 months of follow-up | 12 | 3 | 0 | median 11.3 mo (n=3) |

Reading: the link exists and is above the placebo, and medical equipment appears to follow construction sooner than furniture does (furniture: 58%, 50 of 86, median 22 months). But the dataset is too young to calibrate it: most construction notices are from 2025-26, and the mature cohort is 10-12 buildings. So the playbook carries these numbers as evidence and keeps every clock a `hypothesis`. Output: `industries/medical_equipment_st01_check.out.txt`.

## Time taken
Roughly one working session for a single agent, from picking the industry to a passing draft (the measurement and its checks were most of it). The automated path, `onboard_industry.py`, is one model call for the draft plus the verifier, which should be minutes; I could not run it here (no API key), so that timing is unverified.

## From draft to reviewed
1. **A person reads the playbook** against the customer's real business: positions, targets, and every customer question (about 1 hour with a domain expert).
2. **Answer the customer questions** (regions, device groups, frameworks they hold, minimum deal size). They set which buyers and frameworks the playbook watches.
3. **Calibrate the clocks** on the training split once the 2025-26 cohort matures (about 24-36 months of follow-up), or backfill pre-2025 history from national registers. Until then ST01/ST02 stay hypotheses and `verify.py` will not score them in a test case.
4. **Backtest the expiry clock** on CPV 331 frameworks (`duration_end`, `renewal_max`) and service contracts with explicit end dates.
5. **Run one held-out case** (a hospital project with a dated completion statement and a later equipment call) through the verifier.
6. Change `status` to `reviewed`. Until then the live page shows draft playbooks as "hypothesis".

## Same session: two draft playbooks fixed
- **modular_buildings** had borrowed ST07 ("later phase mentioned") for "temporary premises needed". It now has its own registry signal, **ST11 Temporary premises needed** (cues in fi, sv, de, en, no).
- **av_it_integration** assumed AV/IT sat in the builder's contract. At Noodi (Tampereen korkeakoulusäätiö, Hilma) CCTV was tendered separately by the buyer (notice 2026-05-08, about 20 cameras, install May-Jul 2026) and so were gas and condition monitoring (2026-03-20), against an August 2026 handover. The playbook now targets the buyer's separate call. No AV (CPV 32 other than CCTV) notice for Noodi was found.
