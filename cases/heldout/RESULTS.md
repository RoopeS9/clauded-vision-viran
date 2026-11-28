# Held-out tests of ST02 ("completion date announced → furniture tender"): what we found

Two pre-registered rounds on Finnish public buildings. In each round the rule was frozen in a git commit before the cases
were collected; cases were picked by their completion announcement only, every candidate is logged, and misses count.

| | Round 1 | Round 2 |
|---|---|---|
| Rule frozen | `8991bca` (before any outcome) | `45c5385` (before any round-2 case was collected); anchors `c4dd02d` (before outcomes) |
| Window (months vs stated completion) | −14 .. +3 (dataset proxy, mostly German) | **−17 .. −8** (fitted on round 1 + Noodi + Ikaalinen) |
| Cases | 17 (`raw/`, logs `candidates_log_t1/t2.md`) | 12 (`r2/raw/`, logs `r2/candidates_log_t3/t4.md`) |
| Pre-registered test | hit rate ≥ 50% and ≥ 15 pts over random | timing: ≥ 60% of visible dated calls inside the window |
| Result | **1/17, not shown** (random baseline 5%) | **3/4 = 75%, pass** (95% CI 30–95%; n is tiny) |
| Overall (visibility × timing) | 1/17 | 3/12 |
| Named furniture call or award visible in Hilma | 6/17 | 5/12 |

Sensitivity, round 2: without Tuusula (the agent saw a council agenda naming furniture suppliers before selecting it,
declared in the log) timing is 2/3. Counting Kokkola's CPV 39 teaching-supplies call as a match (not furniture, so excluded
by the protocol) gives 4/5. Uusikaupunki's completion statement came 3 months before completion, after its window had
closed: a late statement, scored as a miss. Vanha Vaasa bought under Hansel's furniture DPS; only the award is public, so its
call date is unknown and it counts as no hit.

## What the two rounds taught us
1. **The method caught its own bad rule.** Round 1's window came from a dataset proxy and failed on Finnish cases. We
   didn't move the goalposts: we refitted on round 1 as training data, froze a new rule, and tested it on new cases.
2. **Finnish furniture calls come about a year before completion.** All visible calls in both rounds (−15.6 is Vaaranlampi's award; its call came earlier):
   −17.4, −15.6, −15.2, −14.9, −13.6, −12.9, −12.5, −8.4, −2.5 months; Noodi −8.3, Ikaalinen −8.6. By the time a building is
   "nearly finished", the furniture spec is usually written.
3. **Most buildings never publish a named furniture call** (18 of 29 across both rounds). They buy through framework or
   DPS call-offs (Hansel's school-furniture DPS appears repeatedly), life-cycle contracts, or another body. So the buying
   route is half of the prediction: a supplier who isn't on the DPS or framework a year before completion can't bid at all.
   `buying_route.py` reports that route; its verdicts were wrong in several round-1 cases (it matched unrelated frameworks), so
   it needs the same held-out treatment next.

## Status
ST02 stays a **hypothesis** in the registry: round 2 passed, but on 4 dated calls. Promote it when a third round reaches
at least 20 visible dated calls. The round-2 window is what the live page uses for Finnish buyers.

Scripts: `score.py` (round 1), `r2/score.py` (round 2). Both read only the frozen rule, the anchor table and the raw files.

## Light score (exploratory, added after the outcomes were seen)

The window score above stays the headline. This is a second, supplier-centred metric. It was defined **after** the outcomes
were seen (from the two diagnosis pages: https://claude.ai/artifact/RLcJa2kWu4NYJgJxYrmVbb early calls,
https://claude.ai/artifact/NCTzj5pRDmZYXzqZ4REVRH two misses), so it is **exploratory, not pre-registered**. We propose it,
with the definition below frozen, as a pre-registered metric for round 3. Script and per-case table: `light_score.py`,
`light_score.md`, `light_score.json`.

**Definition.** For each case, take the window frozen for its round (round 1: −14..+3 months, round 2: −17..−8 months) and the
supplier profile's runway (`schema/supplier_profile.fi_furniture.yaml`, `verify.triage_light`): the light is green once the
window opens within 6 months and stays green until the window closes; it is never green before the statement's `made_as_of`
(stage L3 assumed met, since every case is picked on a stated completion date). **In time** = green at least 30 days before the call.

| | Result |
|---|---|
| Visible cases | 11 = 8 dated calls (4 + 4) + 3 award-only (Vaaranlampi, Limingan koulukoti, Vanha Vaasa) |
| **In time, dated calls** | **6/8** (95% CI 41–93%): Inkeroinen 157 days of green, Lieto 193, OYS F 147, Tuusula 321, Ähtäri 446, Lappeenranta 207 |
| Not in time | Saari: call 274 days **before** the statement (late signal; light never on). Uusikaupunki: statement came after the window had closed, so never green (call 31 days after the statement) |
| Called while light was yellow | 0 |
| Award-only (call date unknown, not scored) | light turned green 136 / 366 / 665 days before the award notice; the call itself was earlier |
| Reconciling "9 of 11" from the diagnosis | = 6 dated in time + the 3 award-only cases counted as if the award date were the call date. Strict score is 6/8. For Vaaranlampi the diagnosis' "at least 136 days" is an upper bound: the call was on or before the award, so at most 136 days after green |
| False greens (window closed, no named call or award) | 15 of 29. With DPS/framework evidence in the case file: 5 (Tuira, Lamminpää, Astra, Gesterby, Piispanmäki), which a supplier could have joined. Without: 10 |
| Still green, window open on 28 Nov 2026 | 2 (Ylöjärvi Valo, Tampere city hall): not a miss yet |
| Never green, no call | 1 (Lepsämä: statement after the window closed) |

**Naive baseline: green from the statement date.** The naive light is never later than the timed one, so it is in time at
least as often: 7/8 against 6/8 (it also catches Uusikaupunki, 31 days, which the rule marks red because the window had
closed). What the timing adds is less waiting and fewer false-green months:

| | Timed light | Naive |
|---|---|---|
| Days green before a dated call (6 calls after the statement, light on) | median 200 (IQR 166–292, range 147–446) | median 364 (IQR 242–444, range 170–596) |
| Green months on the 15 false greens | 216.7 | 246.2 if it switches off at window close; 456.4 if it never switches off (to 28 Nov 2026) |

Timing roughly halves the wait on a green light (200 against 364 days) but saves only about 12% of false-green months once both
lights switch off at the window close; most of the false-green cost comes from the 17-month window plus 6-month runway
itself (about 14 green months per false green). Of that, 81 months sit on the 5 cases with DPS/framework evidence.

**Caveats.** n = 8 dated calls, so the interval is wide. The metric was chosen after seeing that three round-1 "early" calls
had a green light 4–5 months ahead, so it flatters the rule by construction; only a round-3 pre-registration can test it.
Hand labels: the DPS evidence column (`DPS_EVIDENCE` in the script, basis quoted from each raw file). Tuusula's "call" is the
15.11.2024 DPS tender request recorded as a type-29 notice, as in the round-2 scorer.
