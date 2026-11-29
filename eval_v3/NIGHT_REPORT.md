# Night report, Sun 29 Nov (eval_v3)

Lead session, 28 Nov 21:30 – 29 Nov ~02:30 Helsinki. Everything below is committed on `claude/relaxed-bell-y0v3nl`.
Detail: `eval_v3/PROTOCOL.md` (what we promised), `eval_v3/TRAIN.md` (development), `eval_v3/RESULTS.md` (the one test run).

## In one paragraph
We rebuilt the route evaluation so it can't fool us: buildings split by **buyer** (sha1 of the business ID), every buyer we had
already studied forced into practice, rules frozen in git **before** the exam (`668550b`, 01:43), one exam run (01:43–01:46),
exam answers looked up **blind** to the predictions. On practice buildings the new route rule (v3) is right 38 of 47 times (v2 32,
always-OPEN 18). On the exam, **only 1 of 25 buildings had any public trace of how its furniture was bought** (we got that one), so
the route rule is neither confirmed nor refuted there. A pre-registered **exam B** with the same frozen rules on 26 published
furniture purchases by exam buyers gave **v3 11/26, v2 14/26, always-OPEN 9/26**: v3 beats guessing but not the older rule. The
re-tender window **failed** (1 of 4). The live page now shows who can sell
("covered by X, expires Y; holders A, B") from the frozen coverage check, and one picture explains the whole system on one building.

## After 02:00: streamlining the research, and a fairer test
- **Research passes finished.** The second passes cut by the usage limit ran on all 43 remaining practice buildings (5 agents,
  ~2 min each): every Helsinki/Tampere framework call-off label is now backed by an opened decision; Konepaja became a framework
  call-off (decision HEL 2024-003084); Kalanti, Päijät-Häme RV8 became "not yet"; Simo, Eestinkallio, Mänttä and Roihuvuori are
  flagged as non-furnishing units.
- **A batch collector replaces most of that agent work** (`collect/parallel_task.py`, Parallel Task API, one structured question per
  unit, every quote re-checked word for word against the fetched page). On the 109 practice buildings it took **~10 minutes**; where
  the agents had a route, its raw answers agreed **41 of 44** and its verified answers **21 of 21** (14 of 14 before a quote-check fix),
  and it found 7 verified labels the agents missed. Run blind on the exam it added 2 truths; the furniture exam re-scored both ways is still too thin (v3 1/2 without a
  flagged leak). See `eval_v3/RESULTS.md`.
- **Live page:** optional **Parallel Search finder** next to Claude's search (`PARALLEL_API_KEY`), concurrent, date-filtered to the
  prediction date; on the replays it found 5 of 12 saved evidence pages plus other relevant ones (Yle, Aamulehti, minutes, contractor
  releases), so it complements Claude's search.
- **A fairer test, international (in progress, `eval_intl/`):** hospital and lab equipment, both ends from **TED**, so the truth is
  visible by construction; **whole countries held out** (AUT BEL BGR CZE HUN MLT POL SVK ESP); a **power check before the freeze**;
  exam outcomes can't be fetched before the freeze (code guard + cache audit). First power check: hospitals clear the bar (58
  expected exam named calls), labs don't (10); the name matcher is being made stricter before anything is frozen.

## Done / not done
| Priority | Item | Status | Where |
|---|---|---|---|
| 1 | Pipeline fixes: notice classes, labeller (linked parent, framework call-offs, decision date), owner + user IDs, per-industry product filter, leakage guards (own procedure, parent family by as-of), OLD-* link fallback; unit test each | **done** (77 tests) | `eval_v3/pipeline.py`, `eval_v3/tests/test_pipeline.py` |
| 2 | Buyer-hash split, 76 forced-train buyers, 134 building units (109/25), 126 re-tender units (114/12), protocol committed before any test look | **done** 00:11 (`87a81f3`) | `eval_v3/PROTOCOL.md`, `units.json`, `split.json`, `FREEZES.md` |
| 3 | Train truths: 80 new practice buildings researched (+ 32 known, 9 re-researched) | **done**; second passes finished for 2 of 7 slices (account usage limit 00:50–01:31) | `eval_v3/truth/train/` |
| 3 | v3 route rules, coverage check, re-tender window (lag calibrated on train), silent-reason rules; frozen | **done** 01:43 (`668550b`, local tag `eval_v3-frozen`) | `eval_v3/rules.py`, `coverage.py`, `retender_rules.py`, `TRAIN.md` |
| 4 | Single test run; blind test truths (2 passes); RESULTS.md with five-line summary; scorecard section | **done** | `eval_v3/test_run/`, `eval_v3/truth/test/`, `eval_v3/RESULTS.md`, `demos/diagnosis/test-scorecard.html` |
| 5 | Live page: coverage + re-tender lines from the frozen rules, tests, caches rebuilt (numbers unchanged), Docker image (fixed: `industries/` was missing), live-mode smoke test with real keys | **done** | `live/route_v3.py`, `live/tests/test_route_v3.py`, `live/Dockerfile`, `live/screenshots/route_coverage_noodi.png` |
| 5 | Per-industry route check and product filter, `onboard_industry.py`, draft second industry with a replay | **done** (earlier tonight); draft industry gets no coverage lines, so it can't change a furniture number | `live/industry.py`, `industries/*.yaml`, `live/cache/noodi_lab.json` |
| 5 | One product filter for eval and live | **not done, on purpose**: they stay separate (merging would move the verified replay numbers); see `industries/furniture.yaml` | |
| — | One-picture explainer (the user's request) | **done** | `demos/explainer/` (PNG + page) |
| extra | Exam B: frozen rules on 26 published purchases by exam buyers (pre-registered addendum) | **done** 02:01 | `eval_v3/PROTOCOL_B.md`, `eval_v3/exam_b/RESULTS_B.md` |
| cut | Industry-selector polish, more silent-reason rules | not needed / not done | |

## Headline numbers: old → new
| Number | Old | New | Why |
|---|---|---|---|
| Route rule, practice set | (none; v2 route test: 51% vs always-OPEN 66% on 65 awards, 14/15 DPS) | **v3 38/47** on practice buildings (v2 32/47, always-OPEN 18/47); DPS 7/7, framework call-off 16/18 | new evaluation unit (buildings, split by buyer); development numbers, not proof. The old route-test numbers stay as they were |
| Route rule, exam | — | **not testable**: 1 of 25 exam buildings has a findable route (v3 right on it) | the hash split sent the well-documented buyers to practice |
| v3 commits on exam buildings | — | **13/25** (says "don't know" on 12; v2 commits on 11/25) | |
| Route rule, exam B (published purchases by exam buyers) | — | **v3 11/26**, v2 14/26, always-OPEN 9/26; v3 DPS precision 8/13 (pass, barely) | pre-registered addendum after exam A (`PROTOCOL_B.md`, `5b299a1`); rules unchanged |
| Re-tender window | Viran's re-tender signal 11/38 vs 13% placebo (hypothesis) | **1 of 4** eligible exam units, **fail** (3 never re-tendered) | frozen window end − 462 … end + 46 days, all ends assumed |
| Noodi: green before the call | "18 months" (`cases/noodi_summary.md`) | **447 days (about 15 months)** | arithmetic error, corrected; moved to Retired numbers in HANDOFF |

## Steps that ran in the key sub-session (`session_01KEA4QdW7cTuBRsnYGnhxH3`, key stored as `ANTH_API_KEY`)
- **Live-mode smoke test**, 29 Nov 01:49–01:51 Helsinki, on commit `3f1a6f4`: `bash live/run_live_smoke.sh`, **exit 0, all 5 checks
  passed**. Replay Noodi: yellow, window 2025-03-31..2025-12-31, quotes 20/20 (11 s). **Live run** (Ikaalinen, real Claude web
  search + Hilma): light red (correct for today: its window closed in March), window 2025-06-30..2026-03-30, quotes **29/29**, **70 s of
  the 90 s budget**; server log: no errors. The smoke script doesn't print the route, so the coverage line in live mode was checked here
  through the same router without the model (`route_v3.wrap(io_live.make_router("39"))`, 5.8 s): present.
- **No other step needed the Anthropic API tonight:** no new evidence was extracted (`extract_evidence.py` not run); the replays were
  rebuilt from existing evidence files; the night's truth research used ordinary agents with web search. Nothing was faked with
  cached output.

## Known issues
- **The exam is too thin to test the route rule.** Forcing every studied buyer into practice (as the protocol required) left the exam
  with smaller municipalities and wellbeing counties whose furniture purchases leave no public trace. A fair route test needs either
  a split that keeps big, well-documented buyers on both sides, or truth from purchase invoices / buyer interviews.
- **Most decision evidence is a search-engine extract** (`opened: false`), especially Helsinki and Tampere practice truths; second passes
  that would have opened them were cut by the usage limit (00:50–01:31).
- **Re-tender:** the window assumes a buyer's own framework is re-tendered near its end; on the exam 3 of 4 weren't re-tendered at all,
  and every eligible end date (train and test) was assumed (publication + 4 years). The eligibility filter worked (7 of 8 exclusions
  confirmed by the blind agent; the 8th, mattresses, is out of scope by design).
- **Coverage never says "no":** Hansel's DPSs are open to every Finnish public buyer, so the check says "possible" for almost everyone.
  "yes" is informative (21 of 25 were call-offs on practice buildings); "possible" isn't (7 of 22).
- **Silent-reason rules are thin:** "kalusteineen" fired once on practice and was wrong (Kolari: fixed furniture); no practice building
  was a lease, so the lease rule is untested. Regional frameworks that list members only in an attachment (Sarastia before 2026,
  KL-Kuntahankinnat) give no evidence of use, so Pori, Orivesi and Ulvila are missed.
- **v3's past-call-off step** looks for *any* call-off in the last 4 years; exam B shows that's worse than v2's *last purchase*
  for buyers that mix routes (3 Defence Forces open calls called DPS). On practice buildings the two settings scored the same, so it
  was untested. Not changed (frozen); the next version should follow the last purchase. One exam-B unit failed on a Hilma 503 (no retry).
- **Live page route is still v2** (frozen, drives the light); v3 lives in `eval_v3/` and the explainer. For Noodi they differ: v2
  reads Tampere University's office-furniture framework as the door; v3 counts a club only for the kind of building it furnishes and
  says "own open call" (the real lab-furniture call was an open call). The page's coverage line comes from the frozen v3 coverage check.
- **Population errors** found by the truth agents (the frozen population isn't edited; they're reported): wrong completion dates for
  at least 6 practice and 4 exam buildings; 4 practice units aren't furnishing projects (Mänttä Savosenmäki road works, Espoo
  Eestinkallio roof, Riihimäki Jukola shelter + heating, Roihuvuori cooling). They end up `NOT_YET` or `UNKNOWN`.
- **Tags can't be pushed from this session (HTTP 403)**: freeze commits are recorded in `eval_v3/FREEZES.md`; the tags exist locally.
- **Docker image** didn't copy `industries/` (the industry selector needs it) or the eval_v3 modules: fixed and verified (health 200,
  401 without auth, 3 industries, coverage in the Noodi replay).

## Pitch lines (exact)
1. "Buildings announce what they'll buy. Noodi's completion date was public 593 days before its furniture call; bidders got 43 days."
2. "Our Finnish timing window was frozen before scoring and held 3 of 4 dated calls."
3. "Which door will they use? We split buyers into practice and exam by a fixed hash and froze the rules before the exam. On practice
   buildings we're right 38 of 47 times; always guessing 'open call' gets 18. On unseen buyers' published purchases we're right 11 of
   26 against 9 for guessing, and our older, simpler rule got 14, so we keep it on the live page."
4. "On the exam, only 1 of 25 buildings left any public trace of how its furniture was bought. That's the blind spot every supplier
   has, and it's why we show who's already in the club, when the club ends, and when to act."
5. "What failed, we show: our re-tender window caught 1 of 4."
