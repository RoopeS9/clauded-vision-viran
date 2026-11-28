> **Superseded (29 Nov):** this exploratory re-score used an interim `buying_route.py` fix that was replaced by the frozen route v2 (`route_test/`, wired into `buying_route.py` in 2837afa). The script's live mode calls the old API and no longer runs; `--offline` reads the saved JSON. See `route_test/RESULTS.md` for the route results to use.

# Held-out cases re-scored with the fixed `buying_route.py` (exploratory)

**Exploratory. Defined after the outcomes were seen. It does not replace the pre-registered numbers** (round 1: 1/17 hit; round 2: timing 3/4, 3/12 overall; `score.md`, `r2/score.md`). Script `route_rescore.py`, data `route_rescore.json`. Hilma queried on 2026-11-28; the route is computed as of each case's `made_as_of`.

What changed in the tool: several buyers merged (owner + user, each item labelled with its party); only furniture counts (CPV 391xx or a furniture word in the title; library machines, bus parts, museum showcases, kitchen equipment are dropped); DPS/framework call-off award notices count as purchases and can set the verdict to DPS/FRAMEWORK.

## (a) Predicted route (as of made_as_of) against the route that happened

Actual route = notices that name the building (project keyword in title or description) by the owner or user, published from 24 months before the anchor to 2026-11-28: **open call** (a call, or the award of one), **call-off** (a DPS/framework call-off award), else **nothing visible**. Prediction: OPEN = open call; DPS/FRAMEWORK = call-off; UNCLEAR = no call.

**Fixed tool, owner + user, as of made_as_of (n = 29)**

| Predicted \ Actual | open call | call-off | nothing visible | total |
|---|---|---|---|---|
| open call | 4 | 0 | 8 | 12 |
| call-off | 3 | 3 | 5 | 11 |
| no call (UNCLEAR) | 1 | 0 | 5 | 6 |
| total | 8 | 3 | 18 | 29 |

**Fixed tool, stated buyer only** (isolates the owner + user merge; identical to the line above for cases with one party)

| Predicted \ Actual | open call | call-off | nothing visible | total |
|---|---|---|---|---|
| open call | 4 | 0 | 7 | 11 |
| call-off | 3 | 3 | 5 | 11 |
| no call (UNCLEAR) | 1 | 0 | 6 | 7 |
| total | 8 | 3 | 18 | 29 |

**Old tool, verdict saved in the raw files** (n = 16; the 12 round-2 cases of series t4 were never run; round 1 files do not record the as-of date, so this is indicative only)

| Predicted \ Actual | open call | call-off | nothing visible | total |
|---|---|---|---|---|
| open call | 3 | 0 | 5 | 8 |
| call-off | 0 | 1 | 3 | 4 |
| no call (UNCLEAR) | 0 | 0 | 4 | 4 |
| total | 3 | 1 | 12 | 16 |

- fixed, owner + user: 7 of 23 committed verdicts (OPEN/DPS/FRAMEWORK) match the route that happened; 6 UNCLEAR.
- fixed, stated buyer only: 7 of 22 committed verdicts (OPEN/DPS/FRAMEWORK) match the route that happened; 7 UNCLEAR.
- old tool (saved verdicts): 4 of 12 committed verdicts match.

### Per case

| Round | Case | Parties used | Old | Fixed | Predicted | Actual (notice, date) |
|---|---|---|---|---|---|---|
| 1 | Neuvottoman koulu ja päiväkoti | Haminan kaupunki (user) | OPEN | OPEN | open call | nothing visible |
| 1 | Tervakosken koulu- ja monitoimikeskus, vaihe 1 | Janakkalan kunta (user) | UNCLEAR | UNCLEAR | no call (UNCLEAR) | nothing visible |
| 1 | Inkeroisten monitoimitalo | Kouvolan kaupunki (user) | OPEN | OPEN | open call | open call (2024-010530, 2024-06-04) |
| 1 | Sääksjärven koulukeskus, alakoulun laajennus | Lempäälän kunta (user) | OPEN | OPEN | open call | nothing visible |
| 1 | Liedon uusi Keskuskoulu (Taatilan yhtenäiskoul | Liedon kaupunki (user) | OPEN | OPEN | open call | open call (2025-023195, 2025-04-11) |
| 1 | Tuiran monitoimitalo (Tuiran koulu) | Oulun kaupunki (user) | FRAMEWORK | FRAMEWORK | call-off | nothing visible |
| 1 | Itä-Porin päiväkoti (Päiväkoti Koivistoinen) | Porin kaupunki (user) | OPEN | OPEN | open call | nothing visible |
| 1 | Vaaranlammen monitoimitalo (incl. 8-group dayc | Rovaniemen kaupunki (user) | OPEN | OPEN | open call | open call (2024-151230, 2024-11-25) |
| 1 | Lamminpään koulu, new building (rakennus 2) | Tampereen kaupunki (user); Tampereen Tilapalvelut Oy (owner) | FRAMEWORK | OPEN | open call | nothing visible |
| 1 | Koulutuskeskus Valo extension (Ylöjärvi lukio  | Ylöjärven kaupunki (user); Tredu-Kiinteistöt Oy (owner); Tampereen Tilapalvelut Oy (owner); Tampereen kaupunki (Tredu) (user) | UNCLEAR | OPEN | open call | nothing visible |
| 1 | Astra campus building, Åbo Akademi, Turku (10, | Åbo Akademi (user) | - | DPS | call-off | nothing visible |
| 1 | Limingan koulukoti new main building (child-we | Valtion koulukodit Limingan koulukoti (user); Senaatti-kiinteistöt (owner) | - | DPS | call-off | call-off (2026-049575, 2026-05-22) |
| 1 | Loviisa rescue station (shared with police) | Itä-Uudenmaan hyvinvointialue (user) | - | UNCLEAR | no call (UNCLEAR) | nothing visible |
| 1 | Oulu central library Saari (renovation of form | Oulun kaupunki (user) | - | FRAMEWORK | call-off | open call (2024-011277, 2024-06-19) |
| 1 | OYS 2030 hospital building F (cancer care, out | Pohjois-Pohjanmaan hyvinvointialue (Pohde) (user) | - | FRAMEWORK | call-off | open call (2024-010180, 2024-05-25) |
| 1 | Tampere city hall (former Virastotalo), renova | Tampereen kaupunki (user); Tampereen Tilapalvelut Oy (owner) | - | OPEN | open call | nothing visible |
| 1 | Turku substance-abuse services multi-service c | Varsinais-Suomen hyvinvointialue (Varha) (user) | - | FRAMEWORK | call-off | nothing visible |
| 2 | Gesterbyn koulukeskus (Winellska skolan + Gest | Kirkkonummen kunta (user) | FRAMEWORK | FRAMEWORK | call-off | nothing visible |
| 2 | Piispanmäen koulu ja päiväkoti (uudisrakennus) | Kokkolan kaupunki (user) | OPEN | OPEN | open call | nothing visible |
| 2 | Lepsämän koulu- ja päiväkotirakennus (modular, | Nurmijärven kunta (user) | OPEN | DPS | call-off | nothing visible |
| 2 | Ahmon koulukeskus, vaihe 1 (yläkoulu ja lukio) | Siilinjärven kunta (user) | UNCLEAR | OPEN | open call | nothing visible |
| 2 | Riihikallion koulu (uudisrakennus) | Tuusulan kunta (user) | FRAMEWORK | FRAMEWORK | call-off | call-off (2024-016738, 2024-11-15) |
| 2 | Kurun yhtenäiskoulu (uusi koulurakennus) | Ylöjärven kaupunki (user) | UNCLEAR | UNCLEAR | no call (UNCLEAR) | nothing visible |
| 2 | Ähtärin kampus (Sedu vocational college + Ähtä | Seinäjoen koulutuskuntayhtymä (Sedu) (user); Ähtärin kaupunki (user) | - | UNCLEAR | no call (UNCLEAR) | open call (2025-022065, 2025-03-20) |
| 2 | Karhulan paloasema (main fire station of south | Kymenlaakson hyvinvointialue (user) | - | UNCLEAR | no call (UNCLEAR) | nothing visible |
| 2 | Lappeenrannan pääkirjasto (later named Parvi), | Lappeenrannan kaupunki (user); Lappeenrannan Toimitilat Oy (owner) | - | FRAMEWORK | call-off | open call (2024-150584, 2024-11-01) |
| 2 | Toholammin paloasema (fire station with EMS un | Keski-Pohjanmaan hyvinvointialue (Soite) (user) | - | UNCLEAR | no call (UNCLEAR) | nothing visible |
| 2 | Uudenkaupungin pääkirjasto, renovation (about  | Uudenkaupungin kaupunki (user) | - | OPEN | open call | open call (2025-020465, 2025-02-13) |
| 2 | Vanhan Vaasan sairaala, new forensic psychiatr | Senaatti-kiinteistöt (owner); Vanhan Vaasan sairaala (user) | - | DPS | call-off | call-off (2025-032659, 2025-10-25) |

## (b) A route-aware outcome: how many of the 18 "no named call" cases show a purchase?

Tiers: **T0** the pre-registered outcome (named call or award visible); **T1** a purchase that names the building (call, award, or DPS/framework call-off award, by owner or user); **T2** T1, or any furniture purchase by the building's user in the case's window period (may be another building of the same organisation).

- T0 visible: 11 of 29; not visible: 18 (the 18 cases).
- **T1: 0 of the 18 become visible** ({}).
- **T2: 3 of the 18 become visible** (3 of them only through the organisation's other purchases in the window).
- Not visible even at T2: 15: t1_hamina_neuvotonkoulu, t1_janakkala_tervakoski, t1_lempaala_saaksjarvi, t1_pori_itaporin_paivakoti, t1_tampere_lamminpaa, t1_ylojarvi_valo, t2_loviisa_pelastusasema, t2_tampere_virastotalo, t3_kirkkonummi_gesterby, t3_kokkola_piispanmaki, t3_nurmijarvi_lepsama, t3_siilinjarvi_ahmo, t3_ylojarvi_kuru, t4_karhula_paloasema, t4_toholampi_paloasema.

Cross-check: the keyword rule finds a named purchase for 11 of the 11 pre-registered visible cases.

### Scores on the wider outcome: Each round's own window (round 1 −14..+3, round 2 −17..−8)

| Outcome | Visible | Date inside the window | Light green ≥ 30 days before the purchase | Purchase before statement / statement after window |
|---|---|---|---|---|
| T0 pre-registered (named call dated, or award) | 11/29 | 4/29 | 6/8 dated | 1 / 1 |
| T1 names the building | 11/29 | 4/29 | 9/11 dated | 1 / 1 |
| T2 + user's purchases in window | 14/29 | 8/29 | 11/14 dated | 3 / 0 |

- round 1 T0: visible 6/17, in window 1/17, light in time 3/4
- round 1 T1: visible 6/17, in window 1/17, light in time 5/6
- round 1 T2: visible 9/17, in window 4/17, light in time 7/9
- round 2 T0: visible 5/12, in window 3/12, light in time 3/4
- round 2 T1: visible 5/12, in window 3/12, light in time 4/5
- round 2 T2: visible 5/12, in window 4/12, light in time 4/5

### Scores on the wider outcome: Refitted Finnish window −17..−8 for all 29 (sensitivity)

| Outcome | Visible | Date inside the window | Light green ≥ 30 days before the purchase | Purchase before statement / statement after window |
|---|---|---|---|---|
| T0 pre-registered (named call dated, or award) | 11/29 | 6/29 | 6/8 dated | 1 / 1 |
| T1 names the building | 11/29 | 7/29 | 8/11 dated | 1 / 2 |
| T2 + user's purchases in window | 13/29 | 11/29 | 9/13 dated | 4 / 0 |

- round 1 T0: visible 6/17, in window 3/17, light in time 3/4
- round 1 T1: visible 6/17, in window 4/17, light in time 4/6
- round 1 T2: visible 8/17, in window 7/17, light in time 5/8
- round 2 T0: visible 5/12, in window 3/12, light in time 3/4
- round 2 T1: visible 5/12, in window 3/12, light in time 4/5
- round 2 T2: visible 5/12, in window 4/12, light in time 4/5

Reading the table: for T0 the window column counts dated calls only (as the pre-registered scorers do: an award alone is not a hit, so round 1 shows 1/17 and round 2 shows 3 of 12). For T1 and T2 an award or call-off award counts by its publication date, which is later than the call (the call date of a DPS call-off is not public), so a hit means 'a purchase was published inside the window', a looser test than 'the call came inside the window'. In T2 the in-window column is high by construction (the user purchase is searched for inside the window). Light 'in time' for a call-off or award date measures green before the *award*, not before the call.

## How owners and users were found

Stated buyer = the buyer in the raw case file. Other parties only where the case's own text names them (raw `other_parties`, `notes`, project name); business IDs from the raw file or by exact Hilma buyer name (`buying_route.resolve_buyer`).

- **t1_hamina_neuvotonkoulu**:  Not found: building is leased; the lessor is not named in the case text.
- **t1_tampere_lamminpaa**: Tampereen Tilapalvelut Oy 2863261-6 (owner): raw notes: 'Developer is Tampereen Tilapalvelut Oy; the city is the tenant'; ID from t2_tampere_virastotalo other_parties
- **t1_ylojarvi_valo**: Tredu-Kiinteistöt Oy 2605630-1 (owner): raw notes: 'owned by Tredu-Kiinteistöt Oy'; ID by exact Hilma name; Tampereen Tilapalvelut Oy 2863261-6 (owner): raw notes: 'developed by Tampereen Tilapalvelut Oy'; Tampereen kaupunki (Tredu) 0211675-2 (user): raw notes: Tredu is a tenant; Tredu buys under the City of Tampere's ID, so only notices whose buyer name says Tredu count
- **t2_astra_abo**:  Not found: owner Åbo Akademin säätiö has no Hilma buyer ID (raw file).
- **t2_liminga_koulukoti**: Senaatti-kiinteistöt 1503388-4 (owner): raw other_parties: 'developer'
- **t2_tampere_virastotalo**: Tampereen Tilapalvelut Oy 2863261-6 (owner): raw other_parties: 'developer'
- **t2_turku_paihde**:  Not found: owner Hemsö has no Hilma buyer ID (raw file; re-searched 'Hemsö*' in buyer names: only an unrelated 'c/o Hemsö' housing company).
- **t3_kirkkonummi_gesterby**:  Not found: life-cycle contract (YIT) is a supplier, not a buyer.
- **t4_ahtari_kampus**: Ähtärin kaupunki 0184622-7 (user): project name: 'Sedu vocational college + Ähtäri upper secondary school'; the school is the city's; ID by exact Hilma name
- **t4_lappeenranta_paakirjasto**: Lappeenrannan Toimitilat Oy 0215703-6 (owner): raw notes: 'owner company is Lappeenrannan Toimitilat Oy (architect page)'; ID by exact Hilma name
- **t4_vanha_vaasan_sairaala**: Vanhan Vaasan sairaala 0244688-2 (user): raw other_parties: 'user of the building; published the furniture award'

Limits: the keyword rule is hand-written and strict (a purchase that never names the project is T2 at best); buyers sharing one business ID (a city and its units) cannot be told apart in Hilma; Hilma shows the award of a DPS call-off but not the call, so the call-off date is an upper bound; the 11 buyer cases of round 2 series t4 have no saved old-tool verdict.
