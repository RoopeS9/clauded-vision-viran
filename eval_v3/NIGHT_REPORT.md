# Night report, Sun 29 Nov (eval_v3)

Status: **draft, being filled in during the night.** Final version by 07:00 Helsinki.

## Done / not done
| Priority | Item | Status | Where |
|---|---|---|---|
| 1 | Data pipeline fixes (notice classes, labeller with parent/call-off/decision date, owner + user IDs, per-industry product filter, leakage guards, OLD-* links), each with a unit test | done (77 tests) | `eval_v3/pipeline.py`, `eval_v3/tests/test_pipeline.py` |
| 2 | Buyer-hash split, forced-train buyers, building population, protocol committed before any test look | done 00:11 (`87a81f3`) | `eval_v3/PROTOCOL.md`, `units.json`, `split.json`, `FREEZES.md` |
| 3 | Train truths (80 new train buildings + 32 known + 9 r0) | done; second passes cut short by an account usage limit (00:50–01:31) | `eval_v3/truth/train/` |
| 3 | v3 rules, coverage check, re-tender lag; freeze | in progress | `eval_v3/rules.py`, `coverage.py`, `retender_rules.py`, `TRAIN.md` |
| 4 | Single test run + test truths + RESULTS.md | pending | `eval_v3/run_test.py` (guarded), `score_test.py` (pre-registered scoring) |
| 5 | Live page: coverage line, Docker, industry selector, smoke test | in progress | `live/route_v3.py`, `live/Dockerfile` |
| — | One-picture explainer | draft (route/coverage panels pending) | `demos/explainer/` |

## Headline numbers: old → new
(filled in after the test run)

## Steps that ran in the key sub-session
(filled in)

## Known issues
- **Population completion dates:** research agents found wrong completion dates in `units.json` for at least 6 train units
  (Kauhajoki lukio, JEDU Kalajoki, Kannelmäki, Merijärvi, Vantaa Kivimäki, Parainen); their truths are `NOT_YET`, so they're out
  of the precision denominators. Some units aren't furnishing cases (Mänttä Savosenmäki: road works; Espoo Eestinkallio: roof
  only; Riihimäki Jukola: shelter + heating; Roihuvuori: cooling retrofit). The frozen population isn't edited; these are reported.
- **Re-tender population:** 22 of 126 re-tender units aren't furniture by title, some are cancellations, and several "DPS" units
  are call-offs under Hansel's central DPS. An eligibility filter was pre-registered in `retender_rules.py` before the freeze;
  results are reported for eligible units and for all.
- **Helsinki and Tampere call-offs are invisible in Hilma:** their furniture goes through own/joint frameworks
  (mini-competitions), found only in decisions (paatokset.hel.fi, Tampere CloudNC). Most of that evidence is search-engine
  extracts (`opened: false`).
- **Docker image** didn't copy `industries/` (the industry selector needs it): fixed in `live/Dockerfile`.
- **Noodi summary** said the light was green "18 months before the call"; it's 447 days (about 15 months). Corrected in
  `cases/noodi_summary.md`.
- **Two furniture product filters** (`match:` for eval_v3, `product_match:` for the live page) stay separate on purpose; see
  the comment in `industries/furniture.yaml`.

## Pitch lines
(filled in after the results)
