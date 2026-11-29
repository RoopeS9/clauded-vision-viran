# Handoff: Win before the tender drops (Viran challenge)

> **Morning of 29 Nov:** numbers to lift and the actions only the team can take are in [`NIGHT_RESULTS.md`](NIGHT_RESULTS.md) (plain sentence, n, frozen vs development, source, check for every result).
> The whole chain, step by step (who does what, sources, schema, checks, cost, what changes for a new context): [`PIPELINE.md`](PIPELINE.md). Forecasts for the pitch (not published yet, same-day checked): [`forecasts/FORECASTS.md`](forecasts/FORECASTS.md).
> Added after 04:00: the forward lists ([`forecasts/FORWARD.md`](forecasts/FORWARD.md) Finland, 86 open forecasts; [`forecasts/FORWARD_SE.md`](forecasts/FORWARD_SE.md) Sweden, 49; [`forecasts/FORWARD_NO.md`](forecasts/FORWARD_NO.md) Norway, 42), one ledger of all 251 forecasts that scores itself (`python -m forecasts.ledger score`), club terms re-read from each club's own notice (`forecasts/club_terms.py`), Finnish grant cards ([`forecasts/money_finland/GRANTS.md`](forecasts/money_finland/GRANTS.md)), and re-verified finder answers ([`eval_v3/reverify_tier2.md`](eval_v3/reverify_tier2.md)).


State on 28 Nov 2026, evening, Prompt Strategy Hackathon (`hackathon-05`). Submission is **strict: Sun 29 Nov, 15:00 Helsinki**, then a 5–10 min demo with Viran's judges.

## What we're building, in one line

**Foresee → Collect → Match → Qualify.** Viran reads every public tender the day it's published; by then the spec is written. We add the step before Collect: read the public traces a project leaves (council decisions, contractor news, construction notices), predict which tender is coming, for which supplier type, when and **through which buying route**, check every claim word for word against its source, and turn green when it's time to act. Underneath sits **a trustworthy way to test any signal idea**: frozen rules, held-out cases, placebos, misses shown.

Viran judges on: **creativity, proof on real dated cases, interpretability (no black box)**. They explicitly don't judge dashboards.

## What Viran told us on 28 Nov (Discord, #viran)

- "Excellent way for testing/finding signals > excellently proven 1 signal. But poor/untrustful way for testing/finding signal < excellently proven 1 signal." → lead section 4 with **how we test a signal**, and show our own misses.
- FP vs FN: "the earlier the better", too many FPs is bad, "False negatives are, until some extent, worse … Best if you just explain what to tune if we want to get less FP or FN." → the tuning table (signal lab).
- Contract end dates: they already track them (incl. max renewals). Re-tenders are more certain; new demand avoids specs overfit to the incumbent. → we focus on new demand and show the lab can test their re-tender signal too.
- Proof format: "what data you saw, what you predicted out of it, and what was the actual outcome." → every case card uses exactly that.
- Data: "do whatever you want, its public domain."

## Grading criteria and where we answer each

Viran: "We judge creativity, proof on real dated cases, and interpretability (no black boxes). We don't judge dashboards or tooling."

| Criterion (pts) | Their words | Our answer | Where |
|---|---|---|---|
| Creativity (10) | "An angle or a source of signal we haven't thought of. Ways to find them automatically." | **Grants as shopping lists:** EU tender notices print their grant's number, funding lists name who will buy, and grant project pages name the instruments (Oulu BioParts). **Finding sources automatically:** ask finished tenders where they came from (read the cause off the tender, trace it back, admit the source only if a machine can reach, date and quote it). Stated opening dates as the clock for fit-out; the buying route as half the prediction; a forecast ledger that scores itself; the signal lab that backtests any idea, incl. Viran's re-tender signal | `sources/README.md`, `sources/fi_grants/BIOPARTS.md`, `sources/registry.yaml`, `forecasts/ledger.json`, `SIGNAL_LAB.md` |
| Proof (10) | "Real cases: the signal was public on date X, the tender came on date Y." | Noodi 7.5.2024 → 21.12.2025 (593 d); Oulu BioParts launch news 10.9.2025 → four calls naming the grant, 28 to 351 days later; Tampere imaging grant 16.4.2025 → call 29.8.2026 (500 d); Polish funding list 10.3.2025 → 39 of 102 funded projects with a call printing their number, median 127 days; furniture window locked before its test, 22 of 32; 27 grant traces in 11 countries; Sweden and Norway 8 of 12 worked cases; every miss shown (first window 11 of 50, Polish 50% bar, tests without enough cases) | `NIGHT_RESULTS.md`, `forecasts/FORECASTS.md`, `sources/forward_money/RESULTS.md`, `cases/` |
| Interpretability (10) | "Explicit rules, playbooks, traceable steps. No black box." | Models find and read, code decides every number. Signal registry with windows and their test results, industry playbooks, one page with a row per pipeline step, every quote matched word for word against its page (two fetch tiers, both recorded), forecast cards that show rule and date arithmetic, a ledger with its scoring rule fixed before the first score, protocols committed before each test | `PIPELINE.md`, `schema/signal_types.yaml`, `industries/`, `verify.py`, `forecasts/`, `sources/` |

Not judged: dashboards and tooling. Show the live page as a traceable walk through one prediction, not as a product.

## Links (claude.ai artifacts, private to the owner until shared from the Share menu)

| What | Link |
|---|---|
| Pitch map (whiteboard, the source of truth for the pitch) | https://claude.ai/artifact/2PrGCHZp9vpenJZLgR1CGF |
| **Proof page** (how we test a signal, held-out rounds, cases, tuning, verifier, onboarding) | https://claude.ai/artifact/AH35U6aAgGPZhLiEAqo7VP (source: `demos/proof.html`) |
| Pipeline demo (framework tree, 3 cases, traffic light) | https://claude.ai/artifact/9q1cr7sbqPVPL6SLbZNERx (source: `demos/pipeline-demo.html`) |
| Dataset field guide (ELI5 + charts) | https://claude.ai/artifact/DEmtSq1gh8kG1xcEwwYmzv (source: `demos/field-guide.html`) |
| Teaser video (58 s, 1080p, colour + physics: council decision → construction with crane physics → cutaway → green light → proof → Halkokari via DPS; team names on the end card) | `demos/teaser/teaser.mp4` (re-render: `demos/teaser/render.js`) |
| Live page | `live/` (FastAPI; live mode passed a real-key smoke test 28 Nov; public deploy pending a host, see `live/DEPLOY.md`) |
| Diagnosis: early calls (4 round-1 cases replayed with timeline + light) | https://claude.ai/artifact/RLcJa2kWu4NYJgJxYrmVbb (source: `demos/diagnosis/early-calls.html`) |
| Diagnosis: two misses (Inkeroinen timing, Vanha Vaasa route) | https://claude.ai/artifact/NCTzj5pRDmZYXzqZ4REVRH (source: `demos/diagnosis/misses.html`) |
| **One-picture explainer** (six steps on Noodi, rule + evidence + why, exam result) | https://claude.ai/artifact/Gnm3o96uZzbGXwgmZKRwjc (source: `demos/explainer/`, PNG `demos/explainer/explainer.png`) |
| Test scorecard (every test, incl. the eval_v3 night run) | https://claude.ai/artifact/X7sWsEWCkK19wf9h9YQ9YS (source: `demos/diagnosis/test-scorecard.html`) |
| **The Forward List** (every public building under construction in Finland: furniture window on a time line, door, funnel, hand check, the forecast ledger) | https://claude.ai/artifact/Y4VYjunuPS1Bcj1dGU3pC2 (source: `demos/forward/`) |


## Pitch (5–10 min)

1. **Ongelma** (20–30 s): by publication the spec is written. 36% of contracts in the data get one bid; across the EU bidders per procedure fell from 5.7 to 3.2 and single bids rose from 23.5% to 41.8% (2011–2021, ECA SR 28/2023). Noodi lab furniture: six weeks to bid on a finished spec.
2. **Keitä olemme** (10 s).
3. **Mitä rakensimme** (2–3 min, LIVE): replay Noodi on the live page as of 7.5.2024: find → read → check (every quote verbatim) → predict window + route → decide light. Hindsight: the lab-furniture call came 593 days later, inside the window; 9 Noodi-named lab tenders followed.
4. **How we test a signal** (60–90 s): the loop (idea → registry → backtest → freeze in git → held-out by announcement only → score → promote or not). Our own run: ST01 dataset test (horizon yes, date no), ST02 round 1 failed (1/17), we refitted and round 2 passed timing (3/4, tiny n). Finding: most Finnish buildings never publish a named furniture call, so the buying route is half the prediction. Signal lab: any idea, including Viran's re-tender signal, gets a frozen backtest + placebo + FP/FN tuning table. Scaling: medical equipment onboarded from the template.
5. **Predict the next tender live** (30–60 s): a new Finnish project → window, light, route. Backups below. Impact line: Finnish buyers published ~€32M of furniture contracts in 2025, about 69% tied to a building project (60% in 2024), all tendered after the spec was written; Finland's competition authority links one extra bidder on a single-bid tender to ~9% lower cost.

## Verified numbers (with sources)

| Claim | Number | Source |
|---|---|---|
| Single-bid share | 36% of lot-awards with a bid count (5,376/14,793; other dedups give 33–37%) | `analysis/single_bid.py` on `notices.parquet` |
| Bid window | median 30 days call → deadline | Viran dataset |
| Call → award | median 95 days (107 for open calls Dec 2025–Mar 2026) | Viran dataset |
| Fit-out follows construction (ST01) | **50/86 = 58%** within 36 mo, median 22 mo (IQR 13–29); 18/20 spot-checked matches correct | `analysis/results/st01_recomputed.md` (matcher v3: business ID or full name) |
| ST01 held-out (2022–23 starts, pre-registered) | 11/20 followed within 36 mo, median 28.5 mo; dated window 6/20 = 30% vs 27% random → **horizon, not a date** | `analysis/results/heldout_st01.md` |
| ST01 coverage | 53/633 CPV 39 calls (8.4%, a floor) had a flaggable construction notice, median lead 16 mo | `analysis/results/st01_coverage.md` |
| ST02 held-out round 1 (pre-registered) | 1/17 inside −14..+3 mo, **not shown** | `cases/heldout/score.md`, `RESULTS.md` |
| ST02 held-out round 2 (pre-registered) | timing **3/4 inside −17..−8 mo, pass** (95% CI 30–95%); 3/12 overall | `cases/heldout/r2/score.md`, `RESULTS.md` |
| Same frozen window, after-the-fact on 50 purchases found 29 Nov | **11/50 inside (22%)**; median purchase 5.6 months before completion; club orders 3.6 | `eval_v3/st02_window_check.md` |
| Window v2 (the year before opening), locked test on 32 new purchases | **22/32 inside (69%)** vs 8/32 for the frozen window: pass; **in the registry since 29 Nov (team decision)**; −17..−8 kept as superseded | `eval_v3/WINDOW_V2.md` |
| Finnish furniture call timing | −17.4 … −2.5 months vs stated completion (10 dated calls plus Vaaranlampi's award as an upper bound, incl. Noodi −8.3, Ikaalinen −8.6) | `cases/heldout/RESULTS.md` |
| Named furniture call never appears | 18 of 29 held-out buildings (DPS/framework call-offs, life-cycle contracts) | `cases/heldout/RESULTS.md` |
| Noodi completion stated | "Research Hub valmistuu kesällä 2026", 7.5.2024 | SRV release; `cases/evidence/ev_noo_srv_2024.json` |
| Noodi lab-furniture call | published 21.12.2025 (593 days after), bids due 2.2.2026 (43 calendar days: say "six weeks"), 4 lots with 5/3/2/3 bids, ≈ €0.29M (award header €286,600; lots sum €286,800.59) | Hilma 37017 / 61695; `cases/noodi_research_hub.json` |
| Noodi lab equipment | 9 Noodi-named tenders Mar–Oct 2026, 7 inside the default ST02 window (0..9 months; the FI window is for furniture only), 2 just after | `cases/noodi_summary.md` |
| Noodi follow-on value | **€1.28M awarded** on Noodi-named tenders (12 calls, 36 lots); 13 calls, 40 lots and €1.46M with one inferred sibling; Dec 2025–Nov 2026; 4 calls not yet awarded | `analysis/money/money_line.md`, `noodi_table.md` |
| Ikaalinen | completion ("autumn 2026") stated 16.6.2025 → furniture call 13.3.2026, 270 days | `cases/ikaalinen_school.json` |
| Neumarkt (DE) | city news 22.9.2023 "Herbst 2026" → furniture calls 13.11.2026, 1,148 days | `schema/examples/neumarkt_fire_station.json` |
| Finnish furniture spend | 2025: 81 award notices, **€32.1M** contract value (+€33.0M framework/DPS ceilings, separate); 60–69% tied to a building | Hilma; `analysis/money/money_line.md` |
| Finland public procurement | **~€38B a year** (2024: €38.3B). Do not use €45B (2022 level) | State Treasury 4.7.2025; TEM 16.6.2026 |
| EU public procurement | ~€2.6T a year; "even a 1% efficiency gain could save €20 billion per year" (quote it as the Commission's) | European Commission, single-market-economy.ec.europa.eu |
| Less competition in EU procurement | bidders per procedure 5.7 → 3.2; single bids 23.5% → 41.8% (2011–2021) | European Court of Auditors, SR 28/2023, para 36 |
| More bidders, lower cost | one extra bidder on a single-bid tender ≈ 9% lower cost (association; weaker for products) | KKV working paper, 25.2.2026 |
| Re-tender signal (Viran's) in the lab | 11/38 = 29% vs 13% random-offset placebo; median lead 3.5 mo (stated prior window) | `analysis/results/signal_lab_retender_contract_end.md` |
| Completion dates mined from tender documents (automatic) | 5,589 documents of 466 construction tenders scanned; 294 dated statements; 102 tenders state a completion date (22%; FI whole-building 45%); precision 27/30 hand-checked; backtest 0 hits / 2 resolved, 8 windows still open (documents start June 2026) | `analysis/doc_completion_mining.py`, `analysis/results/doc_completion_*`, `cases/auto/` |
| Medical equipment (new industry) | health buildings: 16/69 = 23% followed by a CPV 331 call within 36 mo vs 9% placebo | `industries/medical_equipment_st01_check.out.txt` |

**Retired numbers:** "Noodi green 447 days before the call" and the replay windows made with −17..−8 (Noodi 31 Mar–31 Dec 2025 → 31 Aug 2025–31 Aug 2026; Ikaalinen, Kokkola, Mankala, Pirha moved too; lights unchanged): window v2 became the registry's window on 29 Nov; Noodi is now green 296 days before the call. "52% / 45 of 86" (matcher v2 merged buyers), "≥ €0.98M" (mixed a budget with awards), "€45B" (2022), "10 tenders, 8 inside" (one was an inferred link), "42 days" (it is 43 calendar days). B1 "not measured", "one in seven" (18 of 120, plain fetch only) and "one in five" (27 of 120 with the rendering fetch; 31 of 120 after the blind third reading, 29 Nov ~05:30). Top-layer sentence "The light was green in time" (6 of 8, computed afterwards; still row T4) replaced by the grant sentence. "24 of 263" and "median 423 days" for Finnish lab grants (a date check removed two calls whose project page went online a day before the tender and corrected two leads: 22 of 263, median 380 days). G1 "321 days, 20 clean traces" and "up to about 10 months earlier" (re-run: 350 days, 23 clean traces; after the third reading 27 clean traces in 11 countries). "Halkokari: route OPEN, expect an open call" (route v2 says DPS since 29 Nov; join the DPS). "Noodi green 18 months before the call" (arithmetic error: 30 Sep 2024 → 21 Dec 2025 is 447 days, about 15 months; corrected 29 Nov).

## Live predictions (as of 28 Nov 2026)

Finnish ST02 window (completion − 17 .. − 8 months, furniture), light per `schema/supplier_profile.fi_furniture.yaml`; details and arithmetic in `cases/live/README.md`. None of these is scored (`live`).

| Project | Buyer | Completion stated | Furniture window | Route | Light |
|---|---|---|---|---|---|
| **Halkokari school + daycare** (€28M, Lujatalo) | Kokkolan kaupunki | April 2028 | 30.11.2026 – 30.8.2027 (superseded window; with window v2: 30.4.2027 – 30.4.2028) | **DPS** (route v2: Kokkola's last furniture purchase, 5.5.2023, was a Hansel DPS call-off; v1 said OPEN) | **green** |
| **Tays child psychiatry building** (SRV) | Pirkanmaan hyvinvointialue | early 2028 | 31.10.2026 – 31.7.2027 (open) | OPEN (thin history) | **green** |
| Mankala school, Järvenpää (renovation) | Järvenpään kaupunki | in use 1/2028 | 31.8.2026 – 31.5.2027 (open) | UNCLEAR (Hansel/Tuomi DPSs exist) | green |
| OYS L-building (child psychiatry + hospital school, NCC) | Pohjois-Pohjanmaan hyvinvointialue | autumn 2027 | 30.6.2026 – 30.3.2027 | OPEN in route v2 (OYS F went to an own open call, 2024); v1 said FRAMEWORK (Monetra joint framework, which v2 doesn't consider) | yellow for outsiders (ST09) |
| Valtari school, Ii (Skanska) | Iin kunta | autumn term 2027 | 31.3.2026 – 31.12.2026 | OPEN in route v2 (own calls, latest 2022); v1 said FRAMEWORK (Monetra) | yellow for outsiders (ST09) |
| Kamppi health centre, Helsinki (YIT) | Helsingin kaupunki | spring 2027 | 31.12.2025 – 30.9.2026 (closed) | FRAMEWORK | red: no named call, likely a framework call-off |

Kauramäki, Jyväskylä (opens Aug 2028) has a route file (Jyväskylä buys daycare furniture through its own DPS) but no saved evidence yet, so it isn't on the live page.
Live-page replays: Noodi (as of 7.5.2024), Ikaalinen, Mankala, Kokkola, Tays psychiatry. Mankala has a replay (`live/cache/mankala.json`) and evidence (`cases/evidence/ev_jar_*`) but no file in `cases/live/`.

## Repo map

| Path | What |
|---|---|
| `live/` | Live page: FastAPI SSE pipeline (find → read → check → predict → decide), replay cache, basic auth, Dockerfile, tests |
| `signal_lab.py`, `signals/`, `SIGNAL_LAB.md` | Signal lab: YAML signal idea → frozen + hashed backtest → placebos → FP/FN tuning table |
| `cases/heldout/` | Held-out ST02 rounds: protocols, frozen rules, anchors, raw cases, candidate logs, scorers, `RESULTS.md` |
| `cases/live/` | Live predictions with evidence and buying routes |
| `cases/auto/`, `analysis/doc_completion_mining.py` | Completion dates mined automatically from construction tenders' own documents → furniture predictions with verbatim quotes |
| `cases/noodi_research_hub.json`, `cases/noodi_summary.md` | Noodi verified case file and dated timeline |
| `analysis/` | DuckDB scripts and `results/` (matcher v3, held-out ST01, ST02 proxy, coverage, signal lab); `money/` money line |
| `extract_evidence.py` | Fetch page/PDF → snapshot → Claude extracts an Evidence record (verbatim quotes only) |
| `buying_route.py` | Hilma eForms API → OPEN / DPS / FRAMEWORK / UNCLEAR |
| `verify.py` + `VERIFY.md` | 21 checks (R01–R04, C01–C17): schema, no future evidence, frozen windows, honest outcomes, quotes in snapshot, dataset cross-check in local time |
| `onboard_industry.py`, `industries/` | Playbooks: furniture, lab (reviewed); modular buildings, AV/IT, medical equipment (drafts); `ONBOARDING_DEMO.md` |
| `schema/` | Case-file schema, signal registry (`signal_types.yaml`, ST01–ST11), supplier profiles, examples |
| `forecasts/` | Pitch forecasts: `FORECASTS.md` (5 hand-picked cards, re-checked same day), `OPEN_WINDOWS.md` (automatic, population buildings not open yet), `FORWARD.md` (automatic forward list from all Hilma construction notices), `club_terms.py` (re-reads each club's own notice: term, options, winner status; `club_terms_audit.md`), `money_poland/` |
| `demos/` | Artifact sources (`proof.html`, `pipeline-demo.html`, `field-guide.html`) and `teaser/` |

## Running it

```bash
pip install -r requirements.txt fastapi uvicorn
python -m pytest -q tests live/tests eval_v3/tests eval_intl/tests forecasts/tests sources/tests
python verify.py --dataset <path>/win-before-the-tender-drops/data/notices.parquet
python signal_lab.py signals/st01_furniture.yaml --dataset <path>/data/notices.parquet
python cases/heldout/score.py && python cases/heldout/r2/score.py
LIVE_USER=judge LIVE_PASSWORD=... uvicorn app:app --app-dir live --port 8080      # replay works without keys
docker build -f live/Dockerfile -t pretender-live . && docker run -p 8080:8080 -e LIVE_USER=.. -e LIVE_PASSWORD=.. -e ANTHROPIC_API_KEY=.. -e HILMA_API_KEY=.. pretender-live
```

Secrets go in `.env` (git-ignored) or the environment: `ANTHROPIC_API_KEY`, `HILMA_API_KEY` (free self-service at hns-hilma-prod-apim.developer.azure-api.net). Dataset: `viran-ai/win-before-the-tender-drops` on Hugging Face (gated; accept terms, then `hf download ... --repo-type dataset`). `analysis/*.py` expect the dataset folder as the working directory.

Hilma API: search `POST https://api.hankintailmoitukset.fi/avp/eformnotices/docs/search` (filter on `organisationNationalRegistrationNumber`; quote hyphenated names as phrases); full notice `GET https://api.hankintailmoitukset.fi/avp-eforms/external-read/v1/notice/{noticeId}` (base64 eForms XML). Expect 429s under load; retry with backoff. Some English-only notices have no Finnish title in the index: search by business ID.

## Diagnosis of the held-out failures (28 Nov evening)

Source: `demos/diagnosis/` (pages + README), computed from `cases/heldout/score.json` and `r2/score.json` with each round's frozen window; "green from" = window start − 6 months, never before the statement date.

**Score the light, not only the window.** For the 11 held-out buildings with a visible call or award:

| Outcome | Cases |
|---|---|
| Light green 4–15 months before the call/award | 8 (median ≈ 7 months; with the FI −17..−8 rule ≈ 9.5 months; for award-only cases the call came earlier, so these are upper bounds) |
| Green 12 months before (Liminga, award only) | 1 |
| Green only 31 days before (Uusikaupunki: the statement itself came 31 days before the call) | 1 |
| Call before any possible green (Oulu Saari: call 19.6.2024, our statement 20.3.2025) | 1 |

→ **"Green with ≥ 1 month to act": 9/11** (Uusikaupunki at 31 days is borderline). This is a candidate headline metric next to the window score; it is computed post hoc, so present it as a diagnosis, not a pre-registered result.

**Strict light score (computed, `cases/heldout/light_score.*`, on the proof page):** **6/8 dated calls in time** (95% CI 41–93%); the 9/11 above counts the three award-only cases as if the award were the call. Not in time: Saari (late signal) and Uusikaupunki (statement after the window closed). False greens: 15 of 29 (5 with DPS/framework evidence a supplier could have joined). Naive "green from the statement" baseline: 7/8 in time, but suppliers wait a median 364 days on green against 200 with the timed light. Vaaranlampi: green at most 136 days before the call, not "at least" (fixed on the diagnosis page).

**The four round-1 "early" misses** (call before the window): Inkeroinen 26 d early, green 157 d before; Vaaranlampi ≥ 47 d early (award only, call date unknown), green at most 136 d before the call (it came on or before the award); OYS F 36 d early, green 147 d; all three fall inside the refitted round-2 window. **Saari** (103 d early) is the only real failure: a late signal. The call text itself already stated the opening ("loppuvuodesta 2025"), nine months before the news story we used.

**Vanha Vaasa (round 2, no public call):** the hospital (business ID 0244688-2), not the builder Senaatti (1503388-4), bought the first furnishing as a call-off under Hansel's Toimitilakalusteet DPS (decided 4.9.2025, €175,000, Isku Spaces; only the award was published 25.10.2025). `buying_route.py` said OPEN because it checked the builder's ID only.

**Route check in the held-out set:** of the 18 buildings with no named call, the recorded verdict was OPEN 6, UNCLEAR 4, FRAMEWORK 2, not recorded 6.

## Route test (28 Nov night): construction project → open call / DPS / framework

Source: `route_test/` (PROTOCOL.md, RESULTS.md, buildings.md). Ground truth is read from Hilma award notices and their linked parent notice. Prediction made 365 days before each award, using only earlier notices. Rule frozen in `00aca4c` before the test run.

- **Test period (2025–2026, n = 65 published fit-out furniture purchases):** when v2 says DPS it is right **14 of 15** times, and it catches **14 of 22** DPS purchases. The old `buying_route.py` logic caught **1 of 22**.
- **Pre-registered accuracy criterion failed:** 51% against 66% for always-OPEN. Mostly FRAMEWORK predictions, which can't be scored because call-offs go unpublished; 8 of the 13 were the buyer re-tendering its own framework. Say this openly.
- **Building level:** v2 uses the owner's and the user's business IDs. Vanha Vaasa is DPS as of 29.8.2023 only with the hospital's ID added; Astra is DPS. v2 right on 8 of the 12 visible purchases, v1 on 6.
- **Correction:** Vaaranlampi (Rovaniemi) was a **DPS call-off** under Hansel's school-furniture DPS, not an early open call. The diagnosis pages (`demos/diagnosis/`) still show it as an early call; fix before the pitch. Early open calls are then 3: Inkeroinen, OYS F, Saari.
- **Wired in (28 Nov late):** `buying_route.check(buyer, cpv, as_of, user_ids=[...])` now returns the route v2 verdict (`verdict`), the old one (`verdict_v1`), the notice behind it (`last_purchase`) and a route-specific action. CLI: `--user-id` (repeatable). The live page shows the evidence behind the verdict first. Replays rebuilt for Kokkola (route now DPS), Tays (OPEN) and Mankala (UNCLEAR): light, window and quotes unchanged; 18/18 live tests pass; `verify.py` 0 failures. Noodi and Ikaalinen replays unchanged (v2 gives the same verdicts).
- **Dated route predictions:** `cases/live/routes/ROUTE_PREDICTIONS.json` (made 28.11.2026), one JSON per project. Check them as purchases appear: this is the prospective test.
- **Diagnosis page fixed:** Vaaranlampi is shown as a DPS call-off (artifact v3). The local `demos/early-calls.html` and `demos/diagnosis/early-calls.html` match.
- **Caveat on Kokkola DPS:** the evidence is an office-furniture DPS call-off; Halkokari is a school. Hansel's school furniture sits in a separate DPS, and a new joint procurement for it is being prepared ("Päiväkoti- ja koulukalusteet 2027"). Say "Kokkola has bought furniture through Hansel's DPS; join the school-furniture DPS" rather than claim certainty.
- **Pitch line:** "We tell a supplier which door the purchase will come through. When we say 'join the DPS', we were right 14 of 15 times, a year ahead."

## Framework orders: officeholder decisions (28 Nov night)

`route_test/framework_check.md` (research agent; Pori § 14, § 36 and Helsinki § 16 quotes spot-checked against the PDFs and the page). In 9 "silent" held-out buildings, 3 have a decision that names the route, all framework mini-competitions: Pori Itä-Pori (Sarastia), Kamppi (Helsinki HEL 2024-002789, armchair lots only, €77k), Lamminpää building 1 (Tuomi; not the held-out building 2). 2 more are inferred from invoices; 4 not found. Archived and searchable: CloudNC (Tampere, Pori) and paatokset.hel.fi (API). Tweb and Dynasty keep only about a month of decisions, so they can only be watched going forward. Scorecard of all tests: `demos/diagnosis/test-scorecard.html` (artifact https://claude.ai/artifact/X7sWsEWCkK19wf9h9YQ9YS).

An earlier exploratory re-score with the interim `buying_route.py` fix (`cases/heldout/route_rescore.*`, 7 of 23 verdicts right) is **superseded** by the frozen route test above; keep it only as history.

## In progress (lead session, 29 Nov night; ticked when committed)

1. ~~Live-mode smoke test with real keys~~ **passed (28 Nov, 22:33):** `bash live/run_live_smoke.sh` in a fresh cloud session of this environment (the key is stored as `ANTH_API_KEY`, because cloud sessions hide `ANTHROPIC_API_KEY`; the script maps it). All checks passed: healthz open, auth refuses missing/wrong credentials, replay five steps in order (Noodi, quotes 20/20), **live run on Valkean ruusun koulun laajennus / Ikaalisten kaupunki in 40 s of the 90 s budget, quotes 30/30 verified, window 30.6.2025–30.3.2026, light red** (correct as of today: the window has closed; the furniture call came 13.3.2026, inside it). **Still open: the public deploy** needs a host (VPS + Caddy or Fly.io, `live/DEPLOY.md`); then run `python live/smoke.py --url https://HOST --user judge --password ... --live` against it.
2. ~~Route-test results and the light-based score on the proof page; `demos/diagnosis/` linked~~ done (proof page v11): route-test frame with the 14/15 DPS line and the failed accuracy criterion beside it, building-level table, diagnosis links, Vaaranlampi labelled a DPS call-off.
3. ~~Kokkola Halkokari's route → DPS everywhere~~ done: case file (`cases/live/kokkola_halkokari.json`), `cases/live/README.md`, proof page (v12), the live-page replay (already route v2) and the teaser's closing shot. The light stays green: a DPS learned from purchase history can be joined any time, so no ST09 cap (same as the live page); the action changed from "expect an open call" to "join the DPS", with the office-furniture caveat.
4. ~~Teaser under 60 s with team names~~ done: 58.0 s, 18.4 MB; end card "Clauded Vision · Foresee → Collect → Match → Qualify · Roope S. and Matias A."; Halkokari shot says "Green today: Kokkola has bought through Hansel's DPS. Join it now."

## Night of 29 Nov: eval_v3 (done; full report `eval_v3/NIGHT_REPORT.md`)

- **What it is:** route, coverage and re-tender prediction for building fit-outs, evaluated with buildings split by **buyer**
  (sha1 of the business ID; all 76 previously studied buyers forced into practice), rules frozen in git before the exam
  (`668550b`, 29 Nov 01:43; `eval_v3/FREEZES.md`), one exam run, exam answers looked up blind to the predictions.
- **Results:** practice (development) v3 **38/47** (v2 32/47, always-OPEN 18/47; DPS 7/7, framework call-off 16/18). Exam: only
  **1 of 25** buildings had a findable route (v3 right) → route rule **not testable** on the exam; v3 commits on 13/25. Re-tender
  window **1 of 4, fail**. **Exam B** (pre-registered addendum, same frozen rules, 26 published purchases by exam buyers): v3 11/26,
  v2 14/26, always-OPEN 9/26 (v3's "any call-off in 4 years" step hurt; the live page keeps v2). Coverage check: "yes" meant a call-off 21/25 times on practice; it never says "no" (Hansel is open to all).
  Sources: `eval_v3/TRAIN.md`, `eval_v3/RESULTS.md`; scorecard section added (link below).
- **Live page:** coverage line ("Covered by X's framework …, expires Y; holders A, B") and re-tender window from the frozen
  coverage check (`live/route_v3.py`, furniture only); replays rebuilt, light/window/quotes/route unchanged; Docker image fixed
  (`industries/` + eval_v3 modules copied) and re-verified; live-mode smoke test with real keys passed again 29 Nov 01:51 (exit 0,
  live run 70 s of 90, quotes 29/29).
- **One-picture explainer:** `demos/explainer/` (PNG + page; link below): six steps on Noodi, each with a plain sentence, the
  rule, the real evidence and why we chose it, plus the exam result.
- **After 02:00 (details in `NIGHT_RESULTS.md`, `PIPELINE.md`):** research passes finished; automatic evidence finder (Parallel Task
  API + word-for-word quote check) validated, 21/21 verified answers agree with the agents; completion dates checked (61 of 88 within
  3 months); international TED test pre-registered but not powered (not run); Finnish hospital-equipment cases (97 named calls);
  5 pitch forecasts with a same-day "not published yet" check (`forecasts/FORECASTS.md`); optional Parallel finder on the live page.
- **After 04:00:** club term check (`forecasts/club_terms.py`): each club's own notice re-read for term, option years and winner status, notices up to the prediction date only; 5 of 8 frameworks extend past the date the frozen check reads; Numera's "Irtokalusteet" (Mankala's door) has no holders yet, and the Mankala card now says so. On the cards and the live page (Mankala and Pirha replays rebuilt, coverage field only). Automatic forecasts: `forecasts/OPEN_WINDOWS.md` (population buildings not open yet: 4 open by the rule, 5 by hand) and the forward list `forecasts/FORWARD.md` (every public building under construction in Hilma: 133 found, 70 opening dates confirmed (+22 with more fetchers), 86 open furniture forecasts; hand check 43 of 50 opening quotes right; rules committed before the run). Swedish forward list from TED: `forecasts/FORWARD_SE.md` (51 open forecasts, 19 of 20 opening quotes right). Collector answers re-verified with Hilma XML and a rendering fetch (`eval_v3/reverify_tier2.md`). Finnish lab-equipment grants: `forecasts/money_finland/GRANTS.md`. **Ledger:** every forecast in one file (`forecasts/ledger.json`, 251 rows: Finland 97, Sweden 49, Norway 42, Croatia 63), scored by `python -m forecasts.ledger score` (run it weekly; a person reads matches and records rejections in `forecasts/ledger_rejections.json`). Dashboard: The Forward List (link above).
- **The route the live page shows is still v2** (frozen; it drives the light). v3 is in `eval_v3/` and the explainer; for Noodi
  they differ (v2: office framework; v3: own open call, which matches the real lab-furniture call).

## Before the pitch (open)

- **Deploy the live page** behind a password (host still to choose). Live mode itself passed a real-key smoke test on 28 Nov (40 s, quotes 30/30).
- **Share the artifacts** (proof page, pipeline demo, field guide) from their Share menus; they are private.
- Pitch-map open questions: pitch language, who builds what.
- ~~Light-based score on the proof page~~ done: strict 6/8 dated calls (see Diagnosis), labelled post hoc, diagnosis pages linked.
- **Suggested split:** technical (live page deploy + live test, proof-page score, route-check fixes, numbers check) vs business (pitch script and slides, rehearsal of the live switch with a fallback, Viran booth questions: is lab equipment a core customer group, what happens on a green light; hub write-up; Q&A prep; teaser end card; sharing the artifacts). Words owned by the business side, numbers by the technical side; freeze numbers at an agreed time Sunday morning.

## Known issues

- **Still showing the superseded window (−17..−8):** the teaser video (`demos/teaser/`); the proof page and the pipeline demo now carry a dated note at the top saying they predate the change; `analysis/doc_completion_mining.py` outputs in `cases/auto/` were made with it. Everything that reads the registry now uses window v2.
- **Club check (frozen v3) end dates:** it reads one end date per club and ignores option years; it also counts a framework from its call notice before any award. Measured: 5 of 8 frameworks with eForms notices have options it ignores; Numera's "Irtokalusteet" (Mankala's door) has no holders yet. `forecasts/club_terms.py` re-reads each club's own notices; the forecast cards quote it (`forecasts/club_terms_audit.md`).
- **ST02 is still a hypothesis.** The FI furniture window in the registry is window v2 (−12..0 months) since 29 Nov, after its locked test (22 of 32); promote ST02 to calibrated at ≥ 20 more dated calls scored forward. The superseded −17..−8 (round 2: 3 of 4) stays in the registry. Other countries and divisions keep 0..9.
- **ST01 gives a horizon, not a date** (held-out window no better than random).
- **`buying_route.py`:** fixed on 28 Nov (owner + user IDs, furniture-only CPV/title filter, call-off awards counted, tests). Its held-out re-score shows the route is still weak (7 of 23 verdicts right; "open call" predicted for 8 buildings where nothing visible appeared). Users/owners were found from the case text by hand; a shared business ID can't separate a city from its units.
- **No project monitoring yet:** held-out cases used one completion statement each; the live page is one-shot. Saari shows the cost (a later statement than the buyer's own notice). Planned: monthly re-check of yellow/green projects (Hilma by owner + user ID, Parallel search on the project name, document-mined completion dates), each new statement stored as dated evidence, window recomputed, drift shown; then an as-of replay with all statements.
- **Re-tender signal** in the lab uses a stated prior window (no train split: contract ends are mostly 2026–30); renewals untested (n=3). Back-fill award end dates from the TED API to score it properly.
- **Medical equipment** playbook is a draft; its lab run has n=4.
- **Neumarkt and Alter do Chão** quotes have no saved snapshots (C16 warns).
- Page-metadata dates don't count as proof (C07). Hilma notice web pages are JS-rendered: use the API.
