# Known truths (train): outcomes already established, as truth labels

Generated 2026-11-28 night from existing repo files only (cases/heldout, route_test, Noodi, Ikaalinen); no new research. One file per building: `eval_v3/truth/train/known_<slug>.json`.

Units: 32 (29 held-out + Noodi + Ikaalinen + Helsinki Kamppi). Pori and Kamppi are framework_check buildings; Pori and Lamminpää are also held-out.

## Counts per label

| Label | n |
|---|---|
| OPEN | 9 |
| DPS | 4 |
| FRAMEWORK_CALL_OFF | 2 |
| INSIDE_CONSTRUCTION_CONTRACT | 1 |
| LEASE_OR_LIFECYCLE | 0 |
| USER_BOUGHT | 0 |
| SMALL_DIRECT | 0 |
| NOT_YET | 0 |
| UNKNOWN | 16 |
| **Total** | 32 |

## All buildings

| unit_id | Project | Label | Confidence | Evidence items | value_eur | decided_on |
|---|---|---|---|---|---|---|
| liminga_koulukoti | Limingan koulukoti new main building (child-welfare resident | DPS | high | 1 |  |  |
| rovaniemi_vaaranlampi | Vaaranlammen monitoimitalo (incl. 8-group daycare) | DPS | medium-high | 2 | 580000 |  |
| tuusula_riihikallio | Riihikallion koulu (uudisrakennus) | DPS | high | 1 |  | 2025-02-25 |
| vanha_vaasan_sairaala | Vanhan Vaasan sairaala, new forensic psychiatry building (48 | DPS | high | 1 | 175000 | 2025-09-04 |
| helsinki_kamppi_thk | Kampin terveys- ja hyvinvointikeskus (Helsinki; not held-out | FRAMEWORK_CALL_OFF | high | 1 | 77000 | 2026-09-01 |
| pori_itaporin_paivakoti | Itä-Porin päiväkoti (Päiväkoti Koivistoinen) | FRAMEWORK_CALL_OFF | high | 3 |  | 2025-08-21 |
| tampere_lamminpaa | Lamminpään koulu, new building (rakennus 2) | INSIDE_CONSTRUCTION_CONTRACT | medium | 1 |  |  |
| ahtari_kampus | Ähtärin kampus (Sedu vocational college + Ähtäri upper secon | OPEN | high | 2 |  | 2025-08-28 |
| ikaalinen_valkean_ruusun | Valkean ruusun koulun laajennus, Ikaalinen (worked example) | OPEN | high | 1 |  |  |
| kouvola_inkeroinen | Inkeroisten monitoimitalo | OPEN | high | 1 | 800000 | 2024-11-07 |
| lappeenranta_paakirjasto | Lappeenrannan pääkirjasto (later named Parvi), major renovat | OPEN | high | 3 |  |  |
| lieto_keskuskoulu | Liedon uusi Keskuskoulu (Taatilan yhtenäiskoulun yläkoulu) | OPEN | high | 1 | 530000 | 2025-08-08 |
| noodi_research_hub | Noodi (Research Hub), Tampere University (worked example) | OPEN | high | 2 | 286600 | 2026-05-11 |
| oulu_saari | Oulu central library Saari (renovation of former main librar | OPEN | high | 1 | 447575 | 2024-10-20 |
| oys_f | OYS 2030 hospital building F (cancer care, outpatient clinic | OPEN | high | 1 | 637666.9 | 2024-11-19 |
| uusikaupunki_kirjasto | Uudenkaupungin pääkirjasto, renovation (about 1,200 m2) | OPEN | high | 3 |  |  |
| astra_abo | Astra campus building, Åbo Akademi, Turku (10,200 m2) | UNKNOWN | n/a | 0 |  |  |
| hamina_neuvotonkoulu | Neuvottoman koulu ja päiväkoti | UNKNOWN | n/a | 3 |  |  |
| janakkala_tervakoski | Tervakosken koulu- ja monitoimikeskus, vaihe 1 (Valo) | UNKNOWN | n/a | 0 |  |  |
| karhula_paloasema | Karhulan paloasema (main fire station of southern Kymenlaaks | UNKNOWN | n/a | 0 |  |  |
| kirkkonummi_gesterby | Gesterbyn koulukeskus (Winellska skolan + Gesterbyn koulu +  | UNKNOWN | n/a | 1 |  |  |
| kokkola_piispanmaki | Piispanmäen koulu ja päiväkoti (uudisrakennus) | UNKNOWN | n/a | 0 |  |  |
| lempaala_saaksjarvi | Sääksjärven koulukeskus, alakoulun laajennus | UNKNOWN (inferred FRAMEWORK_CALL_OFF) | low | 3 |  |  |
| loviisa_pelastusasema | Loviisa rescue station (shared with police) | UNKNOWN | n/a | 0 |  |  |
| nurmijarvi_lepsama | Lepsämän koulu- ja päiväkotirakennus (modular, Parmaco) | UNKNOWN | n/a | 0 |  |  |
| oulu_tuira | Tuiran monitoimitalo (Tuiran koulu) | UNKNOWN (inferred FRAMEWORK_CALL_OFF) | low | 2 |  |  |
| siilinjarvi_ahmo | Ahmon koulukeskus, vaihe 1 (yläkoulu ja lukio) | UNKNOWN | n/a | 0 |  |  |
| tampere_virastotalo | Tampere city hall (former Virastotalo), renovation and exten | UNKNOWN | n/a | 1 |  |  |
| toholampi_paloasema | Toholammin paloasema (fire station with EMS unit, about 800  | UNKNOWN | n/a | 0 |  |  |
| turku_paihde | Turku substance-abuse services multi-service centre (Mäntymä | UNKNOWN | n/a | 1 |  |  |
| ylojarvi_kuru | Kurun yhtenäiskoulu (uusi koulurakennus) | UNKNOWN | n/a | 0 |  |  |
| ylojarvi_valo | Koulutuskeskus Valo extension (Ylöjärvi lukio and Tredu) | UNKNOWN | n/a | 0 |  |  |
