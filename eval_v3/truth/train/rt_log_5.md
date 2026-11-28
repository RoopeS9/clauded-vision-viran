# rt_log_5: truth digging, train slice 5 (11 buildings)

Run 2026-11-28/29 night. `opened:true` = I read the Hilma XML myself (Inari, Sotkamon lukio); Helsinki, Jyväskylä and other decisions are search-engine extracts (`opened:false`).

| Building | Label | Confidence | Key evidence | Sources tried |
|---|---|---|---|---|
| Inarin koulu | OPEN | high | Hilma 2024-03-15 notice 7024, procedureType open, est. 300 000 EUR: "Inarin kunta kilpailuttaa ranskalaisella eli käännetyllä menettelyllä ensikertaishankinnan" [opened] | Hilma by 0190758-7 + XML |
| Sotkamon lukio | OPEN | high | 4 open-procedure notices 2024-04-18 (8487-8490), est. 800 000 EUR total, "irtokalusteiden hankinta" [opened] | Hilma by 0189766-5 + XML |
| Helsinki Kallion ala-aste + päiväkoti Kaleva | FRAMEWORK_CALL_OFF | medium-high (school), none for Kaleva | paatokset HEL 2024-004696 §158 13.8.2024, ~561 000 EUR, "puitesopimustoimittajilta" [extract] | Hilma 0201256-6, paatokset via web |
| Helsinki Konepajan lukio | UNKNOWN | n/a | only Elimäenkatu site found (HEL 2024-003083, mini-competition, 350 000 EUR); Töysänkatu 2 renovation furniture not found; inferred FRAMEWORK_CALL_OFF | Hilma, paatokset (2 searches) |
| Jyväskylä Lohikosken päiväkoti | UNKNOWN | n/a | siblings Kivistö/Keskusta bought via DPS internal competition; Lohikoski itself not found; inferred DPS | Hilma 0174666-4, Dynasty extract |
| Vaasa Kasarmialueen päiväkoti | UNKNOWN | n/a | in use 15.6.2026; no furniture notice or decision | Hilma 0209602-6, web |
| Vaasa Isolahden koulu | UNKNOWN | n/a | Pikkulahti ready Aug 2026; nothing found | Hilma 0209602-6, web |
| Sotkamon sotekeskus | UNKNOWN | n/a | no sotekeskus furniture notice; user = Kainuun hyvinvointialue (ID not checked) | Hilma 0189766-5, web |
| Hämeenlinna Verkatehtaan opistotalo | UNKNOWN | n/a | no furniture notice; Numera framework only from Oct 2026 | Hilma 0146921-4, web |
| Kempele Ylikylän koulu | UNKNOWN | n/a | zero CPV39 notices by Kempele; extension finished Oct 2025 | Hilma 0186002-9, web |
| Espoo Matinkylän lukio | UNKNOWN | n/a | only Visu lab-furniture reference; Espoo framework dates from 2026 | Hilma 0101263-6, web |

## Lessons
- Helsinki: furniture is always an internal "kevennetty kilpailutus" under frameworks H029-21 (Oppilas- ja päiväkotikalusteet), H018-24 and H066-20; Hilma shows none of these call-offs, so zero Hilma furniture notices does not mean OPEN. paatokset.hel.fi decisions are findable by "irtokalustehankinta minikilpailutus <building>".
- Small municipalities (Inari, Sotkamo) publish each furnishing as its own open Hilma notice, split into packages (Sotkamo 4 packages).
- Jyväskylä DPS call-offs publish award notices titled "SIVI - Päiväkotikalusteet <name> (DPS)", but not for Lohikoski.
- Sotkamo "sotekeskus" and Vaasa buildings: search engine returned only news. Not tried: Kainuu wellbeing county minutes, Vaasa kasvatus- ja opetuslautakunta minutes, Espoo Dynasty, invoice data (Vaasa, Hämeenlinna, Espoo, Kempele 2025-2026).
- Unverified: Kaleva daycare part of the Helsinki unit; Konepaja Elimäenkatu vs Töysänkatu 2 identity.
