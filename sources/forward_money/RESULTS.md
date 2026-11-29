# Forward test of a funding list: result

Protocol and pass lines: `PROTOCOL.md` (committed before any row was linked). One run.

- List published **2025-03-10**; calls counted until 2026-11-28 (628 days).
- TED calls that mention the programme: 1504; naming an application number: 1325.

| Group on 10 March 2025 | Rows | With a call naming their number | Share |
|---|---|---|---|
| **Funded** | 102 | 39 | **38%** (95% interval 29–48%) |
| Not funded | 155 | 1 | 1% |

- Lead from the list to the first call, funded rows with a call (n = 39): median **127 days**, middle half 84 to 204, range 15 to 403.
- Of all 102 funded rows, a first call within 6 months: 28; within 12: 38; within 18: 39.
- Calls per funded row with any call: median 11, total 719.
- Product divisions of those calls (rows with at least one call in the division): 33: 36, 45: 10, 48: 8, 38: 6, 39: 5, 42: 2, 32: 2, 30: 2.

**Pass lines:** hit rate at least 50%: **fail**; median lead at least 90 days: **pass**.

## Read after the run (post hoc, not part of the pass lines)

- No call naming a 2024 application number was published before the list: the earliest is 2025-03-25, 15 days after it.
- 179 calls mention the programme without printing an application number, so the number match misses them (the floor stated in the protocol).
- Matching those calls' buyers to funded rows by name (80% of the buyer's name words in the row, `posthoc_name_match.json`) adds 3 rows: **42 of 102 (41%)**. Still under the 50% line.
- The one unfunded row with calls (KPOD.07.02-IP.10-0248/24, Zgorzelec hospital) was on the 'negative on formal criteria' list of 10 March and is on the **funded** list of 24 April 2025 (level SOLO II, after re-assessment; checked in that PDF). Its first call came on 6 October 2025. So no row that stayed unfunded produced a call.
- The other 113 application numbers on these calls end in /25: later calls for proposals in the same programme (cardiology), outside this test.
- **Is 38% only a TED effect? No.** The 63 funded rows without a TED call were looked up on Poland's national portal (ezamowienia.gov.pl, full notice text, 11 Mar 2025 to 28 Nov 2026; `bzp_posthoc.py`): the hospital was found for 43, and **1** of them has a national call naming its application number. Limits: 20 hospitals were not found by the first words of their name, and for 16 the name was too general to read every notice. So about 6 in 10 funded projects had not, in 20 months, published a call that prints their number on either portal.

