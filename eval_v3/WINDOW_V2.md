# Furniture window v2 (pre-registered, passed its locked test 22 of 32; in the registry since 29 Nov 2026)

Committed on 29 Nov 2026, before any of the calls it will be scored on exist.

- **Why:** the frozen Finnish window (completion − 17 .. − 8 months, `45c5385`) passed its small test (3 of 4) but caught only 11 of 50
  purchases found on 29 Nov (`st02_window_check.md`); most came later.
- **Candidate v2:** loose-furniture purchase = completion − **12 .. 0** months (the year before the building opens). Fitted in sample on
  those 50: 29 of 50 inside (the frozen window: 11 of 50). Club orders (framework/DPS) are expected late in it, open calls earlier.
- **How it will be scored (fixed now):** every furniture call or club-order decision dated after 29 Nov 2026 for (a) the five forecast
  buildings in `forecasts/FORECASTS.md` and (b) any building added to the population after 29 Nov whose completion was stated before its
  purchase; truth found blind to this file; share inside v2 vs inside the frozen window, with n and Wilson intervals; failures kept.
- **Until then** the registry keeps the frozen window (it drives the live page and the forecast cards' main window); v2 appears only as
  a development line on the forecast cards.

## Result of the locked test (29 Nov, `eval_v3/window_v2_test.py`, pre-registered `7d06a3a`, one run)
- Units: the 98 route-test furniture purchases (2023-08..2026-11) minus 23 that overlap the 50 v2 was fitted on → 75 asked; **32 counted**
  (the evidence finder confirmed a first furnishing of a named building and a completion date with a quote found word for word).
- **Inside v2 (0 .. 12 months before completion): 22 of 32 (69%, 95% CI 51–82%).** Inside the frozen window (8 .. 17 months before):
  8 of 32 (25%, CI 13–42%). Pass line (v2 ≥ 0.5 and above the frozen window): **pass**.
- Misses: 5 purchases came after completion, 2 more than 12 months before, 3 more than 20 months before (buildings still under way).
- Caveats: 32 purchases cover about 29 buildings (two buildings appear twice); completion dates come from the finder's verified quotes;
  purchase date = the earliest notice of the procedure (an award for DPS orders).
- Consequence: the forecast cards now lead with v2 and keep the frozen window in a trailing clause. The registry (and so the live page)
  still holds the frozen window; switching it moves every live window and light, so it is the team's call.

## Promoted (29 Nov 2026, team decision)
Window v2 is the registry's Finnish furniture window since 29 Nov 2026 (`schema/signal_types.yaml`, ST02 FI). The frozen −17..−8 window stays there as superseded with its results; frozen tests and case files keep the window they were made with (the checker warns, not fails).
