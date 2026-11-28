# Held-out test, round 2: Finnish-calibrated ST02 window (pre-registered)

Frozen on 28 Nov 2026 after round 1 was scored (`../score.md`) and **before any round-2 case was collected**.
The commit that adds this file is the time stamp.

## What round 1 taught us (training data for this round)
Round 1 (17 Finnish cases, rule frozen beforehand) did not pass: 1/17 inside the window. The window came from a
mostly German dataset proxy (median call 3 months before completion). In Finland the visible named furniture calls came
**earlier**: −17.4, −15.6 (award; call earlier still), −15.2, −14.9, −13.6 months before the stated completion; the two
Finnish worked examples sit at −8.6 (Ikaalinen) and −8.3 (Noodi). 11 of 17 round-1 cases showed no named furniture call
in Hilma at all.

## Frozen rule for round 2
- Anchor and `made_as_of`: exactly as round 1 (`../PROTOCOL.md`): last day of the stated completion period; the lead writes
  the anchor table from the quoted completion phrases **before reading any round-2 outcome**.
- **Window: anchor − 17 months .. anchor − 8 months** (inclusive). Source: p10..p90 of the 7 Finnish training points above
  (−16.3 .. −8.5), rounded outward to whole months — the same rule as round 1 and the ST01 test.
- Outcome: the first furniture call for competition (CPV 39*) naming the project, from the buyer or anyone procuring for
  it. If only an award is visible, the call date is taken from the award's reference to its call where Hilma shows it;
  otherwise it is `unknown_call_date` (counts as no hit).

## Cases
Same selection protocol as round 1 (announcement published 2023-01-01 .. 2025-06-30; stated completion 2025-01 .. 2026-06;
proof-grade date; every candidate logged; never selected or rejected on outcome). New agents: `t3_` schools and daycare,
`t4_` other public buildings. Every project in round 1's candidate logs (accepted or rejected) and every worked example
is excluded.

## Metrics (all reported, whatever they show)
1. **Primary — timing:** among cases with a visible named call and a known call date, the share inside the window,
   with a Wilson 95% interval. **Pass: ≥ 60%.**
2. Overall: hits / all cases (visibility and timing together).
3. Visibility: share of cases with a named furniture call or award in Hilma; split by the buying-route verdict known on
   `made_as_of` (does OPEN predict a visible call, FRAMEWORK/DPS an invisible one?).
4. Lead time: median days from `made_as_of` to the call, against the 30-day median bid window.
