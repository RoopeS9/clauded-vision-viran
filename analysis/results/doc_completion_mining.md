# Completion dates found inside Viran's own tender documents (ST02 from documents), as of 2026-11-28

Idea: the construction tenders in the dataset state their planned completion inside the tender documents (contract schedule, 'valmistuu', 'Fertigstellung', 'ferdigstillelse', 'slutbesiktning', ...). A rule-based scanner (`analysis/doc_completion_mining.py`, no model call) finds them, keeps the verbatim sentence, file, page marker and document id, and turns each into a dated furniture window per the ST02 registry (FI buyers: completion -17..-8 months; others 0..9 months before) and today's light from `verify.triage_light`. Hypothesis-level: ST02 is not promoted; none of these predictions is scored.

## Numbers

- Scanned 5,589 document files of 466 construction tenders (CPV 45) with documents.
- 294 dated completion statements, **102 tenders (projects) with at least one**, 43 of them whole-building tenders (CPV 4521x/45453/45454/45210/45200 or a building word in the title).
- **Precision (hand-checked random sample): 27/30 = 90%** (21 building-level, 6 contract-level such as a trade package; the sample is 30 of 43 whole-building extractions, so near a census). The 3 errors are listed below.
- Of the 33 furniture-relevant extractions, 20 are hand-checked (correct statement, building-level, furniture plausible, completion after today) and carry a live prediction.
- Coverage: share of construction tenders with documents that state a completion date: **22% of all CPV 45 tenders (102/466), 22% of whole-building tenders (43/194)**. A floor: many packages hold only drawings or forms, a date can sit in a scanned page that was not OCR'd, and the cue list is not exhaustive.

| Country | CPV 45 with docs | with statement | share | whole-building with docs | with statement | share |
|---|---|---|---|---|---|---|
| NO | 77 | 11 | 14% | 45 | 9 | 20% |
| FI | 76 | 29 | 38% | 38 | 17 | 45% |
| PL | 35 | 10 | 29% | 7 | 1 | 14% |
| SE | 35 | 17 | 49% | 9 | 3 | 33% |
| DE | 35 | 12 | 34% | 17 | 5 | 29% |
| GB | 22 | 6 | 27% | 6 | 1 | 17% |
| NL | 21 | 3 | 14% | 4 | 0 | 0% |
| ES | 21 | 1 | 5% | 11 | 1 | 9% |
| IE | 19 | 3 | 16% | 10 | 1 | 10% |
| SK | 18 | 2 | 11% | 5 | 1 | 20% |
| RO | 16 | 1 | 6% | 2 | 0 | 0% |
| DK | 15 | 2 | 13% | 6 | 0 | 0% |
| FR | 10 | 1 | 10% | 8 | 0 | 0% |
| LV | 10 | 0 | 0% | 2 | 0 | 0% |
| BE | 9 | 1 | 11% | 3 | 1 | 33% |
| IT | 9 | 0 | 0% | 9 | 0 | 0% |
| EL | 7 | 0 | 0% | 0 | 0 | - |
| LU | 6 | 1 | 17% | 3 | 1 | 33% |
| CZ | 6 | 1 | 17% | 3 | 1 | 33% |
| CY | 6 | 0 | 0% | 3 | 0 | 0% |
| PT | 5 | 0 | 0% | 1 | 0 | 0% |
| ALL | 466 | 102 | 22% | 194 | 43 | 22% |

(countries with fewer than 5 construction tenders are folded into ALL only)

## Backtest (honest, tiny)

Documents exist only for procedures from about June 2026, so nearly every completion is in 2027 or later and nearly every window is still open. Eligible = hand-checked building-level statement with plausible furniture, window already open on 2026-11-28. Calls searched: same buyer (exact name), CPV 39, call for competition, published after the tender; dataset plus Hilma for Finnish buyers (business ID).

| Project | Buyer | Completion | Window | Outcome |
|---|---|---|---|---|
| Sallilan uusi koulu- ja päiväkotirakennus | Huittisten kaupunki, tekniset  (FI) | 2027-11-26 | 2026-06-26 .. 2027-03-26 | pending: window open, no call yet |
| Suomi – Rakennustyöt – Noljakan uusi päiväkoti, KVR-urakka | Pohjois-Karjalan hankintatoimi (FI) | 2027-11-30 | 2026-06-30 .. 2027-03-30 | pending: window open, no call yet |
| Liedon keskuskoulun uusi pajarakennus ja vanhan purku, kokon | Liedon kaupunki (FI) | 2027-11-30 | 2026-06-30 .. 2027-03-30 | pending: window open, no call yet |
| Joutsan päiväkoti, uudisrakennushanke - tekninen KVR-urakka | Joutsan kunta (FI) | 2027-07-30 | 2026-02-28 .. 2026-11-30 | pending: window open, no call yet |
| Brundalen skole - Nytt autismetilbud - Invitasjon til konkur | Trondheim kommune (NO) | 2027-05-01 | 2026-08-01 .. 2027-05-01 | pending: window open, no call yet |
| Immersive Theater Installation and Exhibition Alterations | Scottish Seabird Centre (GB) | 2027-03-31 | 2026-06-30 .. 2027-03-31 | pending: window open, no call yet |
| S-gården, sanering/renovering vån 1 Södra delen | Landskapets fastighetsverk (SE) | 2027-06-14 | 2026-09-14 .. 2027-06-14 | pending: window open, no call yet |
| Suomi – Rakennustyöt – Hyvinkään ikääntyneiden asumispalvelu | Keski-Uudenmaan hyvinvointialu (FI) | 2028-03-31 | 2026-10-31 .. 2027-07-31 | pending: window open, no call yet |
| Uusi Anttila- päiväkoti | Mäntsälän kunta (FI) | 2027-06-01 | 2026-01-01 .. 2026-10-01 | **miss**: window closed, no furniture call by this buyer |
| EL-26-08 Totalentreprise for nytt tilbygg ved Vestad skole | Abakus AS (NO) | 2026-07-01 | 2025-10-01 .. 2026-07-01 | not scored: statement published after the window had closed |
| Valkean ruusun koulun laajennus kvr-urakkana | Ikaalisten kaupunki (FI) | 2026-09-30 | 2025-04-30 .. 2026-01-30 | **late miss**: named call 2026-03-13 (6.6 months before completion) |

Result: 0 hits, 2 resolved misses (Ikaalinen's call came 6 weeks after the window closed; Mäntsälä has no visible call, a lease model), 8 pending. Joutsa's window closes 2026-11-30. This is no evidence for or against ST02: n is far below the 20 needed. The Finnish routes matter too: Pohjois-Karjala (Noljakka) and Etelä-Karjala buy furniture through frameworks, so no named call is expected there.

## Errors found in the precision sample

- Contrato mixto, suministro y servicios, por lotes, consistente en el Apoyo Técnico a la or (ES, 2026-07-31): Spanish summer fiesta supply contract, not construction.
- Travaux d'installation de piscine - bassin en inox à exécuter dans l’intérêt de la constru (LU, 2026-06-30): truck movements 06/2026-05/2030, not a completion.
- Sanierung Gymnasium Heepen - Geb. 10 - Fassadenarbeiten Aluminium (DE, 2028-09-30): Bauteil start dates, not completion.

Known failure modes: start dates read as completions (building-part starts), bid/opening dates (filtered by a negative list, not perfectly), supply contracts that are not construction, a date range read at its first year ('2032-2033'), and form text around the sentence in German VOB documents.

