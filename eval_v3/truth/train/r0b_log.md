# r0b log: second pass on the 7 UNKNOWN r0 buildings (minutes/board decisions)

Run 2026-11-28/29 night. Result: **route not found for any of the 7; no r0b_<slug>.json written** (nothing guessed).
`opened` below: search-engine extracts via Parallel web_search/web_fetch unless stated.

## What was tried
- Web search with the Siilinjärvi-style phrases (irtokalusteiden hankinta, puitejärjestely, minikilpailutus, ensikertainen kalustaminen, kalustehankinta, Hansel/Sansia/Kuntahankinnat) per place, on Dynasty (ylojarvi10.oncloudos.com, kpshp-hva.oncloudos.com), Tweb (Janakkala), Kokkola's site, kuntamonitori.fi (indexes municipal minutes), hyvinvointialue sites.
- Hilma sweep (buying_route.search, any CPV, notices since 2024-06) for Janakkala 0147510-4 (15 notices), Ylöjärvi 0158221-7 (100), Tredu-Kiinteistöt 2605630-1 (3), Tampereen Tilapalvelut 2863261-6, Tampere 0211675-2, Kokkola 0179377-8, Itä-Uusimaa 3221339-3, Kymenlaakso hva 3221311-5, Soite 3221325-4. Filtered on furniture/framework/DPS words and CPV 39: **no furniture notice, call-off award or Hansel-DPS-linked notice** for any of them. Confirms r0: zero CPV 39 in Hilma does not exclude a framework/DPS call-off.
- No Kymen Tuki / Karhula furniture notice either (Kymen Tuki 3144631-2 not returned any 39-notice in r0; hva sweep above shows none).

## New facts (not a route)
- **Kokkola Piispanmäki**: Tilinpäätös 2025 (https://www.kokkola.fi/app/uploads/2026/06/tilinpaatos-2025-fi-ei-allekirj.pdf, 2026-06-10, fetched extract opened:false) investment line "Piispanmäen monitoimitalon kalustaminen ... Uusien tilojen kalustaminen ja opetusvälineiden hankinta -1 250 000,00 (budget) ... -1 173 962,55 (actual)". So furniture was a separate city purchase of ~1.17 M EUR (2025), not inside the leased construction package; route (own call / framework / DPS) still unknown. Not in Hilma under 39-codes; other fit-out items were bought by separate national calls (2025-155161, 2025-155921), so a Hilma-visible call for furniture is absent -> consistent with a framework/DPS call-off or a sub-threshold call on Kokkola's Cloudia portal, but unproven. Stays UNKNOWN (value 1173963 would be a useful note if r0 gets re-merged).
- **Ylöjärvi Kuru**: Dynasty (Kasvatus- ja opetuslautakunta 23.9.2025 § 105, https://ylojarvi10.oncloudos.com/cgi/DREQUEST.PHP?id=2025725-6&page=meetingitem) only states the new school is usable from start of spring term 2026; no furniture decision found. Search of Dynasty by text is possible only through the search engine; the in-site search URL is not fetchable. Kaupunginhallitus 19.10.2026 § 272 lists "Kalustoinvestoinnit" for 2027 (Siltatie, Vuorentaustan koulu) but not Kuru.
- **Ylöjärvi Valo** (Tredu-Kiinteistöt): city minutes say Valo building works progress and spaces are available before autumn 2026 (KAOPL 23.9.2025 § 105); no furniture decision found.
- **Janakkala Tervakoski Valo**: budget book 2025 (https://www.janakkala.fi/wp-content/uploads/2025/02/3.-muutettu-valmis-ta_2025_tekninen_ja_htv_korjaus_organisaatiomuutos_hyv_kv_27012025_265559.pdf): "Tervakosken koulukeskus, ensikertainen kalustaminen 1 000 (k EUR) ... Koulukeskuksen kalusteet, ict-kalustoa ja muuta kalustoa sekä lisäveloitustyöt" -> sivistyslautakunta item, bought via Tilapalvelut/own; same as r0 (tilinpäätös). No Tweb/kuntamonitori hit for a furniture decision.
- **Loviisa, Karhula, Toholampi** (hyvinvointialue fire stations): searches return only construction news. Loviisa estimate excludes furniture (Itäväylä 18.8.2023: "Summaan ei sisälly kalusteiden, varusteiden ja laitteiden kustannuksia"). Soite's Dynasty (kpshp-hva.oncloudos.com) is searchable but no Toholampi furniture decision surfaced; Soite procurement rule (hankintasääntö, 100-400 k = hankintajohtaja viranhaltijapäätös) means a furniture buy for a ~2.6 M station would be an officeholder decision, which Dynasty keeps only briefly.

## Not done (time/tooling)
- No direct Dynasty/Tweb/Cloudia site search (search URLs not fetchable via the web_fetch tool; only engine-indexed pages found).
- Hilma full-text of notice bodies (searching for "Hansel" parent 581697-2021 inside award XML for these IDs) not run; the metadata sweep shows no notice by these buyers at all that is furniture-related, so XML would add nothing.
- Invoice data for Kokkola (avoindata) not checked; could confirm suppliers but not route.

## Suggested next steps
Ask-the-buyer is the only reliable route for Janakkala, Kokkola, Ylöjärvi (call-off decisions are officeholder/Cloudia-level). Kokkola's own cloudnc/Dynasty 2024-25 kaupunginhallitus or kasvatus- ja opetuslautakunta minutes may carry "Piispanmäen monitoimitalon kalustaminen" hankintapäätös; try fetching kokkola.cloudnc.fi meeting lists directly with a browser-capable tool.
