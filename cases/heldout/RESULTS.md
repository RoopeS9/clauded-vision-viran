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
2. **Finnish furniture calls come about a year before completion.** All visible dated calls in both rounds:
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
