# r0 log: route for the 9 silent held-out buildings (forced train)

Run 2026-11-28 (night), evidence standard of route_test/framework_check.md. `opened` = I read the document or XML myself; search-engine extracts are marked opened:false. `eval_v3/pipeline.py` did not exist, so Hilma was queried through `route_test/hilma_cache` / `buying_route.search` and full eForms XML (cached under `eval_v3/.cache/notice_*.json`).

| Building | Label | Confidence | Value EUR | Key evidence | Sources tried |
|---|---|---|---|---|---|
| Nurmijärvi Lepsämä (Kaikumetsä) | DPS | high (route), med-high (building identity) | 300000 (cap/winner total) | Hilma 2026-044077 award, Hansel DPS call-off, Woodi + Lekolar, contract 2025-08-07 [opened] | Hilma + XML, web |
| Siilinjärvi Ahmo | FRAMEWORK_CALL_OFF | high (route) | ~620000 (invoices) | sivistyslautakunta 20.5.2025 §38/§39: Sansia framework 7794/Irtokalusteet mini-competitions; route set 17.9.2024 §61 [extract] | Hilma (none), 2025 invoice CSV [opened], Dynasty minutes via web |
| Janakkala Tervakoski Valo | UNKNOWN | route unknown; suppliers high | 724879 (furnishing line) | invoices: Lekolar 173 k (1.9.2025), Martela 42 k (28.7.2025); accounts: separate line 'ensikertainen kalustaminen' | Hilma (none), 2025 invoice CSV [opened], web; Tweb keeps no archive |
| Ylöjärvi Kuru | UNKNOWN | route unknown; suppliers high | n/a (~81 k capital invoices) | invoices CC 4475: Woodi 53 k, Summanen 14 k, Lekolar 14 k (Nov-Dec 2025) | Hilma (none), 2025 invoice xlsx [opened], web (noise) |
| Ylöjärvi Valo | UNKNOWN | n/a | n/a | developer Tampereen Tilapalvelut, owner Tredu-Kiinteistöt; no furniture notice by 4 IDs | Hilma by 4 IDs, web; no 2026 invoice data yet |
| Kokkola Piispanmäki | UNKNOWN | n/a | n/a | other fit-out categories bought by separate open calls (2025-155161, 2025-155921); furniture not found | Hilma, web; no invoice data |
| Loviisa pelastusasema | UNKNOWN | n/a | n/a | SR-contract estimate excludes furniture (Itäväylä 18.8.2023), so not inside construction | Hilma by 3221339-3, web |
| Karhula paloasema | UNKNOWN | n/a | n/a | built by Kymen Tuki 3144631-2; no furniture notice by it or Kymsote | Hilma by 3144631-2 and 3221311-5, web |
| Toholampi paloasema | UNKNOWN | n/a | n/a | in use 13.6.2026; Soite builds itself; no furniture notice | Hilma by 3221325-4, web; Soite Dynasty not searched |

## Verified IDs (user/owner)
- Nurmijärven kunta 9014643-2 (owner = buyer); lessor Parmaco Oy 2465039-0.
- Siilinjärven kunta 0172718-0; Sansia Oy as joint purchaser (framework 7794/Irtokalusteet).
- Ylöjärvi Valo: owner Tredu-Kiinteistöt Oy 2605630-1; developer Tampereen Tilapalvelut Oy 2863261-6; users Ylöjärven kaupunki 0158221-7 and Tampereen kaupunki/Tredu 0211675-2.
- Karhula: builder/owner Kymenlaakson hyvinvointialueen tuki- ja kiinteistöpalvelut Oy (Kymen Tuki) 3144631-2; user Kymenlaakson hyvinvointialue 3221311-5.
- Loviisa: Itä-Uudenmaan hyvinvointialue 3221339-3 (owner and user); Senaatti-kiinteistöt 1503388-4 is lessor of the police part; Poliisihallitus ID not verified.
- Toholampi: Keski-Pohjanmaan hyvinvointialue Soite 3221325-4 (owner = user).

## Lessons for the method
- Dynasty (oncloudos) board minutes DO stay online and the search engine finds them (Siilinjärvi). The framework_check note that Dynasty keeps only recent decisions applies to officeholder decisions, not to lautakunta minutes.
- Hilma shows nothing for Sansia/own-framework call-offs by municipalities; zero CPV 39 notices can still mean FRAMEWORK_CALL_OFF.
- Hansel DPS call-offs can be published with a 7-month lag (Nurmijärvi: contract 2025-08-07, notice 2026-03-18) and carry a project name ("Kaikumetsän kalusteiden hankinta") that differs from the building name in the news (Lepsämä), so name matching against the held-out label missed it.
- Invoice data confirms supplier and timing for Janakkala, Kuru, Siilinjärvi but never the route.
- Not tried for lack of time/context: Ylöjärvi, Kokkola, Janakkala, Soite, Kymsote, Itä-Uusimaa board minutes with the Siilinjärvi-style query ("<place> irtokalusteiden hankinta puitejärjestely"). These are the most likely next wins.
