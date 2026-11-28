# rt log, slice 3 (12 train buildings)

Run 2026-11-28 night. `opened` = I fetched the page myself (Hilma XML, paatokset.hel.fi); search-engine extracts are marked opened:false. Hilma searched by owner ID with CPV 39 (route_predict.buyer_notices).

| Building | Label | Confidence | Value EUR | Key evidence | Sources tried |
|---|---|---|---|---|---|
| Jyväskylä Keskustan päiväkotikoulu | DPS | high route, med-high identity ("Keskustan päiväkoti") | 310000 (cap) | Hilma EF-56741 award 2026-09-11, contract 2026-06-12, Hansel DPS call-off, Kuopion Woodi [opened] | Hilma, XML |
| Helsinki Hoplaxskolan | FRAMEWORK_CALL_OFF | high | n/a (second decision ~62 k) | HEL 2024-008729, 13.9.2024: "puitejärjestelyjen sisäisenä kevennettynä kilpailutuksena", deliveries Nov 2024 [opened] | paatokset.hel.fi, Hilma (none) |
| Hollola Kankaan koulu | DPS | high | 200000 (cap) | kunnanhallitus 30.3.2026 §95: "Päiväkoti- ja koulukalusteet 2021–2027 (DPS)" [extract] | cloudnc, Yle, Hilma (none) |
| Siilinkosken päiväkoti | UNKNOWN | n/a | n/a | only municipality-level Sansia practice; Ahmo decisions are a different building | Hilma, Dynasty via web |
| Kempele Kirkonkylätalo | UNKNOWN | n/a | n/a | Isku reference (supplier), route not shown | Hilma, Isku, hankintaohje |
| Espoo Tähystäjän päiväkoti | UNKNOWN | n/a | n/a | opened autumn 2024; Espoo framework notice only from 2025-10 | Hilma, web |
| Espoo Eestinkallion koulu | UNKNOWN | n/a | n/a | roof-only project, not a furnishing case | Hilma |
| Päijät-Häme keskussairaala | UNKNOWN | n/a | n/a | only unattributed PLAN notices 2026-11-18 | Hilma |
| Saarijärvi koulukeskus | UNKNOWN | n/a | n/a | nothing found; finance-leased building | Hilma, web |
| Naantali Kalevanniemi | UNKNOWN | n/a | n/a | in use autumn 2026; no furniture notice | Hilma, news |
| Turku Sirkkalan koulu | UNKNOWN (inferred FRAMEWORK_CALL_OFF) | low | n/a | city framework "Kalusteet 1.4.2021–31.3.2023" in force at completion | Hilma, Mercell |
| Vantaa Simonkallion koulu | UNKNOWN | n/a | n/a | refurbishment ready 2026; Vantaa-Kauniainen framework 2024-08 likely route | Hilma, web |

## Lessons
- paatokset.hel.fi decisions open directly and name the route; best source.
- Hilma award notices for DPS call-offs carry the building name (Jyväskylä); municipal minutes on cloudnc/Dynasty name it for Hollola.
- Municipal framework call-offs leave nothing on Hilma (Helsinki, Siilinjärvi).
- Not done for lack of building-specific hits: Kempele, Saarijärvi, Turku decisions (Turku Dynasty/ Tweb not searched), Vantaa besluten.vantaa.fi decisions, invoices (avoindata) for all.

## Second pass (lead request)
- Hollola: minutes §95 fetched and read (opened:true). No Hilma DPS award notice by 0146248-5 / 0869681-5 or by text search as of 2026-11-28; label rests on the municipal decision.
- Simonkallio: finished, school resumed in renovated building Aug 2026 (job advert extract), so not NOT_YET; stays UNKNOWN.
- Turku Sirkkala: no building-named furniture decision found by web search; stays UNKNOWN.
- Not done in second pass (time/token cost): avoindata invoice files (Espoo, Vantaa, Turku, Naantali), user-organisation Hilma IDs, Dynasty searches for the other six. The six remain UNKNOWN.
- Eestinkallio: roof-only project, not a furnishing case.
