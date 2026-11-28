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
4. **Re-tender timing:** (pending: re-tender truths)
5. **Silent buildings:** test: **not testable** (0 test buildings with a known non-OPEN route; the scoring script prints `False`
   for "more than always-OPEN" because 0 > 0 is false). Train (development): v3 explained 23/29, v2 18/29, always-OPEN 0/29.

## Pre-registered pass criteria (PROTOCOL.md)
| Criterion | Test result | Verdict |
|---|---|---|
| (1) v3 precision ≥ 0.6 on DPS and on framework call-offs, if ≥ 5 predictions of that class | 0 scorable DPS / framework predictions (1 DPS and 4 framework predictions, all on UNKNOWN truths) | **not testable** |
| (2) v3 explains more silent test buildings than always-OPEN | 0 silent test buildings with a known route | **not testable** (script: `False`) |
| (3) re-tender windows contain ≥ half of observed re-tender calls | (pending) | (pending) |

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
(pending)

## Reproduce
`python -m eval_v3.score_test` (JSON with every number above, intervals included). The test run itself refuses to run again
(`eval_v3/run_test.py`).
