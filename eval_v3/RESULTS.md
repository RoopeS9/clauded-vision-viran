# eval_v3 results: the single test run

Rules frozen at `668550b` (29 Nov 01:43 Helsinki, `eval_v3/FREEZES.md`); test run once at 01:43–01:46 (`eval_v3/test_run/predictions.json`,
commit `82d57cf`), before any test truth was looked up. Test truths were then investigated **blind to the predictions** by three
agents, two passes each (`eval_v3/truth/test/`, logs `log_A.md`, `log_B.md`, `log_retender.md`). Scoring definitions were committed
before the test run (`eval_v3/score_test.py`, `4d6f9f6`). Nothing was changed after the test run.

## Five-line summary
1. **Route precision on test:** v3 said OPEN 8, FRAMEWORK_CALL_OFF 4, DPS 1, UNKNOWN 12 (n = 25). Only **1 of 25** test buildings has a
   findable route (Kaarina lukio: OPEN, Hilma EF-58678); v3, v2 and always-OPEN all got it (1/1, 95% CI 0.21–1). Precision for DPS and
   framework call-offs is **not testable** on test (0 scorable predictions). Development numbers (train, n = 47 scored, not held out):
   v3 DPS 7/7, framework call-off 16/18, OPEN 15/17; overall v3 38/47, v2 32/47, always-OPEN 18/47.
2. **Commitment:** v3 committed on **13/25** test buildings (52%, CI 33–70%) and said UNKNOWN on 12/25; v2 committed on 11/25.
   Ground truth: **24/25 UNKNOWN** after two passes over Hilma (owner and user IDs), decisions, minutes and news.
3. **Coverage check:** test: not testable (the one known route, an own open call, had coverage "possible"; no "yes"/"no" unit has a
   known route). Train (development): "yes" → a call-off in 21/25; "possible" → a call-off in 7/22; "no" is never produced, because
   Hansel's DPSs are open to every Finnish public buyer.
4. **Re-tender timing:** of 12 test re-tender units, the frozen filter judged **4 eligible** (the buyer's own furniture framework; all with
   an assumed end date). **1 of 4** new calls landed inside the predicted window (25%, CI 5–70%): Fintraffic's new call of
   26 Apr 2026, inside 14 Jan 2025 – 6 Jun 2026. The other 3 had **no re-tender at all** by 28 Nov 2026, after their windows closed
   (Sastamala, whose real period ended 30 Apr 2023; two Tiera "Kalusteiden kilpailutus" calls from 2022). The 8 units the filter
   excluded: the blind truth agent independently found 5 to be call-offs under Hansel's DPS and 2 not furniture (lab equipment,
   an ICT channel): **7 of 8 confirmed**. The 8th, the Defence Forces' foam mattresses, is outside our furniture filter by design; its
   re-tender (22 May 2025) would have fallen inside the window the rule gives (25 Sep 2024 – 15 Feb 2026; computed after the fact).
5. **Silent buildings:** test: **not testable** (0 test buildings with a known non-OPEN route; the scoring script prints `False`
   for "more than always-OPEN" because 0 > 0 is false). Train (development): v3 explained 23/29, v2 18/29, always-OPEN 0/29.

## Pre-registered pass criteria (PROTOCOL.md)
| Criterion | Test result | Verdict |
|---|---|---|
| (1) v3 precision ≥ 0.6 on DPS and on framework call-offs, if ≥ 5 predictions of that class | 0 scorable DPS / framework predictions (1 DPS and 4 framework predictions, all on UNKNOWN truths) | **not testable** |
| (2) v3 explains more silent test buildings than always-OPEN | 0 silent test buildings with a known route | **not testable** (script: `False`) |
| (3) re-tender windows contain ≥ half of observed re-tender calls | 1 of 4 eligible (25%, CI 5–70%); 3 never re-tendered | **fail** |

## What the test shows
- **The route of small buyers is invisible in public data.** The buyer-hash split put every buyer we had studied (Helsinki, Tampere,
  Oulu, Kokkola, the held-out buyers: 76 IDs) into train, so the 25 test buildings belong mostly to smaller municipalities and wellbeing counties,
  plus Kuopio, Kotka and the University of Jyväskylä: Mynämäki, Sipoo, Kajaani, Siikajoki, Kalajoki, Askola, Kotka, Kankaanpää, Närpes, Nousiainen, Tervo,
  Sastamala, Kaarina, Ruokolahti, Kuopio, Juva, Varkaus, Etelä-Karjala, Jyväskylä University. For 24 of them no document names how the
  furniture was bought: no Hilma notice naming the building, no decision found, no news. Train looked better because it is full of
  Helsinki and Tampere, whose decisions are online and name the framework.
- **So the test neither confirms nor refutes the route rule.** It does show where the method's evidence runs out, which is the same
  place a supplier's visibility runs out: a buyer that buys under thresholds, through a framework call-off or a DPS call-off that
  doesn't name the building leaves no trace.
- **Weak evidence (not scored, listed for honesty):** three test truths carry an `inferred_label` in their notes. JY normaalikoulu:
  a Hansel DPS call-off by the university (EF-15452, €60k) that doesn't name the school; v3 said **DPS**. Riistavesi: the design-and-build
  description lists "koulun irtokalusteet" as an option, exercise unverified; v3 said UNKNOWN. Pehula (Sastamala): first-time
  furnishing €369k in the 2025 accounts, route unknown; v3 said OPEN.
- **Population errors found by the truth agents** (the frozen population isn't edited): several test completion dates are wrong
  (Askola lukio opened autumn 2025, Hovinsaari daycare 29 Jun 2026, Kalajoki's building is Pohjankylän päiväkoti, opened
  29 Sep 2025). These shift prediction dates, not the route question.

## Per building (test)
| Building | Type | v3 (rule) | v2 | Coverage | Truth |
|---|---|---|---|---|---|
| Laurin koulu (Mynämäen) | school | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Sipoon pelastusasema (Sipoon) | rescue station | OPEN (own_calls) | OPEN | possible | UNKNOWN |
| Kajaanin paloaseman (Kajaanin) | rescue station | OPEN (own_calls) | DPS | yes | UNKNOWN |
| Mäkelänrinteen tehostetun palveluasumisyksikön (Siikajoen) | care home | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Kalajoen terveyskeskus (Kalajoen) | hospital health | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Askolan lukion (Askolan) | school | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Paavolan monitoimitalon (Siikajoen) | school | OPEN (own_calls) | OPEN | possible | UNKNOWN |
| Jy-09407 normaalikoulun () | school | DPS (past_calloff) | DPS | possible | UNKNOWN |
| Hyvinvointialueen joutsenon paloaseman () | rescue station | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes | UNKNOWN |
| Kalajoen varhaiskasvatuskeskus (Kalajoen) | daycare | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Pehulan monipalvelukeskus (Sastamalan) | care home | OPEN (own_calls) | OPEN | yes | UNKNOWN |
| Hovinsaaren päiväkoti (Kotkan) | daycare | OPEN (own_calls) | OPEN | possible | UNKNOWN |
| Hongon päiväkoti (Kankaanpään) | daycare | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Pjelax skola (Närpes stad - Närpiön) | school | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Henrikin yhtenäiskoulu (Nousiaisten) | school | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Tervon yhtenäiskoulu (Tervon) | school | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Sylvään koulun (Sastamalan) | school | FRAMEWORK_CALL_OFF (joint_central_named) | OPEN | yes | UNKNOWN |
| Kaarinan lukion (Kaarinan) | school | OPEN (own_calls) | OPEN | possible | OPEN |
| Hyvinvointiasema (Ruokolahden) | hospital health | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Karhulan päiväkoti (Kotkan) | daycare | OPEN (own_calls) | OPEN | possible | UNKNOWN |
| Pirtin koulu (Kuopion) | school | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes | UNKNOWN |
| Riistaveden yhtenäiskoulu (Kuopion) | school | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Kuunsilta palvelutalo Juva (Etelä-Savon Hyvinvointialue) | care home | UNKNOWN (none) | UNKNOWN | possible | UNKNOWN |
| Varkauden pelastusasema (Varkauden) | rescue station | OPEN (own_calls) | OPEN | possible | UNKNOWN |
| Saarikellon päiväkoti (Kuopion) | daycare | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes | UNKNOWN |

## Re-tender units (test)
| Unit | Title | Predicted | Window | Truth | New call |
|---|---|---|---|---|---|
| Sastamalan kaupunki (0144411-3_OLD-36102) | Toimisto- ja muut kalusteet | retender in window assumed end | 2022-10-10 – 2024-03-01 | not retendered yet | – |
| Puolustusvoimien logistiikkalaitos (0952029-9_OLD-78846) | Vaahtomuovipatjat 2021-2025 | not eligible | – | retendered | 2025-05-22 |
| Kuntien Tiera Oy (2362180-3_OLD-98015) | Tiera verkkokauppa plus - ICT-laitteiden, -palveluiden ja -o | not eligible | – | retendered | 2024-06-18 |
| Liikenteenohjausyhtiö Fintraffic Oy (2942108-7_OLD-97063) | Toimisto- ja valvomokalusteet | retender in window assumed end | 2025-01-14 – 2026-06-06 | retendered | 2026-04-26 |
| Kuntien Tiera Oy (2362180-3_OLD-101342) | Kalusteiden kilpailutus | retender in window assumed end | 2025-02-11 – 2026-07-04 | not retendered yet | – |
| Kuntien Tiera Oy (2362180-3_OLD-106627) | Kalusteiden kilpailutus | retender in window assumed end | 2025-05-14 – 2026-10-04 | not retendered yet | – |
| Tulli (0245442-8_EF-1506) | Tulli - Luokka 1: Toimitilakalusteet 2021–2025 (DPS) | not eligible | – | not retendered yet | – |
| Luonnonvarakeskus (0244629-2_EF-3204) | Laboratoriolaitteiden hankinta 2023-2025 Luonnonvarakeskukse | not eligible | – | retendered | 2024-02-11 |
| Liikenteenohjausyhtiö Fintraffic Oy (2942108-7_EF-7438) | Fintraffic - Toimitilakalusteet 2021–2025 (DPS)  | not eligible | – | retendered | 2026-04-26 |
| Rikosseuraamuslaitos (0312081-7_EF-14297) | Toimitilakalusteet 2021–2025 (DPS) - Vantaan ja Vaalan uudis | not eligible | – | not retendered yet | – |
| Jyväskylän yliopisto (0245894-7_EF-15452) | Luokka 1- Toimitilakalusteet 2021–2025 (DPS) - Jyväskylän yl | not eligible | – | not retendered yet | – |
| Vaasan yliopisto (0209599-8_EF-46945) | Vaasan yliopisto - Luokka 1 Toimitilakalusteet 2021–2025 (DP | not eligible | – | not retendered yet | – |

Lesson: the window assumes a buyer's own framework will be re-tendered near its end. On test, 3 of 4 weren't re-tendered at all
(one-off calls read as frameworks, or a buyer that moved to a central system), and all 4 ends were assumed (publication + 4 years).
A re-tender prediction needs a stated end date and evidence that the framework was actually used.

## Exam B (pre-registered addendum, `PROTOCOL_B.md`, run after exam A with the same frozen rules)
Because exam A couldn't test the route rule, exam B started from **published** furniture purchases by exam buyers (26 purchases,
2023–2026; truth from the notice by the frozen labeller: DPS 17, OPEN 9). **v3 11/26 (42%), v2 14/26 (54%), always-OPEN 9/26 (35%).**
v3's DPS precision 8/13 = 0.62 passes criterion (1) barely; framework call-offs not testable. v3 loses to v2 mainly because its
"any call-off in 4 years" step called three Defence Forces open calls DPS. Details: `eval_v3/exam_b/RESULTS_B.md`.

## Exam A re-scored with collector truths (rule committed before the collector ran on test, `2785d9b`)
A batch collector (`collect/parallel_task.py`, Parallel Task API, one structured question per building, every quote re-checked word
for word against the fetched page) was validated on the 109 practice buildings first: where the agents had found a route, its raw
answers agreed 41 of 44 times and its **verified** answers 21 of 21 (14 of 14 before a quote-check fix: the fetched page is now canonicalised exactly as verify.py does); it added 7 verified labels the agents missed; the whole run took
about 10 minutes (`eval_v3/truth/collector/train/`). Run blind on the 25 exam buildings, it added **2 verified truths** (the same 2 before and after the fix):
- **Pehula (Sastamala): framework call-off** (Sastamala minutes: "Tuomi Logistiikka Oy pyysi Sastamalan kaupungin toimeksiannosta
  tarjouksia Pehulan monipalvelukeskuksen irtokalusteiden hankinnasta minikilpailutuksen…"). v3 said OPEN: **miss**; its coverage
  check said **covered: yes**: right.
- **Paavola (Siikajoki): open call**, v3 right, **but leaked**: the purchase (published 19 Mar 2023) came before the unit's prediction
  date (31 Aug 2023, from a late completion estimate), and v3's evidence is that purchase itself. The automatic leak check missed it
  (the truth cites a different site for the same tender), so it was flagged by hand and is scored both ways.

| | with Paavola (n = 3) | without the leak (n = 2) |
|---|---|---|
| v3 | 2/3 | **1/2** |
| v2 | 2/3 | 1/2 |
| always-OPEN | 2/3 | 1/2 |

Conclusion unchanged: the furniture exam can't separate the rules (n = 2). Lessons for the next design: truth must be visible by
construction, and a unit whose purchase precedes its prediction date must be dropped, not predicted (both built into `eval_intl`).

## Reproduce
`python -m eval_v3.score_test` (JSON with every number above, intervals included). The test run itself refuses to run again
(`eval_v3/run_test.py`).
