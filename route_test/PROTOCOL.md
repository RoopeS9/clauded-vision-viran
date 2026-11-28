# Route test protocol

**Question:** when a building is fitted out, can we tell a year ahead whether the furniture will be bought through an **open call**, a **DPS** or a **framework**? The route decides what a supplier should do on a green light:

| Route | Supplier action |
|---|---|
| OPEN | Talk to the buyer before the spec is written, then bid |
| DPS | Join the DPS before the invitation (a mini-competition gives at least 10 days to bid) |
| FRAMEWORK | Partner with a framework holder, or prepare for the framework's re-tender |

## Units

Every Hilma award notice that:
- is a furniture purchase (`buying_route.is_product(n, "39")`: a CPV 391x code or a furniture word in the title),
- names a building or a fit-out in its title (regex `FIT` in `run_route_test.py`: school, daycare, library, hospital, campus, station, new build, first furnishing …),
- is not by a central purchasing body itself (Hansel, KL-Kuntahankinnat, Sarastia …),
- one per procedure.

## Ground truth (`label_route.py`)

Read from the award notice and its linked parent notice:
- **DPS:** DPS flag, "(DPS)" in the title, or the linked parent is shared with DPS-flagged or "(DPS)" notices. Vaaranlampi (Rovaniemi) is a DPS call-off by this rule, though its own flag is unset.
- **FRAMEWORK:** the linked parent is shared with other buyers' notices (a joint framework), or call-off wording in the title.
- **OPEN:** the buyer's own competition. A buyer setting up its own framework in an open competition counts as OPEN, flagged `own_framework`, since suppliers can bid.

**Known blind spot:** framework call-offs that are never published can't be labelled, so they're missing from the population. The test measures route prediction among **published** purchases only.

## Prediction (`route_predict.py`)

Made **365 days before the award notice** was published, using only notices published by then. The award's own procedure is excluded.

| Version | Rule |
|---|---|
| Baseline | Always OPEN |
| v1 | What `buying_route.check` does with the buyer's own notices: an active own DPS/framework, else own past calls → OPEN, else UNCLEAR |
| v2 | v1, plus: if there's no active own system, the route of the buyer's most recent furniture award in the last 4 years, labelled as above |

## Split

| Period | Award notices published | Use |
|---|---|---|
| dev | 2023-08-01 to 2024-12-31 | Rule may be changed after looking |
| test | 2025-01-01 to 2026-11-28 | Run once with the rule frozen in git, no changes after |

## Pass criteria (fixed before the test run)

1. v2 accuracy is above the always-OPEN baseline.
2. v2 catches more DPS purchases than v1. v1 can only catch a DPS the buyer runs itself.
3. Of the purchases v2 calls DPS, at least half really are DPS.

## Building level

The same predictor runs on the held-out buildings (`cases/heldout`) with **both the owner's and the user's business IDs**, e.g. Senaatti and the Vanha Vaasa hospital. This connects each construction project to a route. These cases were studied by hand, so they're a worked check, not a score.

## Dev log (before the freeze)

1. **First dev run** (n = 33): baseline 17/33, v1 7/33, v2 12/33. v2 caught 5 of 16 DPS purchases, and 5 of its 6 DPS calls were right. Nine errors came from unrelated "own frameworks" (outdoor furniture and fences, toys, recycled and fixed furniture); two from non-furniture history (school supplies).
2. **One fix:** predictor evidence must be indoor loose furniture: a furniture word in the title, excluding outdoor, fixed, recycled, toys, supplies and lab furniture (`route_predict.loose_furniture`). The ground-truth labeller is unchanged.
3. **Second dev run:** baseline 17/33, v1 7/33, v2 12/33, DPS caught 5/16, DPS calls right 5/6. The false FRAMEWORK calls fell from 9 to 3. 10 DPS purchases are now called OPEN: these buyers' first DPS call-off was invisible from their own history.
4. **Frozen here.** Pass criterion 1 (beat always-OPEN) fails on dev. Criteria 2 and 3 pass. No more changes before the test run.
