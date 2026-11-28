# rt log, slice 7 (11 train buildings)

Run 2026-11-29 (night). `opened` = I read the document/XML myself; web-search extracts are opened:false (all decision evidence below is extract-level except Hilma notices read via API).

| Building | Label | Confidence | Value EUR | Key evidence | Sources tried |
|---|---|---|---|---|---|
| Helsinki Päiväkoti Rusettipuisto | FRAMEWORK_CALL_OFF | high (route) | ~150000 (decision total, several sites) | HEL 2025-019848, 11.2.2026: office/public-area furniture "hankitaan ... puitesopimustoimittajilta", osa-alue 3 päiväkoti Rusettipuisto [extract]; playpark part HEL 2026-000405 (2.3.2026) | paatokset.hel.fi (web), Hilma 0201256-6 |
| Helsinki Oulunkylän ala-aste | FRAMEWORK_CALL_OFF | high (route) | 345000 (c-vaihe) | HEL 2025-000696, 27.3.2025: "puitejärjestelyn sisäisenä kevennettynä kilpailutuksena H029-21/HEL 2021-005362" [extract] | paatokset.hel.fi, Hilma |
| Helsinki Aurinkolahden peruskoulu | UNKNOWN | n/a | n/a | renovation only; only curtains found (HEL 2025-008230); no furniture decision | paatokset.hel.fi, Hilma |
| Helsinki Kontulan pelastusasema | UNKNOWN (inferred FRAMEWORK_CALL_OFF) | low | n/a | STP division uses framework HEL 2024-002789 for office/public furniture; Kontula decision not found | paatokset.hel.fi, hel.fi, peab.fi, Hilma |
| Tampere Ahvenisjärven koulu | FRAMEWORK_CALL_OFF | high (route) | 284000 (office furniture) | perusopetusjohtaja 2.2.2026 §14: Tuomi Logistiikka minikilpailutus; tech-work equipment 143 k 25.3.2026 §29 [extract] | tampere.cloudnc.fi (web), Hilma by 2863261-6 and 0211675-2 |
| Ranua yläkoulu-lukio | OPEN | high | n/a (no award notice) | Hilma OLD-146471, 22.5.2024, open procedure, 5 lots, building named [opened via API] | Hilma 0191974-8 |
| Jyväskylä Cygnaeuksen koulu | UNKNOWN | n/a | n/a | tenant school (Jyväskylän kristillinen koulu) moved in 3/2025; Isku reference "Kalusteet hankittiin uusina", buyer unknown. Keskustan päiväkoti DPS (310 k) is a different building | Hilma 0174666-4, web |
| Vantaa Karhunkierroksen päiväkoti | UNKNOWN (inferred FRAMEWORK_CALL_OFF) | low | n/a | Vantaa/Kauniainen irtokalusteet framework EF-13036 (2024-08) [opened]; no building-level evidence | Hilma 0124610-9, web |
| Vantaa Jokiniemen yhtenäiskoulu | UNKNOWN (inferred FRAMEWORK_CALL_OFF) | low | n/a | 2020 joint framework OLD-53861 in force at completion 12/2023; nothing building-level | Hilma 0124610-9, web |
| Loviisa uusi päiväkoti (Helmi) | UNKNOWN (inferred FRAMEWORK_CALL_OFF) | medium for method | n/a | Loviisa uses Sarastia/Numera "Irtokalusteet 2023" light competitions (Generalshagens skola 22.4.2026); no Helmi decision found; Seinäjoki's own Päiväkoti Helmi notices are a different building | Hilma 0203263-9, loviisa.oncloudos.com (web) |
| Mänttä-Vilppula Savosenmäki | UNKNOWN | n/a | n/a | unit is road works for school drop-off traffic (OLD-146719) plus IV renovation; not a furnished building; drop from population | Hilma 0157867-2, web |

## Verified IDs
- Helsinki kaupunki 0201256-6 (owner and user). Helsinki education division furniture frameworks: HEL 2025-010537 (2026-27, 60 M EUR), earlier H029-21/HEL 2021-005362 (Oppilas- ja päiväkotikalusteet, city chancellery), H018-24/HEL 2024-002789 (Toimisto- ja julkitilakalusteet).
- Tampere: owner Tampereen Tilapalvelut 2863261-6, user Tampereen kaupunki 0211675-2; Tuomi Logistiikka Oy runs mini-competitions.
- Vantaa 0124610-9; Ranua 0191974-8; Loviisa 0203263-9; Jyväskylä 0174666-4; Mänttä-Vilppula 0157867-2.

## Lessons
- paatokset.hel.fi decisions are findable by web search and state the route verbatim ("puitejärjestelyn sisäisenä kevennettynä kilpailutuksena"); Helsinki and Tampere call-offs never appear in Hilma.
- Helsinki furniture decisions come 0-12 months after building completion (Rusettipuisto decision Feb-Mar 2026 for completion 7/2026; Oulunkylä 3/2025 for 5/2024 + 11/2024), so a 12-months-before-completion predictor sees only the framework.
- Unit identity errors exist (Mänttä Savosenmäki; Jyväskylä Cygnaeus school vs new Keskustan päiväkoti; Loviisa Helmi vs Seinäjoki Helmi).

## Second pass (coordinator request)
- Decision pages re-fetched with web_fetch: Rusettipuisto HEL 2025-019848 (names the building, framework H018-24/HEL 2024-002789), Oulunkylä HEL 2025-000696 (names the school, framework H029-21/HEL 2021-005362), Tampere Ahvenisjärvi 2.2.2026 §14 (names the school; fetch returned decision and appeal text, the Tuomi Logistiikka route sentence stays a search extract), Loviisa Generalshagens (opened, but a different building). Those three FRAMEWORK_CALL_OFF labels now have opened:true on the building-naming quote.
- No building-named decision found for Kontula, Karhunkierros, Jokiniemi, Loviisa Helmi, Aurinkolahti, Cygnaeus: all stay UNKNOWN (inferred labels stay in notes only). Invoices not checked (route not visible in them anyway).
- Mänttä Savosenmäki: notes start "not a building project (road works)".
