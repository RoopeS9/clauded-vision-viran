# Results to lift numbers from (night of 28–29 Nov)

Every line: the plain sentence, n, frozen test or development number, where the data lives, how it was checked.
"Frozen" = the rule was committed in git before the answers were looked at, and run once. "Development" = rules were tuned on it.

## The five sentences (top layer, words a child can read)
1. **A building tells you its shopping date.** Noodi's builder said on 7 May 2024 it would be ready in summer 2026; we said the
   furniture would be bought between 31 Mar and 31 Dec 2025; the call came on 21 Dec 2025, 593 days after we could know. (1 case)
2. **We fixed the shopping window, then tested the fix.** Our first window (8 to 17 months before opening) was too early: only 11 of 50
   purchases found tonight fell inside it. The fix, "the year before the building opens", was locked before testing and then caught
   22 of 32 new purchases (the old window: 8). (locked test, n = 32)

3. **The light was green in time.** In 6 of 8 dated cases the light was green before the call came. (computed afterwards, n = 8)
4. **Some buyers leave no trace.** For 24 of 25 exam buildings no public record shows how the furniture was bought, so a
   supplier can't see it either; that's why we show who's already in the buyer's club and when the club ends. (frozen exam, n = 25)
5. **Money announces tenders too, in another country.** In March 2025 Poland's health ministry listed 102 hospital projects that got money.
   Within a year and a half 39 of them had published tenders that print the grant's number, 719 in all, the first about four months after
   the list; none had before it. (frozen test, n = 102; our 50% bar was not met)

## All results
| # | Plain sentence | n | Frozen or development | Where the data lives | How it was checked |
|---|---|---|---|---|---|
| T1 | Noodi: completion "summer 2026" public 7 May 2024 → lab-furniture call 21 Dec 2025 (593 days; bids due in 43 days), inside the window | 1 case | worked example (Noodi helped fit the window) | `cases/noodi_summary.md`, Hilma 37017 | quotes verbatim against saved pages; dates against the notices |
| T2 | Noodi lab equipment: **9 tenders name Noodi**, 7 inside the default window, 2 after | 9 | worked example | `cases/noodi_summary.md` | each notice names Noodi (say "9", not "10": the tenth is an inferred link, retired) |
| T3 | Finnish furniture window (−17..−8 months before stated completion): 3 of 4 dated calls inside | 4 | **frozen** (round 2) | `cases/heldout/r2/score.md` | pre-registered; 95% CI 30–95% |
| T5 | The same frozen window on 50 purchases found tonight: 11 inside (22%, CI 13–35%); median purchase 5.6 months before completion (middle half 1.8–11.5); club orders median 3.6 months, open calls 7.4 | 50 | frozen rule, new data, checked afterwards (not a pre-registered test) | `eval_v3/st02_window_check.md` | purchase dates from the truth files' evidence; completion dates checked (D1) |
| T6 | Window v2 (the year before opening), locked before testing, on 32 route-test purchases not used to fit it: **22 inside (69%, CI 51–82%)**, frozen window 8 (25%); pass | 32 (≈ 29 buildings) | **frozen** (pre-registered `7d06a3a`, one run) | `eval_v3/WINDOW_V2.md`, `eval_v3/window_v2_test.json` | completion dates from verified quotes; purchase date = earliest notice of the procedure |
| S1 | "For which kind of supplier" (worked cases, development; every row hand-read; most buildings publish no named goods call): 18 new buildings' own named calls cover furniture, kitchen, AV and telecom, sports, musical instruments, teaching supplies, lab and medical equipment, mostly in the year before opening (furniture median 6.9 months before, medical 5.2). Example: Piispanmäki telecom Sep 2024 → science supplies Mar 2025 → sports kit Apr 2025 → opened Aug 2025. A sampled name-match rate failed its gate (5/30, 7/30), so no rate is claimed | 66 calls, 18 buildings | worked cases (development) | `cases/shopping_list_cases.md`, `eval_v3/shopping_list.md` | every row read by hand; 5 of 37 goods matches rejected |
| B1 | Share of the market the pipeline can see (calls that name a building with a public trace ≥ 6 months earlier): **not measured** (its job depended on the gate above) | | | | |
| P1 | Money forecasts, Poland (cardiology funding-list updates, Dec 2025–Mar 2026): the 5 large projects added in updates all published a TED call mentioning the programme inside the window (4 clearly cardiology, 13–110 days after their list); the 6 small ones show nothing on TED after 8 months (likely the national portal). **No open forecast left, so no card** | 11 projects | rule and units fixed before the check (`54903d4`), scored by its rule; no forecast published | `forecasts/money_poland/RESULT.md`, `check_2026-11-29.json` | same-day TED search per hospital, every query recorded |
| T4 | Light green before the call: 6 of 8 dated calls | 8 | computed afterwards (diagnosis) | `cases/heldout/light_score.*` | rule applied to each case's dates |
| R1 | Route, frozen DPS check (route test, v2): when it said DPS it was right 14 of 15 times | 15 | **frozen** | `route_test/RESULTS.md` | labels from Hilma notices |
| R2 | Furniture exam (buildings, buyers never studied): only 1 of 25 has a findable route → the route rule can't be tested there | 25 | **frozen** | `eval_v3/RESULTS.md` | two blind research passes + blind collector |
| R3 | Same frozen rule on 26 published purchases by exam buyers: right 11/26 (old rule 14, always "open call" 9) | 26 | **frozen** (exam B, pre-registered addendum) | `eval_v3/exam_b/RESULTS_B.md` | truth read from each notice by the frozen labeller |
| R4 | Practice buildings: route right 38 of 47 (always "open call" 18) | 47 | development | `eval_v3/TRAIN.md` | |
| C1 | "Who's in the club" check: when it said "covered", the purchase was a club order 21 of 25 times | 25 | development | `eval_v3/TRAIN.md` | |
| X1 | Re-tender window for a buyer's own framework: 1 of 4 inside, a **fail** (3 never re-tendered) | 4 | **frozen** | `eval_v3/RESULTS.md` | blind truth agent |
| E1 | Automatic evidence finder: on the practice buildings where the agents had found a route, its verified answers matched **21 of 21** (raw answers 41 of 44); it found 7 verified labels the agents missed; ~10 min for 109 buildings, $0.01 each. (Before a quote-check fix at 03:15: 14 of 14 verified, 6 new; the fix applies verify.py's own word-for-word rule to the fetched page, found by the coach session) | 109 | validation (development) | `eval_v3/truth/collector/train/` | every quote re-fetched and matched word for word |
| D1 | Population completion dates vs a publicly stated opening date: median +0.5 months, 61 of 88 within ±3 months; 11 buildings verifiably not finished yet | 88 (of 134) | data check | `eval_v3/completion_check.md`, `eval_v3/truth/collector/completion/` | evidence finder; every quote re-fetched and matched word for word, source names the building |
| I1 | International (TED, 9 countries held out): **exam not run**: the power check failed. Old TED notices don't say which building a call is for (readable rule: ~4 expected exam calls vs 30 needed; loose matcher right 5 of 30), and at buyer level a hospital's equipment calls show no bump after its construction award | 1,928 awards, 18,419 calls | protocol frozen, exam not powered | `eval_intl/RESULTS.md`, `eval_intl/power.md` | hand checks of 30 and 22 matches; cache audit pass |
| H1 | Finnish hospitals: medical-equipment calls that name the new hospital (Nova, Siltasairaala, Tyks T3, Joensuu J2): 97 calls; half (50) within 12 months either side of completion, median 2.7 months before it; the default 0–9-months-before window held 35 (36%), so the equipment window needs to be wider. Lapin keskussairaala: 15 named calls, no verified completion date | 4 hospitals, 97 calls | worked cases (development) | `cases/hospital_equipment_cases.md`, `.json` | completion quotes re-fetched and matched; a call counts only if its title or description names the building |
| G1 | Grants, traced back: EU tender notices print their grant's number. For 20 grant-funded tenders in 9 countries the grant was decided a median of 321 days before the call (middle half 160–459). Lead time only, and an upper bound: some pages stating the date were published later | 90 researched, 31 accepted by the rule, 20 clean after a hand check | development (acceptance rule fixed before the run) | `sources/results/money_traceback.md` | quote re-fetched and matched word for word; hand check of every accepted trace |
| G2 | One funding list followed forward: Polish Ministry of Health, 10 Mar 2025. 39 of 102 funded hospital projects published an EU-level call printing their application number (38%, CI 29–48%: **fail** against a 50% line); of 155 unfunded, 1 (funded six weeks later). First call a median 127 days after the list (pass against 90); 719 calls; none before the list | 257 list rows, 1,504 TED calls | **frozen** (protocol and pass lines committed before linking, one run) | `sources/forward_money/RESULTS.md` | exact number match by code; the one unfunded hit checked in the 24 Apr 2025 list |
| G3 | Grant number as a building's ID (same number on the construction call and the later furniture or equipment calls, EU-wide): 20 projects with a fit-out call in the year after the construction call, 6 in the year before; **not powered** (23 projects on either side, 30 required). The method works by exact match; the data needs another year | 36,830 calls, 281 scored projects | **frozen** protocol, exam not powered | `sources/grant_chain/RESULTS.md` | exact identifier match by code; year-before placebo |

## Data quality: every dataset made tonight
| Dataset | n | Every row traceable to | Checked how | Result of the check | Known error types |
|---|---|---|---|---|---|
| Building population (`eval_v3/units.json`) | 134 (109 practice, 25 exam) | Hilma construction notice IDs + URLs | opening date found in a public source and quote matched (D1) | 61 of 88 within 3 months of the stated opening; 11 not finished yet | completion = contract end (≥ 10 wrong); 8 units aren't furnishing cases (road works, roof, cooling, shelter, closed school) |
| Practice truths (agents) | 80 new + 41 earlier | URL + date + verbatim quote per label | two research passes; evidence finder as an independent second source | 50 of 80 new files have a source the agent opened itself; verified finder answers agree 21 of 21 | many decision quotes were search extracts; Espoo officeholder decisions not retrievable |
| Exam truths (blind agents + finder) | 25 buildings, 12 re-tender units | same | two blind passes + blind finder | 3 buildings with a route (1 flagged leak); re-tender: 12 of 12 labelled | most exam buildings leave no public trace |
| Exam predictions | 25 + 26 (exam B) + 12 re-tender | notice IDs in each rule's evidence | frozen code, one run, leak check | 1 leak found by hand (Paavola), scored both ways | the automatic leak check misses a truth cited from a different site |
| Evidence finder answers | 134 + 109 + 25 runs | URL + verbatim quote | quote re-fetched and matched word for word (verify.py's rule, both sides normalised) | verified answers agree 21 of 21 with agents | pages behind scripts or PDFs often can't be re-fetched (counted as unverified, not wrong) |
| International anchors/outcomes (`eval_intl/`) | 1,928 awards, 18,419 calls | TED publication numbers | hand check of matches (30 strict, 22 readable); cache audit | strict matcher 5 of 30 right, readable 13 of 22 | old TED notices lack titles and descriptions through the API |
| Hospital cases (`cases/hospital_equipment_cases.*`) | 5 hospitals, 112 calls | Hilma notice URLs; completion quote URL | completion quotes re-fetched and matched; a call counts only if it names the building | 4 of 5 completions verified | calls years later name the hospital only as a delivery address |
| Club check (`eval_v3/coverage.py`, frozen) | per buyer | Hilma notice IDs of each framework/DPS | read against the notice text for Monetra EF-12969 | first-term end read correctly | **ignores option years**: Monetra's framework "ends 30 Nov 2026" but has two one-year options to 2028 |
| Forecasts (`forecasts/`) | 5 | quote URL + snapshot + Hilma/TED queries | quote in saved page and live page; same-day search | 5 of 5 quotes found in both; none published yet | a club call-off is usually never published, so "not out yet" can't be proven for club orders |

## Scale, measured
| For one new industry or country | Today | Measured once: Polish hospital equipment from grant lists (29 Nov) |
|---|---|---|
| What a person types | a playbook YAML (product codes, building types, ~30 lines: `industries/*.yaml`) and one question template for the evidence finder (~10 lines) | 14 lines of scoring rule (`forecasts/money_poland/RULE.md`), an 11-line table of hospital names in TED's word forms, one row pattern for the list PDFs; no playbook edit |
| What runs with no person | TED/Hilma pull of building awards and later calls, name matching, window calibration, frozen exam, evidence finder with quote check | finding the lists (1 web search), fetching and parsing 6 list PDFs, the funded-row diff, 63 TED queries, the cache match |
| Wall clock | TED builder: 1,928 building awards in 20 EU/EEA countries + 18,419 later calls in under 30 min; evidence finder: ~10 min per 100 buildings (16 in parallel) | about 5 minutes from request to result (git and message timestamps, 01:55–02:00 UTC) |
| Cost | TED and Hilma: free; evidence finder: $0.01 per building (Parallel Task "base", docs.parallel.ai/getting-started/pricing); live page: Claude search + extraction per run | one web search (≈ $0.005); TED free; no evidence-finder runs |
| Hand steps | a 30-pair precision check per matcher; reading the flagged quotes the checker can't verify (about half: 28 of 55 answers verified after the quote-check fix; the rest sit on script-rendered or PDF pages) | writing hospital names in their inflected forms (TED matches whole words: the first pass with stems gave false zeros, fixed before reporting); judging which programme calls were cardiology; deciding to publish no card |
| What breaks at 1,000 clients | Hilma rate limits (429; retry + disk cache in place); TED API paging limits; account usage limits on agents (hit once tonight); quote check on script-rendered pages; Parallel run cost ($10 per 1,000 buildings per question) | what didn't transfer from Finland: no national business-ID lookup (names only); the cardiology lists print no application number; Poland's national portal (below EU thresholds) not searched; no club check outside Finland |

## Forecasts for the pitch (not published yet)
`forecasts/FORECASTS.md` (committed 29 Nov 03:05 Helsinki, `2a4879f`): Halkokari (Kokkola), Tays child psychiatry (Pirkanmaa),
OYS L-building (Pohde), Valtari (Ii), Mankala (Järvenpää). Each: a completion quote found in the saved page and on the live page that day,
the frozen window and its arithmetic, the frozen routes and the club check, and a same-day Hilma + TED search showing no call yet.
Each card leads with window v2 (the year before opening; passed its locked test 22 of 32) and keeps the earlier frozen window in one clause; both are scored when the calls arrive.
Re-run the check before going on stage: `python -m forecasts.make_forecasts && python -m forecasts.render`.

## Actions only the team can take
1. **Share** the artifact links from their Share menu (they are private): explainer https://claude.ai/artifact/Gnm3o96uZzbGXwgmZKRwjc,
   scorecard https://claude.ai/artifact/X7sWsEWCkK19wf9h9YQ9YS, proof page, pipeline demo, field guide (links in `HANDOFF.md`).
2. **Pick a host** and deploy the live page (`live/README.md`; Docker image verified; set `LIVE_USER`, `LIVE_PASSWORD`,
   `ANTHROPIC_API_KEY`, `HILMA_API_KEY`, optional `PARALLEL_API_KEY`).
3. `sources/` (the coach session's branch `claude/eager-rubin-rqejup`) is already merged into this branch. **Submit** on the hub; merge `claude/relaxed-bell-y0v3nl` into `main` if wanted (freeze tags couldn't be pushed from the cloud
   session; hashes are in `eval_v3/FREEZES.md`).
4. **Open decision: the window.** The registry (and so the live page) still holds the frozen window (8–17 months before opening); the forecast cards lead with window v2 (the year before opening), which passed its locked test 22 of 32. Promoting v2 into the registry moves every live window and light; it's the team's call.
5. **Numbers to say:** Noodi 9 named lab-equipment tenders (not 10); Noodi green 447 days before the call (not 18 months). Polish list: say "at least 4 in 10" (39 of 102), not "most". Grant trace-back: say "up to about 10 months earlier". Forecast windows: say the year before opening (v2, passed its locked test 22 of 32); mention the earlier window only if asked.
   Check the single-bid share and call-to-contract days against Viran's own brief before quoting ours.
