# Light-based score (exploratory)

**Exploratory. Defined after the outcomes were seen (from the diagnosis pages); not pre-registered.** The window score (`score.md`, `r2/score.md`) stays the headline. Proposed as a pre-registered metric for round 3. Script: `light_score.py`.

Light rule: `verify.triage_light` with `schema/supplier_profile.fi_furniture.yaml` (green when the window opens within 6 months, until it closes; never before the statement's `made_as_of`; stage L3 assumed met). Window of each round as frozen for it. **In time** = light green at least 30 days before the call.

| Metric | Result |
|---|---|
| Calls with a known date | 8 (round 1: 4, round 2: 4); award-only cases (call date unknown): 3; visible in all: 11 |
| **In time** (green ≥ 30 days before the call) | **6/8** dated calls (95% CI 41%–93%) |
| Calls before the statement (late signal) | 1: t2_oulu_saari |
| Calls while the light was still yellow (too early for the rule) | 0: none |
| Light green less than 30 days before the call | 0: none |
| Statement came after the window had closed (never green) | 1: t4_uusikaupunki_kirjasto |
| False greens (green, window closed, no visible call) | 15; with DPS/framework evidence 5, without 10 |
| Still green, window open on 2026-11-28 (not a miss yet) | 2: t1_ylojarvi_valo, t2_tampere_virastotalo |

## Naive baseline: green from the statement date

| | Timed light (rule) | Naive (green from the statement) |
|---|---|---|
| In time, dated calls | 6/8 | 7/8 |
| Median days green before the call (calls after the statement, light on) | 200 (IQR 166–292, range 147–446) | 364 (IQR 242–444, range 170–596) |
| Green months on false-green cases (sum over 15) | 216.7 | 246.2 (same end: window close) / 456.4 (never switched off, to 2026-11-28) |

The naive light is never later than the timed one, so it is in time at least as often. What the timing adds is a shorter wait on a green light and fewer months of green on buildings that never publish a call.

## Per case

| Round | Case | Statement | Green from | Call | Light on call day | Green lead (days) | Status |
|---|---|---|---|---|---|---|---|
| 1 | Neuvottoman koulu ja päiväkoti | 2024-08-15 | 2024-08-15 | none |  |  | false_green |
| 1 | Tervakosken koulu- ja monitoimikeskus, vaihe 1 ( | 2023-05-05 | 2023-12-30 | none |  |  | false_green |
| 1 | Inkeroisten monitoimitalo | 2023-06-21 | 2023-12-30 | 2024-06-04 | green | 157 | in_time |
| 1 | Sääksjärven koulukeskus, alakoulun laajennus | 2023-09-28 | 2023-12-30 | none |  |  | false_green |
| 1 | Liedon uusi Keskuskoulu (Taatilan yhtenäiskoulun | 2024-03-28 | 2024-09-30 | 2025-04-11 | green | 193 | in_time |
| 1 | Tuiran monitoimitalo (Tuiran koulu) | 2024-11-15 | 2024-11-15 | none |  |  | false_green (DPS evidence) |
| 1 | Itä-Porin päiväkoti (Päiväkoti Koivistoinen) | 2025-04-16 | 2025-04-16 | none |  |  | false_green |
| 1 | Vaaranlammen monitoimitalo (incl. 8-group daycar | 2023-09-21 | 2023-12-30 | award 2024-05-14 | green |  | award_only |
| 1 | Lamminpään koulu, new building (rakennus 2) | 2024-02-15 | 2024-02-15 | none |  |  | false_green (DPS evidence) |
| 1 | Koulutuskeskus Valo extension (Ylöjärvi lukio an | 2025-02-03 | 2025-02-03 | none |  |  | pending_green |
| 1 | Astra campus building, Åbo Akademi, Turku (10,20 | 2023-10-31 | 2024-03-30 | none |  |  | false_green (DPS evidence) |
| 1 | Limingan koulukoti new main building (child-welf | 2025-05-21 | 2025-05-21 | award 2026-05-22 | red |  | award_only |
| 1 | Loviisa rescue station (shared with police) | 2023-12-18 | 2024-03-30 | none |  |  | false_green |
| 1 | Oulu central library Saari (renovation of former | 2025-03-20 | 2025-03-20 | 2024-06-19 | none (before the statement) | -274 | late_signal |
| 1 | OYS 2030 hospital building F (cancer care, outpa | 2023-12-07 | 2023-12-30 | 2024-05-25 | green | 147 | in_time |
| 1 | Tampere city hall (former Virastotalo), renovati | 2024-04-10 | 2024-12-30 | none |  |  | pending_green |
| 1 | Turku substance-abuse services multi-service cen | 2024-05-30 | 2024-05-30 | none |  |  | false_green |
| 2 | Gesterbyn koulukeskus (Winellska skolan + Gester | 2024-05-23 | 2024-05-23 | none |  |  | false_green (DPS evidence) |
| 2 | Piispanmäen koulu ja päiväkoti (uudisrakennus) | 2023-02-21 | 2023-12-30 | none |  |  | false_green (DPS evidence) |
| 2 | Lepsämän koulu- ja päiväkotirakennus (modular, P | 2025-05-30 | never | none |  |  | never_green_no_call |
| 2 | Ahmon koulukeskus, vaihe 1 (yläkoulu ja lukio) | 2024-11-28 | 2024-11-28 | none |  |  | false_green |
| 2 | Riihikallion koulu (uudisrakennus) | 2023-08-08 | 2023-12-30 | 2024-11-15 | green | 321 | in_time |
| 2 | Kurun yhtenäiskoulu (uusi koulurakennus) | 2024-07-31 | 2024-07-31 | none |  |  | false_green |
| 2 | Ähtärin kampus (Sedu vocational college + Ähtäri | 2023-08-02 | 2023-12-30 | 2025-03-20 | green | 446 | in_time |
| 2 | Karhulan paloasema (main fire station of souther | 2024-12-23 | 2024-12-23 | none |  |  | false_green |
| 2 | Lappeenrannan pääkirjasto (later named Parvi), m | 2024-04-08 | 2024-04-08 | 2024-11-01 | green | 207 | in_time |
| 2 | Toholammin paloasema (fire station with EMS unit | 2025-05-23 | 2025-05-23 | none |  |  | false_green |
| 2 | Uudenkaupungin pääkirjasto, renovation (about 1, | 2025-01-13 | never | 2025-02-13 | red (statement after the window closed) |  | never_green |
| 2 | Vanhan Vaasan sairaala, new forensic psychiatry  | 2023-08-29 | 2023-12-30 | award 2025-10-25 | red |  | award_only |

## Reconciling the diagnosis' "9 of 11 visible calls"

The 11 visible cases are the 8 dated calls plus 3 award-only cases (Vaaranlampi, Limingan koulukoti, Vanha Vaasa). 9 = the 6 dated calls that were in time + the 3 award-only cases whose light turned green before the award notice (Vaaranlammen monitoimita: 136 days, Limingan koulukoti new m: 366 days, Vanhan Vaasan sairaala: 665 days). That reading counts the award date as if it were the call date. The call came before the award, on an unknown date, so the strict score is **6/8 dated calls**; the 3 award-only cases are shown separately and not scored. For Vaaranlampi the call came at most 136 days after the light turned green (the diagnosis page's "at least 136 days" is an upper bound, not a lower one).

Ylöjärvi Valo and Tampere city hall still have open windows on the evaluation date (light still green, not a miss). Lepsämä's statement came after its window had closed (never green, no call found).

False greens are counted only where the window has closed on 28 Nov 2026 and no named furniture call or award was found. "DPS evidence" means the raw file's buying-route verdict or notes show the buyer buying furniture through a DPS or framework; it is a hand label (`DPS_EVIDENCE` in the script, basis quoted there), not a verified fact about each building.
