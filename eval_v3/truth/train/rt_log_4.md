# rt log, slice 4 (11 train buildings)

Run 2026-11-29 night. `opened` = I read the Hilma notice via API myself (true) vs. search-engine extract (false). Hilma sweep: CPV 39* + `kaluste*` by owner ID, 24 months before completion to today.

| Building | Label | Confidence | Value EUR | Key evidence | Sources tried |
|---|---|---|---|---|---|
| Jyväskylä Kivistön päiväkoti | DPS | high | 240000 (ceiling) | Hilma award 2026-039997 (2026-02-04): 'perustuu Hansel Oy:n Päiväkoti- ja koulukalusteet 2021–2025 (DPS)', winner Lekolar-Printel [opened] | Hilma, web |
| Ikaalinen Valkean ruusun koulu | OPEN | high | n/a | Hilma contract notice 2026-043609 (2026-03-13), procedureType open, new extension furniture [opened]; no award found | Hilma |
| Helsinki Käpylän peruskoulu (Väinölä) | FRAMEWORK_CALL_OFF | high (Väinölä only) | ~292000 | decision HEL 2023-015069 §6 24.1.2024: kevennetty kilpailutus inside city frameworks H029-21 / H066-20 [extract] | paatokset.hel.fi via web, Hilma |
| Ulvila Friitalan päiväkoti | FRAMEWORK_CALL_OFF | med-high | 150000 (ceiling) | tender request 27.1.2026, mini-competition inside Sarastia framework, Isku/Woodi/Lekolar/Martela/Tevella [extract]; building itself is a 10-yr lease | Hilma, paatos.ulvila.fi via web |
| Orivesi Rovastinkankaan koulu | FRAMEWORK_CALL_OFF | medium | 125000 (budget) | Kuntamonitori summaries: 'minikilpailutus', KuHa-run, Kuopion Woodi, khall 22.6.2026 [extract, aggregator] | Hilma, web |
| Espoo Viherkallion päiväkoti | UNKNOWN | route unknown | n/a | decision exists 6.3.2024 §2 (title only); inferred_label FRAMEWORK_CALL_OFF unverified | Hilma, Dynasty via web |
| Simo Maksniemen vanhin koulu | UNKNOWN | n/a | n/a | renovation; the only Simo furniture notice is for a different building (yhtenäiskoulu) | Hilma, web |
| Kempele Linnakankaan moduulikoulu II | UNKNOWN | n/a | n/a | KVR (Elementit-E), no furniture notice/decision found | Hilma, web |
| Pyhäjoki sote-asema | UNKNOWN | n/a | n/a | first KVR tender cancelled 19.5.2025; no furniture found; status unclear | Hilma, web |
| Uusikaupunki Kalannin koulu | UNKNOWN | n/a | n/a | no furniture notice for Kalanti; notices are Wintteri/library | Hilma, web |
| Imatran kampus (Sampo) | UNKNOWN | n/a | n/a | no furniture notice or web trace; generic 'puitesopimustoimittajat' policy | Hilma, web |

## User/owner IDs
Jyväskylä 0174666-4 (owner = buyer); Ikaalinen 0203797-4; Helsinki kaupunkiympäristö 0201256-6 (building owner; the furniture buyer is kasvatuksen ja koulutuksen toimiala, same city, framework by kaupunginkanslia); Ulvila 0204910-7 (tender run by Porin hankintapalvelut 0137323-9); Orivesi 0151789-6 (KuHa Oy ran the competition); Espoo Tilapalvelut 0101263-6 (buyer of furniture = varhaiskasvatus, same city); others owner = buyer.

## Lessons
- Municipal decision titles in Dynasty minute lists ('Irtokalusteiden hankinta <building>') reveal that a decision exists even when the text is gone.
- Kuntamonitori.fi aggregates council minutes and Hilma notices and is indexed by the search engine; it found Orivesi.
- Own-framework call-offs (Helsinki, Espoo, Sarastia, KuHa) are never in Hilma by building; Hansel DPS call-offs are (Jyväskylä).
- Unit completion dates can be stale (Pyhäjoki cancelled tender; Käpylä merged projects; Kalanta gym roof notice).
