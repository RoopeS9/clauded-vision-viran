# Money trace-back: the tender names its grant, the grant has a date

Rule fixed before the run (`sources/traceback_money.py`). Dataset: Viran starter set, TED calls for tenders.

| Step | Count |
|---|---|
| TED calls for tenders in the dataset | 5164 |
| ... that say EU funds pay for it | 804 |
| ... and name the grant or project | 205 |
| Distinct grants (buyer + identifier) = units | 90 |
| Units researched | 90 |
| A public record of the grant was reported found | 83 |
| **Accepted: quote found word for word and a grant date** | **45** |
| ... of which the quote itself shows the date (stricter, added after the run) | 32 |
| Not accepted | quote not verified: 37, not found: 7, no date: 1 |

## Lead time: grant date to first call for tenders

- Accepted traces: 45. Grant came before the call in **44 of 45**.
- Lead, all accepted: median **367 days**, middle half 188 to 658 days, range -11 to 2087.
- Date used: decision or signing date in 37, project start date in 8.

- Stricter subset (date visible in the quote), n = 32: median **356 days**, middle half 188 to 652.

## After the hand check (`money_handcheck.json`)

- Clean traces (the buyer's own grant, date in the quote, source separate from the tender): **23 of 45**, in 10 countries.
- Lead: median **350 days**, middle half 188 to 641, range 78 to 1187; 21 of 23 at least 90 days, 17 at least 180.
- Set aside: date_not_in_quote: 8, programme_level: 6, uncertain_match: 4, circular_source_is_the_tender: 2, grant_after_call: 1, duplicate: 1.

| Where the grant was public | Accepted traces |
|---|---|
| beneficiary_news | 19 |
| eu_funding_register | 8 |
| other | 6 |
| government_news | 6 |
| national_funding_register | 4 |
| procurement_notice | 2 |

| Country | Accepted | Median lead (days) |
|---|---|---|
| PL | 21 | 336 |
| HU | 4 | 640 |
| FR | 3 | 171 |
| HR | 3 | 294 |
| FI | 2 | 634 |
| SK | 2 | 815 |
| IT | 2 | 1124 |
| LT | 1 | 641 |
| BE | 1 | 652 |
| DE | 1 | 242 |
| DK | 1 | 657 |
| LV | 1 | 563 |
| BG | 1 | 350 |
| EL | 1 | 459 |
| LU | 1 | 1602 |

| Industry | Accepted | Median lead (days) |
|---|---|---|
| Medical equipment | 7 | 493 |
| Software | 6 | 332 |
| Vehicles | 6 | 654 |
| IT hardware | 5 | 459 |
| Construction works | 5 | 252 |
| Electrical equipment | 4 | 72 |
| Lab equipment | 3 | 1364 |
| Other | 3 | 1378 |
| IT services | 3 | 577 |
| AV and telecom | 2 | 218 |
| Industrial machinery | 1 | 250 |

## Case cards (saw / could have said / happened)

**Országos Vízügyi Főigazgatóság (HU)**: grant `„CEF Operatív program 22-EU-TC-FAIRway Danube II 101122575”`
- Saw: 2023-06-01 (decision), other: "FAIRway Danube II, valued at 70 million euros (47 million euros EU funding), officially approved by the EU in June 2023, will continue the successful course in terms of fairway modernization along the Danube for the coming years." [https://www.ovf.hu/en/project/international-active-projects/fairway-danube-ii](https://www.ovf.hu/en/project/international-active-projects/fairway-danube-ii)
- Happened: 2026-08-31, call for tenders "Hungary – Sonars – 1db hajódrón többsugaras mérőfejjel" (ted:HU:598697-2026), **1187 days later**; project ends 2027-12

**HRVATSKA AKADEMSKA I ISTRAŽIVAČKA MREŽA CARNet (HR)**: grant `https://www.carnet.hr/projekt/e-sveucilista/`
- Saw: 2023-09-15 (decision), beneficiary_news: "Također, 15. rujna 2023. godine potpisan je ugovor o dodjeli bespovratnih sredstava za projekt e-Sveučilišta, koji se financira sredstvima Nacionalnog programa oporavka i otpornosti." [https://www.carnet.hr/wp-content/uploads/2024/07/Godis%CC%8Cnje-izvjes%CC%8Cc%CC%81e-2023..pdf](https://www.carnet.hr/wp-content/uploads/2024/07/Godis%CC%8Cnje-izvjes%CC%8Cc%CC%81e-2023..pdf)
- Happened: 2026-07-13, call for tenders "Hrvatska – Računalna oprema – Nabava opreme i namještaja za pokazne laboratorije" (ted:HR:483076-2026), **1032 days later**; project ends 2025-12-31

**Główny Urząd Geodezji i Kartografii (PL)**: grant `FERC.02.01`
- Saw: 2024-04-26 (decision), beneficiary_news: "Główny Urząd Geodezji i Kartografii zawarł dzisiaj Porozumienie z Centrum Projektów Polska Cyfrowa nr FERC.02.01-IP.01-0007/23 o dofinansowanie projektu „Integracja Państwowego Zasobu Geodezyjnego i Kartograficznego (Integracja PZGiK)”" [https://www.geoportal.gov.pl/aktualnosci/glowny-urzad-geodezji-i-kartografii-podpisal-porozumienie-na-dofinansowanie-projektu-integracja-panstwowego-zasobu-geodezyjnego-i-kartograficznego-w-dzialaniu-ferc-02-01/](https://www.geoportal.gov.pl/aktualnosci/glowny-urzad-geodezji-i-kartografii-podpisal-porozumienie-na-dofinansowanie-projektu-integracja-panstwowego-zasobu-geodezyjnego-i-kartograficznego-w-dzialaniu-ferc-02-01/)
- Happened: 2026-08-10, call for tenders "Polska – Usługi analizy danych – Opracowanie i weryfikacja integracji zasobów pzgik – utworzenie bazy danych w" (ted:PL:552952-2026), **836 days later**; project ends 2028-12-31

**A/S Øresund (DK)**: grant `Project 101158247 — 23-DK-TM-KALVEBOD-WORKS`
- Saw: 2024-06-15 (decision), beneficiary_news: "Europa Kommissionen har den 15. juni 2024 underskrevet en ny aftale om EU-støtte på op til 319 millioner kroner til etablering af to overhalingsspor ved Kalvebod mellem København Syd Station og Ørestad." [https://sundogbaelt.dk/nyheder-presse/nyheder/2024/ny-aftale-om-eu-stotte-til-overhalingsspor-ved-kalvebod](https://sundogbaelt.dk/nyheder-presse/nyheder/2024/ny-aftale-om-eu-stotte-til-overhalingsspor-ved-kalvebod)
- Happened: 2026-04-03, call for tenders "Danmark – Byggearbejder i forbindelse med jernbaner – Tender for a Construction Agreement regarding Passing Tr" (ted:DK:231370-2026), **657 days later**; project ends 2028

**Ville de Namur (BE)**: grant `Feder 21-27`
- Saw: 2024-11-21 (decision), other: "Vu l'Arrêté du Gouvernement wallon daté du 21 novembre 2024 octroyant une subvention à la Ville de Namur en vue de la mise en œuvre du projet "Parcours et jeux urbains dans le quartier historique et le quartier de la gare de Namur" du portefeuille "Namur, vill" [https://www.deliberations.be/namur/decisions/01-septembre-2026-18-00/feder-jeux-et-parcours-urbains-projet](https://www.deliberations.be/namur/decisions/01-septembre-2026-18-00/feder-jeux-et-parcours-urbains-projet)
- Happened: 2026-09-04, call for tenders "België – Stadsmeubilair – Jeux et parcours urbains" (ted:BE:612377-2026), **652 days later**; project ends 2027-10-31

**Kupiškio rajono savivaldybės administracija (LT)**: grant `2021–2027 metų Europos Sąjungos fondų plėtros programos pažangos priemonę Nr.11-`
- Saw: 2024-12-23 (decision), beneficiary_news: "Kupiškio miesto savivaldybės administracija 2024 m. gruodžio 23 d. pasirašė iš Europos Sąjungos struktūrinių fondų lėšų bendrai finansuojamo projekto „Gerinti sveikatos priežiūros paslaugų kokybę ir prieinamumą Kupiškio mieste“ Nr. 09-022-P-0020 sutartį." [https://www.kupiskis.lt/savivaldybe/naujienos/61/projektas-gerinti-sveikatos-prieziuros-paslaugu-kokybe-ir-prieinamuma-kupiskio-rajone:66](https://www.kupiskis.lt/savivaldybe/naujienos/61/projektas-gerinti-sveikatos-prieziuros-paslaugu-kokybe-ir-prieinamuma-kupiskio-rajone:66)
- Happened: 2026-09-25, call for tenders "Lietuva – Elektroterapijos prietaisai – Medicininė įranga (atviras tarptautinis)" (ted:LT:663407-2026), **641 days later**; project ends 2026-12-31

**ΔΗΜΟΣ ΗΛΙΟΥΠΟΛΗΣ (EL)**: grant `Α/Α ΠΡΟΣΚΛΗΣΗΣ ΟΠΣ 241`
- Saw: 2025-05-01 (start), beneficiary_news: "Η υλοποίηση του σημαντικού έργου Ψηφιακής Διακυβέρνησης για την πόλη και τους πολίτες ξεκινάει μετά από πυρετώδεις εργασίες για έξυπνη και βιώσιμη Ψηφιακή Διακυβέρνηση στον Δήμο Ηλιούπολης με τη χρηματοδότηση του ΕΣΠΑ 2021-2027." [https://ilioupoli.gr/index.php/2025/05/14/o-dimos-ilioupolis-exasfalise-chrimatodotisi-ypsous-1-702-39471-evro-apo-to-epicheirisiako-programma-psifiakos-metaschimatismos-2021-2027/](https://ilioupoli.gr/index.php/2025/05/14/o-dimos-ilioupolis-exasfalise-chrimatodotisi-ypsous-1-702-39471-evro-apo-to-epicheirisiako-programma-psifiakos-metaschimatismos-2021-2027/)
- Happened: 2026-08-03, call for tenders "Greece – Portable computers – Δράσεις Ψηφιακού Μετασχηματισμού του Δήμου Ηλιούπολης" (ted:EL:536358-2026), **459 days later**; project ends 2027

**ОБЩИНА ШУМЕН (BG)**: grant `BG16FFPR003-2.006-0064-С01`
- Saw: 2025-07-22 (decision), beneficiary_news: "На 22 юли 2025 г. получихме одобрение на проектното предложение, за което е днешният брифинг, и след изтичането на срока от 14 дни за обжалване предстои сключване на договор по този проект – „Концепция за създаване на съвременен туристически продукт, базиран н" [https://zashumen.bg/news-boutique/%D0%BA%D0%BC%D0%B5%D1%82%D1%8A%D1%82-%D0%BD%D0%B0-%D1%88%D1%83%D0%BC%D0%B5%D0%BD-%D0%BF%D1%80%D0%BE%D0%B4%D1%8A%D0%BB%D0%B6%D0%B0%D0%B2%D0%B0%D0%BC%D0%B5-%D0%BF%D0%BE%D0%BB%D0%B8%D1%82%D0%B8%D0%BA/](https://zashumen.bg/news-boutique/%D0%BA%D0%BC%D0%B5%D1%82%D1%8A%D1%82-%D0%BD%D0%B0-%D1%88%D1%83%D0%BC%D0%B5%D0%BD-%D0%BF%D1%80%D0%BE%D0%B4%D1%8A%D0%BB%D0%B6%D0%B0%D0%B2%D0%B0%D0%BC%D0%B5-%D0%BF%D0%BE%D0%BB%D0%B8%D1%82%D0%B8%D0%BA/)
- Happened: 2026-07-07, call for tenders "Bulgaria – Road construction works – ,,ИНЖЕНЕРИНГ ЗА СОЦИАЛИЗИРАНЕ И РЕМОНТИРАНЕ НА ИНФРАСТРУКТУРАТА И МАРШРУТ" (ted:BG:468192-2026), **350 days later**; project ends 2028-10-02

**Obec Plavecký Štvrtok (SK)**: grant `NFP401402B261`
- Saw: 2025-12-15 (decision), government_news: "Projekt výstavby v hodnote 9,88 milióna € schválil Úrad splnomocnenca vlády SR pre rómske komunity 15. decembra 2025 v rámci výzvy pre viac rozvinuté regióny (VRR)." [https://www.romovia.vlada.gov.sk/archiv-tlacovych-sprav/v-plaveckom-stvrtku-vyrastie-nova-zakladna-skola-povodnej-budove-hrozilo-zrutenie](https://www.romovia.vlada.gov.sk/archiv-tlacovych-sprav/v-plaveckom-stvrtku-vyrastie-nova-zakladna-skola-povodnej-budove-hrozilo-zrutenie)
- Happened: 2026-08-24, call for tenders "Slovakia – Construction work for school buildings – Novostavba SMART základnej školy v záujme inkluzívneho vzd" (ted:SK:583707-2026), **252 days later**

**Comune di Martina Franca (IT)**: grant `2021IT16FFPR002`
- Saw: 2026-04-24 (decision), national_funding_register: "DETERMINAZIONE DEL DIRIGENTE SEZIONE CRESCITA DIGITALE DELLE PERSONE DEL TERRITORIO E DELLE IMPRESE 24 aprile 2026, n. 220 CUP: J91J25001740002. PR Puglia FESR-FSE+2021-2027. Priorità I - Azione 1.8 - sub Azione 1.8.3. Avviso di selezione per il finanziamento " [https://burp.regione.puglia.it/documents/20135/2795977/DET_220_24_4_2026.pdf/0b2914a3-f335-5e57-9498-9e68be5ff939?t=1779451009613&download=true](https://burp.regione.puglia.it/documents/20135/2795977/DET_220_24_4_2026.pdf/0b2914a3-f335-5e57-9498-9e68be5ff939?t=1779451009613&download=true)
- Happened: 2026-10-01, call for tenders "Italia – Programmazione di software e servizi di consulenza – Procedura aperta ai sensi dell'art. 71 del D.Lgs" (ted:IT:676339-2026), **160 days later**

