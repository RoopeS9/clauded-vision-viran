# What a new building buys, in its own name (worked cases)

**Worked cases (development); every row hand-read; most buildings publish no named goods call.** No rate is claimed and nothing is frozen.
Rows: (1) the census of all 37 goods calls that the shopping-list run matched to a building by name (`eval_v3/shopping_list.md`): 32 confirmed, 5 rejected (Ristiina library, a different building; Yttermark school, a different building; Fabriikki kitchen on the Palosaari campus, a different building; Karhula school centre kitchen, a different building; Oulu city-library framework, not for this building); (2) the Finnish hospital cases (`cases/hospital_equipment_cases.json`), kept only where the call's title names the building and it falls 36 months before to 12 months after opening (first equipping, not later replacements); duplicates removed. Data: `cases/shopping_list_cases.json`.

66 calls for 18 buildings.

| Product group | Buildings | Calls | When, relative to opening (+ = before) |
|---|---|---|---|
| medical | 4 | 31 | median 5.2 months before (middle half 0.9 .. 12.2) |
| furniture | 13 | 25 | median 6.9 months before (middle half 5.0 .. 11.7) |
| sports and play | 3 | 3 | Mar 2025 (+7 mo); Mar 2025 (+20 mo); Apr 2025 (+4 mo) |
| kitchen | 2 | 2 | Jan 2023 (+7 mo); Mar 2025 (+13 mo) |
| AV and telecom | 2 | 2 | Sep 2024 (+11 mo); Apr 2025 (+8 mo) |
| musical instruments | 1 | 1 | Apr 2025 (+18 mo) |
| teaching supplies | 1 | 1 | Mar 2025 (+5 mo) |
| lab | 1 | 1 | Jun 2020 (+24 mo) |

## Four buildings, step by step

### Piispanmäki school and daycare, Kokkola
- **Saw → happened:** Sep 2024 TARJOUSPYYNTÖ TIETOLIIKENNELAITTEISTA PIISPANMÄEN MONIT; Mar 2025 Piispanmäen koulun luonnontieteellisten oppiaineiden op; Apr 2025 Piispanmäen koulun liikunta- ja kuntosalivälineiden han.
- **Opened:** Aug 2025 (verified opening). 3 named calls.

### Ähtäri campus (Sedu)
- **Saw → happened:** Feb 2025 Tietopyyntö: Irtokalusteiden hankinta; Mar 2025 Irtokalusteiden hankinta, Ähtärin kampus, Tuomarniemi; Apr 2025 Immersiivinen tila - Ähtärin kampus, uudisrakennus.
- **Opened:** Dec 2025 (verified opening). 3 named calls.

### Siltasairaala, HUS, Helsinki
- **Saw → happened:** Jul 2019 HUS, Siltasairaala, Osallistumishakemus KSL 1-KSL 2; Mar 2020 Siltasairaala, Kiinteät sairaalalaitteet, KSL3; Jun 2020 HUSLAB Siltasairaalan Tempus-linja; Apr 2021 HUS Siltasairaala Kiinteät sairaalalitteet KSL4; Apr 2021 HUS Syöpätautien klinikan matalan osan peruskorjauksen; Jun 2021 Magneettikuvauslaitteistojen hankinta HUS Siltasairaala; Jul 2021 Siltasairaala Tarjouspyyntö KSL6, Hammashoidon laitteet; Jul 2021 Siltasairaalan toimistokalusteet; Aug 2021 Tietokonetomografialaitteiden (3 kpl) hankinta Siltasai ….
- **Opened:** Jul 2022 (verified completion (case card)). 24 named calls.

### Sairaala Nova, Jyväskylä
- **Saw → happened:** Nov 2018 Hammashoidon laitteet ja hammashoitohuoneiden kalusteet; May 2019 Sairaala Novan defibrillaattorit; Feb 2020 Sairaala Novan konepesunkestävät sairaalasängyt ja poti; Mar 2020 Sairaala Novan ultraäänilaitteet; Apr 2020 Sairaala Novan tehohoitosängyt; May 2020 Sairaala Novan tutkimuspöydät ja paarit; May 2020 Sairaala Novan patjat; May 2020 Sairaala Novan synnytyssängyt; Aug 2020 Sairaala Novan synnytyssängyt ….
- **Opened:** Oct 2020 (verified completion (case card)). 12 named calls.

Reading: a new building's purchases name it across product groups (furniture, kitchen, AV and telecom, sports, music, teaching supplies, lab, medical), mostly in the year before it opens. This is the basis for "which kind of supplier" today: these cases and the playbook map (`industries/*.yaml`), not a tested rate.
