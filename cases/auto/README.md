# Auto predictions from tender documents (as of 2026-11-28)

Each row is a construction tender in Viran's dataset whose own documents state a planned completion date. The quote is verbatim from the document (whitespace collapsed); file, page marker and document id say where. Window and light follow the ST02 registry and `verify.triage_light` (Finnish buyers: completion -17..-8 months; others: -9..0 months). The light is the *timing* light for a generic furniture supplier in that country; the ST09 route cap is not applied (indicative routes for Finnish buyers are in `predictions.json`). Live predictions, not scored. Method, precision (27/30 = 90%) and coverage: `analysis/results/doc_completion_mining.md`.

| # | Project | Buyer | Completion | Furniture window | Light |
|---|---|---|---|---|---|
| 1 | Sallilan uusi koulu- ja päiväkotirakennus | Huittisten kaupunki, tekniset palv (FI) | 2027-11-26 (day) | 2026-06-26 .. 2027-03-26 | green |
| 2 | Suomi – Rakennustyöt – Noljakan uusi päiväkoti, KVR-urakka | Pohjois-Karjalan hankintatoimi (FI) | 2027-11-30 (day) | 2026-06-30 .. 2027-03-30 | green |
| 3 | Liedon keskuskoulun uusi pajarakennus ja vanhan purku, kokonaisurakka | Liedon kaupunki (FI) | 2027-11-30 (day) | 2026-06-30 .. 2027-03-30 | green |
| 4 | Joutsan päiväkoti, uudisrakennushanke - tekninen KVR-urakka | Joutsan kunta (FI) | 2027-07-30 (day) | 2026-02-28 .. 2026-11-30 | green |
| 5 | Brundalen skole - Nytt autismetilbud - Invitasjon til konkurranse med  | Trondheim kommune (NO) | 2027-05-01 (day) | 2026-08-01 .. 2027-05-01 | green |
| 6 | Markedsundersøkele - oppføring av ny barnehage august 2027 | NORDRE FOLLO KOMMUNE (NO) | 2027-08-31 (month) | 2026-11-30 .. 2027-08-31 | green |
| 7 | Umbau und Erweiterung der Katharinengrundschule in Straelen - Heizung, | Stadt Straelen (DE) | 2027-12-31 (day) | 2027-03-31 .. 2027-12-31 | green |
| 8 | Immersive Theater Installation and Exhibition Alterations | Scottish Seabird Centre (GB) | 2027-03-31 (month) | 2026-06-30 .. 2027-03-31 | green |
| 9 | KK - Prekvalifisering - 63242 Ny barneskole, Omsundet | Kristiansund kommune (NO) | 2028-07-31 (day) | 2027-10-31 .. 2028-07-31 | yellow |
| 10 | Suomi – Rakennustyöt – Jämsän sosiaali- ja terveyskeskus, KVR-urakka | Keski-Suomen hyvinvointialue/Tilap (FI) | 2028-10-31 (month) | 2027-05-31 .. 2028-02-29 | yellow |
| 11 | Uusi ympärivuorokautisen palveluasumisen yksikkö vuokramallilla | Etelä-Karjalan hyvinvointialue (FI) | 2028-10-31 (month) | 2027-05-31 .. 2028-02-29 | yellow |
| 12 | Ennakkoilmoitus ja markkinavuoropuhelukutsu, Pukinmäenkaaren peruskoul | Helsingin kaupunki, kaupunkiympäri (FI) | 2029-04-30 (month) | 2027-11-30 .. 2028-08-30 | yellow |
| 13 | Suomi – Rakennustyöt – Ennakkoilmoitus: Laajasalon peruskoulun peruspa | Helsingin kaupunki, kaupunkiympäri (FI) | 2029-06-30 (month) | 2028-01-30 .. 2028-10-30 | yellow |
| 14 | Ny sjukeheim Bråvolltunet | Norconsult (NO) | 2029-11-30 (day) | 2029-02-28 .. 2029-11-30 | yellow |
| 15 | Samverkansentreprenad för tillbyggnad och ombyggnad av I-huset Hudding | Locum AB (SE) | 2030-12-31 (quarter) | 2030-03-31 .. 2030-12-31 | yellow |

### 1. Sallilan uusi koulu- ja päiväkotirakennus
Huittisten kaupunki, tekniset palvelut (FI). Completion anchor **2027-11-26**, furniture window **2026-06-26 .. 2027-03-26**, light **green**.

> Tilojen on oltava paikalleen asennettuna, nollavirheluovutettuna, loppusiivottuna ja rakennusvalvonnan lopputarkastettuna tilaajan kalustusta varten viimeistään 26.11.2027.

English (our translation): The premises must be installed in place, delivered defect-free, final-cleaned and given a final inspection by the building authority, ready for the client's furnishing, at the latest by 26.11.2027.

Source: document 21236707, `TarjouspyyntoRaportti633861.pdf`, --- page 2 ---; tender published 2026-11-05. Notice: https://www.hankintailmoitukset.fi/fi/public/procedure/39720/enotice/61247/
Route (indicative): OPEN.
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 2. Suomi – Rakennustyöt – Noljakan uusi päiväkoti, KVR-urakka
Pohjois-Karjalan hankintatoimi (FI). Completion anchor **2027-11-30**, furniture window **2026-06-30 .. 2027-03-30**, light **green**.

> 8.2 Rakennusaika Kohteen tulee olla valmis ja vastaanotettu 30.11.2027 mennessä.

English (our translation): 8.2 Construction period: The building must be complete and accepted by 30.11.2027.

Source: document 1031695, `Rakennuttajan asiakirjat.zip/Rakennuttajan asiakirjat/Urakkaohjelma_Noljakan päiväkoti.pdf`, --- page 12 ---; tender published 2026-02-02. Notice: https://ted.europa.eu/en/notice/-/detail/75679-2026
Route (indicative): FRAMEWORK.
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 4.

### 3. Liedon keskuskoulun uusi pajarakennus ja vanhan purku, kokonaisurakka
Liedon kaupunki (FI). Completion anchor **2027-11-30**, furniture window **2026-06-30 .. 2027-03-30**, light **green**.

> Rakennuksen tulee saada rakennusvalvonnan käyttöönottolupa viimeistään 30.11.2027.

English (our translation): The building must obtain the building authority's permit to take it into use at the latest by 30.11.2027.

Source: document 14582363, `Liedon_keskuskoulun_uusi_pajarakennus_urakkaohjelma.pdf`, --- page 19 ---; tender published 2026-08-28. Notice: https://www.hankintailmoitukset.fi/fi/public/procedure/36469/enotice/55852/
Route (indicative): OPEN.
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 4. Joutsan päiväkoti, uudisrakennushanke - tekninen KVR-urakka
Joutsan kunta (FI). Completion anchor **2027-07-30**, furniture window **2026-02-28 .. 2026-11-30**, light **green**.

> Rakennusaika Hankkeelle annetaan rakennusaikaa siten, että rakennushankeen on oltava valmis ja hyväksytysti vastaanotettu viimeistään 30.07.2027.

English (our translation): Construction time: the construction project must be complete and formally accepted at the latest by 30.07.2027.

Source: document 3135200, `0055-08 Joutsan päiväkoti, urakkaohjelma.pdf`, --- page 15 ---; tender published 2026-06-18. Notice: https://www.hankintailmoitukset.fi/fi/public/procedure/34433/enotice/51938/
Route (indicative): UNCLEAR.
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 5. Brundalen skole - Nytt autismetilbud - Invitasjon til konkurranse med samspill
Trondheim kommune (NO). Completion anchor **2027-05-01**, furniture window **2026-08-01 .. 2027-05-01**, light **green**.

> Størst usikkerhet er knyttet til om det vil være tilstrekkelig tid til å gjennomføre prosjektet i henhold til mål om overtakelse 01.05.2027.

English (our translation): The greatest uncertainty is whether there will be enough time to carry out the project in line with the goal of handover on 01.05.2027.

Source: document 2009509, `Del II-Kontraktsgrunnlag _Brundalen skole autismetilbud.docx.pdf`, --- page 18 ---; tender published 2026-05-22. Notice: https://doffin.no/en/Notice/Details/2026-109297
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 6. Markedsundersøkele - oppføring av ny barnehage august 2027
NORDRE FOLLO KOMMUNE (NO). Completion anchor **2027-08-31**, furniture window **2026-11-30 .. 2027-08-31**, light **green**.

> Denne barnehagen må stå ferdig august 2027.

English (our translation): This kindergarten must be finished in August 2027.

Source: document 2221434, `MarkedsundersÃÂ¸kelse - ny barnehage 2027.docx`, no page marker (non-PDF); tender published 2026-03-13. Notice: https://doffin.no/en/Notice/Details/2026-105179
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 7. Umbau und Erweiterung der Katharinengrundschule in Straelen - Heizung, Klima, Sanitär
Stadt Straelen (DE). Completion anchor **2027-12-31**, furniture window **2027-03-31 .. 2027-12-31**, light **green**.

> Fertigstellungsfristen dieses Vertrages sind dabei insbesondere auch deswegen erforderlich, um die rechtzeitige Fertigstellung nach dem Zuwendungsbescheid für das überwiegend zuwendungsfinanzierte Vorhaben, die bis spätestens zum 31.12.2027 für das Gesamtvorhaben erfolgen muss, sicherzustellen.

English (our translation): The completion deadlines of this contract are required in particular to ensure timely completion under the grant decision for the largely grant-funded project, which must be completed for the whole project by 31.12.2027 at the latest.

Source: document 13427198, `Anlage 3a - VOB-B-Vertrag.pdf`, --- page 1 ---; tender published 2026-08-13. Notice: https://oeffentlichevergabe.de/ui/en/search/details?noticeId=597c6d80-f52d-482a-8e30-4018fd859fb1
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 8. Immersive Theater Installation and Exhibition Alterations
Scottish Seabird Centre (GB). Completion anchor **2027-03-31**, furniture window **2026-06-30 .. 2027-03-31**, light **green**.

> Outline Project Programme A Spring opening is targeted for the immersive space and exhibition alterations with all work, commissioning, handover and training to be complete by the end of March 2027.

Source: document 19011184, `Lot 1 - SSC ITT and ERs - Base Build Contractor - Exhibition alterations and immersive space installation.zip/ITT Instructions - D+B - BB - Exhibition alterations and immersive space installation (PCS).pdf`, --- page 7 ---; tender published 2026-09-18. Notice: None
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 9. KK - Prekvalifisering - 63242 Ny barneskole, Omsundet
Kristiansund kommune (NO). Completion anchor **2028-07-31**, furniture window **2027-10-31 .. 2028-07-31**, light **yellow**.

> ingsplan forutsettes vedtatt innen 01.05.27 • Offentlig saksbehandlingstid skal settes til 12 uker for rammesøknad og til 3 uker for igangsettingssøknad, gitt komplette søknader Ønsket overtakelse av samtlige kontraktsarbeider er 31.07.2028, tilsvarende byggetid på 74 uker.

English (our translation): Desired handover of all contract works is 31.07.2028, corresponding to a construction time of 74 weeks.

Source: document 15343146, `I.10 Del I - Konkurransegjennomføring (8407, FAO del III).pdf`, --- page 20 ---; tender published 2026-09-03. Notice: https://doffin.no/en/Notice/Details/2026-114006
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 10. Suomi – Rakennustyöt – Jämsän sosiaali- ja terveyskeskus, KVR-urakka
Keski-Suomen hyvinvointialue/Tilapalvelut (FI). Completion anchor **2028-10-31**, furniture window **2027-05-31 .. 2028-02-29**, light **yellow**.

> Kohteen arvioitu urakka-aika on 09/2026 - 10/2028, joka sisältää toteutussuunnitteluvaiheen.

English (our translation): The target's estimated contract period is 09/2026 - 10/2028, which includes the implementation-design phase.

Source: document 499229, `Kosteudenhallintaselvitys.pdf`, --- page 7 ---; tender published 2026-05-19. Notice: https://ted.europa.eu/en/notice/-/detail/340804-2026
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 11. Uusi ympärivuorokautisen palveluasumisen yksikkö vuokramallilla
Etelä-Karjalan hyvinvointialue (FI). Completion anchor **2028-10-31**, furniture window **2027-05-31 .. 2028-02-29**, light **yellow**.

> Hankkeen kilpailutus 7-9.2026 Toteuttajan valinta ja aiesopimus 10/2026 Suunnitteluvaihe 11/2026-5/2027 Rakentaminen 06/2027-10/2028 Kohteen luovutus ja vuokrasopimus 10/2028

English (our translation): Procurement 7-9.2026; selection and letter of intent 10/2026; design phase 11/2026-5/2027; construction 06/2027-10/2028; handover of the facility and lease agreement 10/2028.

Source: document 4290894, `TarjouspyyntoRaportti613116.pdf`, --- page 2 ---; tender published 2026-06-24. Notice: https://www.hankintailmoitukset.fi/fi/public/procedure/34560/enotice/52156/
Route (indicative): FRAMEWORK.
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 12. Ennakkoilmoitus ja markkinavuoropuhelukutsu, Pukinmäenkaaren peruskoulun perusparannus
Helsingin kaupunki, kaupunkiympäristön toimiala (FI). Completion anchor **2029-04-30**, furniture window **2027-11-30 .. 2028-08-30**, light **yellow**.

> Rakentamisen tavoiteltu aloitusajankohta on kesäkuussa 2027 ja tavoiteltu valmistumisaika huhtikuussa 2029, joten perusparannuksen urakka-ajan ennakoidaan olevan 22 kuukautta.

English (our translation): The targeted start of construction is June 2027 and the targeted completion April 2029, so the renovation contract period is expected to be 22 months.

Source: document 2725448, `TarjouspyyntoRaportti613560.pdf`, --- page 2 ---; tender published 2026-06-14. Notice: https://www.hankintailmoitukset.fi/fi/public/procedure/34145/enotice/51491/
Route (indicative): FRAMEWORK.
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 13. Suomi – Rakennustyöt – Ennakkoilmoitus: Laajasalon peruskoulun perusparannus ja laajennus,
Helsingin kaupunki, kaupunkiympäristön toimiala (FI). Completion anchor **2029-06-30**, furniture window **2028-01-30 .. 2028-10-30**, light **yellow**.

> AIKATAULU projektinjohtourakoitsijan kilpailutus 08/2026 - 02/2027 rakentaminen 06/2027 - 05/2029 tilojen käyttöönotto 06/2029 toiminnan aloitus 08/2029 Pääasiallinen hankintalaji Rakennusurakka Hankintaa tai osaa koskevat lisätiedot Ha

English (our translation): Schedule: project-management contractor tendering 08/2026-02/2027; construction 06/2027-05/2029; premises taken into use 06/2029; operations start 08/2029.

Source: document 1462555, `TarjouspyyntoRaportti616530.pdf`, --- page 2 ---; tender published 2026-06-09. Notice: https://ted.europa.eu/en/notice/-/detail/392803-2026
Route (indicative): FRAMEWORK.
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 14. Ny sjukeheim Bråvolltunet
Norconsult (NO). Completion anchor **2029-11-30**, furniture window **2029-02-28 .. 2029-11-30**, light **yellow**.

> Kontraktsoppstart er planlagt til 30.11.2026, med forventet ferdigstillelse 30.11.2029.

English (our translation): Contract start is planned for 30.11.2026, with expected completion 30.11.2029.

Source: document 14898701, `NS8407_Del I - Bråvolltunet - Ny sjukeheim Kinsarvik.pdf`, --- page 4 ---; tender published 2026-08-28. Notice: https://doffin.no/en/Notice/Details/2026-113709
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

### 15. Samverkansentreprenad för tillbyggnad och ombyggnad av I-huset Huddinge Sjukhus
Locum AB (SE). Completion anchor **2030-12-31**, furniture window **2030-03-31 .. 2030-12-31**, light **yellow**.

> Preliminärt beräknas färdigställandetiden för projektet i sin helhet vara Q4 2030.

English (our translation): The completion time for the project as a whole is preliminarily estimated at Q4 2030.

Source: document 17484463, `Kontrakt samverkansentreprenad LOC2026-3669.pdf`, --- page 17 ---; tender published 2026-10-02. Notice: https://www.e-avrop.com/locum/e-Upphandling/Announcement.aspx?id=74238
Furniture calls by this buyer since the tender (dataset + Hilma for FI): 0.

## Also extracted, not in the top 15

- S-gården, sanering/renovering vån 1 Södra delen (SE, 2027-06-14): good (rank > 15). Aland government property, furniture route unknown
- Suomi – Rakennustyöt – Hyvinkään ikääntyneiden asumispalveluyksikkö - rakennetta (FI, 2028-03-31): good (rank > 15). phrase says: if the lease object is completed after Q1/2028 (schedule Q1/2028)
- Keila Kooli Pargimaja liginullenergia korpuse ehitustööd (EE, 2028-07-02): good (rank > 15). 
- Invitasjon til markedsdialog i forbindelse med Nytt Mjøssykehus, på vegne av Hel (NO, 2032-12-31): good (rank > 15). range 2032-2033, first year used
- Uusi Anttila- päiväkoti (FI, 2027-06-01): good (rank > 15). lease model: premises handed over to the municipality as tenant
- Applicering av Liner - Bara Badsjö (SE, 2027-05-14): not furniture-relevant. sewer relining
- Deutschland – Bauarbeiten für Militärgebäude und -einrichtungen – HAB_SaaleckKa, (DE, 2027-05-14): not furniture-relevant. building type and scope unclear (site code only)
- Generalsanierung Mittelschule Marktheidenfeld - Einrichtung Fachräume Werken / H (DE, 2027-08-06): not furniture-relevant. this tender IS the furniture fit-out of the school, not a prediction
- Suomi – Aitojen, kaiteiden ja turvalaitteiden asennustyöt – Tikkurilan osaamiska (FI, 2028-10-18): not furniture-relevant. fences and railings
- 2026 48 Single party FWA for the Supply, Delivery, Installation and Commissionin (IE, 2026-11-30): wrong statement. equipment supply, not a building
- Renovace kulturní památky Zámek Obříství - znovu vyhlášení (CZ, 2028-06-30): not furniture-relevant. castle renovation, furniture implausible
- Suomi – Rakennustyöt – Turun yliopiston kasvitieteellisen puutarhan perusparannu (FI, 2027-03-30): not furniture-relevant. greenhouse renovation, excluded as furniture-implausible
- EL-26-08 Totalentreprise for nytt tilbygg ved Vestad skole (NO, 2026-07-01): completion already passed or not building-level. completion 1.7.2026 already passed; statement published after window closed
- Suomi – Rakennusten asennustyöt – Kirkkonummen kunnan pääkirjaston (Kirjastotalo (FI, 2026-07-03): not furniture-relevant. cooling installation in a library, no furniture
- Valkean ruusun koulun laajennus kvr-urakkana (FI, 2026-09-30): completion already passed or not building-level. 
- UUSI - Rohdaisten koulun vanhan osan kunnostus - Pyhärannan kunta (FI, 2026-09-30): not furniture-relevant. facade renovation
- Travaux d'installation de piscine - bassin en inox à exécuter dans l’intérêt de  (LU, 2026-06-30): wrong statement. truck movements, not completion
- Contrato mixto, suministro y servicios, por lotes, consistente en el Apoyo Técni (ES, 2026-07-31): wrong statement. not construction
