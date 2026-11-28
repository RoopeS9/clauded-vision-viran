# eval_v3 population

Built only from Hilma **construction** notices (CPV 45*) and, for 5 units, construction/opening news. No furniture purchase, decision or invoice was read for any unit.
(One incidental exception: a search result for Sorrilan yhtenaiskoulu, Valkeakoski, showed a furniture-supplier reference page. Sorrila was **left out** of the population for that reason.)

Files: `harvest.py` (fetch), `population.py` (units), `split.py` (forced-train list + split), `retender.py` (re-tender units), `units.json`, `split.json`, `forced_train.json`, `retender_units.json`.

## Counts
- **Units: 134** = **109 train + 25 test.** 29 of the train units are the held-out buildings (forced-train, built from their raw files; 7 of them carry matched Hilma construction notices).
- Re-tender units: **126** = 114 train + 12 test.
- Forced-train buyer IDs: 76 (`forced_train.json`: held-out owners/users, route-test buyers (98 purchases), live/replay projects, framework_check Kamppi, Noodi, Ikaalinen, Jarvenpaa/Mankala).
- Straddling units (IDs in both splits): **0**. Where a building is built by a municipal property company (Tampereen Tilapalvelut, Hollolan Tilapalvelu), the owning city is added as `user_ids`; 4 units have such users, the owning cities are forced-train and each builder ID is train by hash anyway.
- 134 is within the 90-150 target, so no sampling was needed. Test units are exactly 25 (the minimum aimed at): the test set is thin and the hash split (not me) decides it.

## Split rule
Buyer ID test iff `int(sha1(id).hexdigest(),16) % 3 == 0` and not forced-train; unit test iff primary buyer test and no other ID forced-train. Unit `primary_buyer_id` is the buyer named on the construction notices (the builder), so the real furniture buyer (a city behind a property company) may differ; the `user_ids` check covers the known cases.

## By building type (train / test)
| Type | train | test |
|---|---|---|
| care_home | 2 | 3 |
| daycare | 22 | 5 |
| hospital_health | 4 | 2 |
| library | 3 | 0 |
| other | 6 | 0 |
| rescue_station | 4 | 4 |
| school | 68 | 11 |

`other` = held-out cases outside the five target types (city hall, university building, child-welfare home, social services centre, etc.); `hospital_health` includes sote centres and health stations. Libraries are scarce (3): the Hilma title search found few whole-building library projects.

## By completion year (train / test)
| Year | train | test |
|---|---|---|
| 2023 | 16 | 5 |
| 2024 | 16 | 6 |
| 2025 | 48 | 5 |
| 2026 | 29 | 9 |

## How completion was found
| Basis | train | test |
|---|---|---|
| date stated in eForms notice text | 6 | 0 |
| date stated in notice title/description (pre-eForms notices) | 40 | 10 |
| eForms duration counted from publication date (weak, +-3 months) | 6 | 4 |
| eForms planned contract period, end date | 28 | 5 |
| eForms start + duration | 0 | 1 |
| stated completion in held-out case evidence | 29 | 0 |
| web news / press release (search extract, opened=false) | 0 | 5 |

Each unit has `completion.basis` and `completion.evidence` (notice id, link, verbatim snippet or XML field). Pre-eForms notices (`OLD-*`) have no machine-readable contract period, so their dates come from verbatim text ("valmistuu", "urakka-aika", "luovutettuna", "käyttöön") in the notice description. Completion = latest date among the unit's main-contract notices. Links: eForms notices use the `procedure/{id}/enotice/{n}` form; `OLD-*` are written `hilma:{noticeNumber}` (no TED id was available in the harvested fields).

## Method
1. `harvest.py`: all Hilma notices published 2020-06..2025-10 with CPV 45* (23,602), in 5-day windows.
2. Keep ContractNotices, ContractAwardNotices, PriorInformation and modification notices whose title has a building word (school, daycare, library, hospital/health station/sote, care home, rescue/fire station, campus, multi-purpose house; Finnish and Swedish) and whose buyer is a Finnish public body (name pattern for municipalities, welfare areas, hospital districts, state property, university, education federations; central purchasing bodies removed) -> 3,715 notices.
3. A notice is a *main* notice if the title has a whole-project word (uudisrakennus, laajennus, peruskorjaus, perusparannus, saneeraus, kokonaisurakka, rakennusurakka, KVR, projektijohto ...) or a whole-building CPV (4521x, 45453, 45454), and no trade word (LVI, sähkö, putki...) and no minor-work word (roof, yard, windows, demolition, kitchen, temporary school, ...). Groups with no main notice were dropped (1,344).
4. Notices grouped per building: same buyer + name key from the title, or same procedure id. Two same-site projects at one school were merged (latest completion kept, `merged_projects` set).
5. Completion from eForms XML (`PlannedPeriod` end, or start + duration) or notice text; must be 2023-01-01..2026-10-31. `prediction_date` = completion minus 12 months.

## Dropped
- 1,344 groups with no whole-building main notice (trade contracts, yards, roofs, kitchens, temporary schools).
- 484 groups with a main notice but no completion date in the notice (mostly `OLD-*` notices). 85 of these were test-buyer projects published 2021-06..2025-10; I tried web search for about 8 of them and added the 5 with a clear stated date (Pirtin koulu, Riistaveden yhtenäiskoulu, Kuunsilta Juva, Varkauden pelastusasema, Saarikellon päiväkoti). The rest are **unresolved, not a bias check**: dropping them favours projects that publish dates, and units with web-sourced dates are all test units.
- 91 groups with completion outside 2023-01..2026-10 (e.g. Karhulan koulukeskus: Aug 2027).
- Sorrilan yhtenäiskoulu (contamination, see above).

## Known weaknesses
- 10 units (4 test) have completion from "duration counted from the publication date"; error likely +-3 months.
- Some units are partial projects (a school wing, an extension) rather than a whole building; name keys are heuristic and aliases are first-name-word forms (genitive: "Käpylän", "Valkean ruusun koulun"). A few names are poor (e.g. "Hyvinvointiasema", "Päiväkoti tunturi").
- Text-derived dates (50 units) were extracted by regex around completion keywords and checked by eye only on the units listed in the run log; a handful (e.g. Sääksjärven koulukeskus, Kolarin monitoimitalo) refer to a milestone rather than final handover.
- `OLD-*` links are plain `hilma:` ids.
- Municipality is only the buyer's place name for municipalities; empty for welfare areas.

## Re-tender units
Furniture award notices (CPV 391x or furniture word in title) carrying the framework or DPS flag, buyer not a central purchasing body, published 2019-01..2026-11 and not cancelled, one per procedure. The end date is the eForms planned period end where present; otherwise `br.period` (years in the title, else publication + 4 years, flagged `end_is_assumed`). Kept if the end falls in 2024-01..2026-10: 126 set-ups (73 DPS, 53 framework); 48 have an assumed end (5 of 12 test). Only the set-up notice and its period were read; nothing about later purchases.
