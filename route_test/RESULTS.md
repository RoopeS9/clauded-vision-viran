# Route test: results

Protocol: `PROTOCOL.md`. Rule frozen in commit `00aca4c` before the test run. Raw rows: `results_dev.json`, `results_test.json`. Building level: `buildings.md`.

## Test period (award notices 2025-01-01 to 2026-11-28), frozen rule, run once

n = 65 published fit-out furniture purchases (43 OPEN, 22 DPS). The prediction was made 365 days before each award.

| Predictor | Correct | DPS caught | Said DPS, right | Said UNCLEAR |
|---|---|---|---|---|
| Always OPEN (baseline) | 43/65 (66%) | 0/22 | n/a | 0 |
| v1 (the current `buying_route.py` logic, own notices) | 20/65 (31%) | 1/22 | 1/1 | 20 |
| **v2 (+ owner/user IDs, past call-offs)** | 33/65 (51%) | **14/22** | **14/15** | 13 |

| Pre-registered criterion | Result |
|---|---|
| 1. v2 beats always-OPEN on accuracy | **Fail** (51% vs 66%) |
| 2. v2 catches more DPS purchases than v1 | **Pass** (14 vs 1 of 22) |
| 3. At least half of v2's DPS calls are right | **Pass** (14 of 15) |

**What we can claim:** when the route check says "join the DPS", it was right 14 of 15 times, a year ahead, on purchases it had never seen. It found 14 of the 22 DPS purchases; the check we had before found 1.

**Why criterion 1 fails (post hoc, not part of the test):**
- 13 of the 32 errors are v2 saying FRAMEWORK when the purchase was the buyer's own competition. In 8 of the 13, that competition was the buyer **re-tendering its own furniture framework**: Espoo's "Irtokalusteiden hankinta 2021" was followed by "… 2026", and Savonlinna, Numera and Oulu University show the same pattern. The framework was right; what came next was its re-tender. The test can't score that.
- **The ground truth can't contain FRAMEWORK.** Framework call-offs are usually never published, so every FRAMEWORK prediction scores wrong by construction.
- 13 purchases had no furniture history before the date (UNCLEAR).
- A few purchases in the population aren't building fit-outs (e.g. technical-work tools for schools), which is noise from the title filter.

## Dev period (2023-08-01 to 2024-12-31)

n = 33 (17 OPEN, 16 DPS). Always-OPEN 17/33, v1 7/33, v2 12/33. DPS caught 5/16, and 5 of 6 DPS calls right. One fix was made on dev, before the freeze; see the protocol's dev log.

## Building level (held-out construction projects, worked check)

12 of the 29 held-out buildings have a visible furniture purchase. v1 got the route right for 6, v2 for 8.
- **Vanha Vaasa:** v2 says DPS as of 29.8.2023, but only with the hospital's own business ID added to the owner's (Senaatti). It was a DPS. v1 said OPEN.
- **Astra, Åbo Akademi:** v2 says DPS from a call-off a month earlier; it was a DPS.
- **Missed DPS:** Riihikallio (Tuusula), Vaaranlampi (Rovaniemi) and Liminga. These buyers had no earlier published DPS call-off.
- **Correction to the diagnosis pages:** Vaaranlampi was not an early open call. It was a call-off under Hansel's school-furniture DPS (`linkedNotices` 581697-2021, shared with 32 other buyers' DPS notices). The award's own DPS flag is unset.
- **Caveat:** Saari's prediction date (20.3.2025) is after its own award, so its v2 reason uses that award. It's a late-signal case; ignore its route row.

## What this means for the method

Connect each construction project to **all** the organisations that may buy for it (owner and user), and read how they bought furniture before, including DPS call-offs. That gives a reliable "join the DPS" signal. Open versus framework needs another source: buyers' procurement plans, or invoice data, as the paste suggested.
