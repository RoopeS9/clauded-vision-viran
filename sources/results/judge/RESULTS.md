# Can a second model call do the hand check?

Pass lines fixed before the run (`sources/judge.py`). The judge did not see the hand labels.

| | Hand check: ok | Hand check: set aside |
|---|---|---|
| Judge keeps | 73 | 28 |
| Judge sets aside | 3 | 10 |

- Agreement: **83 of 114 (73%)**; pass line 90%: **fail**.
- Of the 38 traces the hand check set aside, the judge kept 28 (74%); pass line at most 10%: **fail**.
- Of the 76 traces the hand check kept, the judge kept 73 (96%).
- By run: money: 25 of 45 agree; vis: 31 of 38 agree; filab: 27 of 31 agree.
## Read after the run (post hoc)

- 17 of the hand check's set-asides were for reasons the judge was not asked about and that code can check (no date in the quote, duplicate, the source is the tender itself, grant after the call). The judge kept 14 of them, as expected.
- On the one question it was asked (is this the buyer's own cause?), 97 traces: both keep 73; judge keeps what the reader set aside 14; judge sets aside what the reader kept 3; both set aside 7.
- The reader's set-asides here were mostly 'could not tell from the quote alone' or 'looks like a programme, not the buyer's project'. The judge opened the page and gives a specific reason each time (for example a register naming the buyer as beneficiary). Who is right needs a third, careful reading of those traces; until then the hand check stays, and the judge is not adopted.

## A blind third reading of the identity disagreements

A third reader (another model, with neither earlier label, opening every page) read the 17 identity disagreements mixed with 8 controls where reader and judge had agreed. Controls: 8 of 8 matched. Disagreements: the third reader sided with **the judge in 12**, with the first hand reading in 3, and could not tell in 2.
So on the question 'is this the buyer's own cause', the judge was right more often than the quick hand reading, which had set aside traces it could not settle from the quote alone. The hand labels were revised where judge and third reader agreed against them (11 traces; first labels kept in each handcheck file). What this supports: dates, duplicates and 'the source is the tender itself' are checked by code; the identity question can go to a model judge. What it does not yet do: pass a test fixed in advance. The judge failed the one set tonight, against labels that turned out to be the weaker side.


## Disagreements (for re-reading)

- `money:m012` hand: date_not_in_quote; judge: own: The page lists project HUSKROUA/23/RI/2.1/001 and names St. Damjan Greek Catholic Hospital among its partners, so it concerns the buyer’s own project identified as the tender’s funding cause.
- `money:m014` hand: grant_after_call; judge: own: The page describes SIBA’s own rehabilitation project, identifies the equipment as needed for it, and schedules a contract for the equipment, linking the tender to that project.
- `money:m022` hand: uncertain_match; judge: own: Kohesio identifies Université Clermont Auvergne as the beneficiary of the MODE project for acquiring scientific equipment, matching the project named as the tender’s cause.
- `money:m029` hand: date_not_in_quote; judge: own: The page describes HaminaKotka Satama Oy’s own onshore-power project at the Port of HaminaKotka, including equipment needed for the purchase, so it is the project causing this tender—not the tender itself.
- `money:m030` hand: date_not_in_quote; judge: own: The page describes Finland’s specific EU-funded CBRN stockpiling project 101101706, lists the National Emergency Supply Agency among its consortium members, and includes CBRN identification and monitoring equipment in th
- `money:m034` hand: uncertain_match; judge: own: The PDF lists Gmina Milanów’s grant for a project with the same title, and the municipality says that project includes replacing hydrants; the tender notice’s 001/25 is the call number, while its explanatory text gives 0
- `money:m043` hand: circular_source_is_the_tender; judge: own: The page identifies the same EU-funded digital-transformation project that UCK WUM itself is carrying out, and the tender names that project as the purchase’s cause.
- `money:m046` hand: date_not_in_quote; judge: own: The page identifies a specific CEF-funded HSL Eurolink project coordinated by SNCF Réseau, matching the tender’s project and buyer rather than describing only a general programme or the tender notice itself.
- `money:m048` hand: date_not_in_quote; judge: own: The page lists a funded project for RPWiK Tychy itself, and the company’s description of that project includes rebuilding its water-meter reading system, matching the purpose of this remote-reading tender.
- `money:m053` hand: date_not_in_quote; judge: own: The page describes e-Zdrowie KPO as a project for which Centrum e-Zdrowia is the beneficiary, matching the project named as the cause of this tender.
- `money:m055` hand: date_not_in_quote; judge: own: The page concerns the Latvia–Estonia ULP-RES wind park grant, lists Utilitas Wind SIA and Utilitas Wind OU as applicants, and identifies the funded action as part of Utilitas’ wind park project, matching the project cite
- `money:m057` hand: duplicate_of_m038; judge: own: The page describes SUM’s own KPO-funded teaching-facilities project under the same support-agreement number cited as the tender’s funding cause, so it is about the buyer’s own project, not the tender itself.
- `money:m058` hand: programme_level; judge: own: The page describes the same EU-funded project, identifying project 101181576 and the matching project title; although it describes KAS-wide activity and is hosted by Olsztyn’s tax administration chamber, this is the proj
- `money:m061` hand: programme_level; judge: own: The page concerns an EU-funded project implemented by Narodowy Fundusz Zdrowia under project FERS.04.15-IP.07-0003/23, matching one of the tender’s stated project identifiers, so it is the buyer’s own project and the sta
- `money:m065` hand: uncertain_match; judge: own: The page is about the Silesian Interdepartmental Laboratory of Aviation Technology, and the matching project is identified as a grant beneficiary project of Silesian University of Technology—the same project named as the
- `money:m072` hand: uncertain_match; judge: own: The page describes B-BAND as a project led by the Kineziological Faculty of Split, and the tender notice links its EU funding to that same B-BAND project.
- `money:m077` hand: ok; judge: programme_or_general: The page describes a grant project supporting a network of mental-health facilities, not a grant or project identified as the Opole hospital’s own; the tender’s funding reference links it to that wider project.
- `money:m078` hand: date_not_in_quote; judge: own: The page describes the e-Zdrowie KPO project with Centrum e-Zdrowia as its beneficiary, and the tender identifies that same project as the purchase’s cause.
- `money:m079` hand: programme_level; judge: own: The page names LIFE Living Rivers as a specific 2023–2032 Slovak project, and the project partner listing identifies Slovak Water Management Enterprise (SVP) as an associated beneficiary; because the tender notice names 
- `money:m088` hand: programme_level; judge: own: Although the page provides broader ESPON programme context, it explicitly identifies ESPON EGTC as the single beneficiary of Priority Axis 1 and describes that programme’s funded single operation, so it concerns the buye
- `vis:v004` hand: uncertain_match; judge: own: The notice concerns Galway City Council’s earlier air-to-water maintenance contract for the Radharc na Greinne housing scheme, making it an own-project contract trace consistent with the stated expiry cause—not a general
- `vis:v005` hand: programme_level; judge: own: The page describes HOFOR’s Brøndbyvester Waterworks expansion with a pellet reactor and a pilot project to soften drinking water, matching the tender’s stated modernization and central-softening cause.
- `vis:v024` hand: ok; judge: the_tender_itself: The page is Cork Education and Training Board’s prior-information notice for the same clinical simulation and veterinary assessment equipment procurement, so it is part of this tender rather than evidence of a separate e
- `vis:v025` hand: earlier_round_of_the_same_tender; judge: own: The page is Region Hovedstaden’s earlier procurement for storage units for its Center for Properties, and the 2026 notice describes the same purchase as a re-tender, making it the buyer’s earlier contract round and the s
- `vis:v030` hand: uncertain_match; judge: own: The page concerns APAVIL’s own funded connection project and includes distribution-network extensions, which align with the tender’s stated network-extension rationale, though it does not link the failed-meter replacemen
- `vis:v084` hand: ok; judge: different_thing: The page concerns a separate 2023 Tartu University Hospital tender for infusion and transfusion systems; the 2026 notice is for supplies and sets new framework agreements through 30 June 2029, so the page does not establ
- `vis:v091` hand: uncertain_match; judge: own: The page is DDLETB’s own 2025 tender for an industrial-equipment framework for its training-centre apprentice courses, making it a directly related earlier contract round consistent with the 2026 tender’s stated framewor
- `filab:f596386-2025` hand: uncertain_match; judge: own: The PDF lists Savonia’s JTF-funded investment project that the tender notice names as its funding source; the quoted Energy Cluster entry is a different project in the same PDF.
- `filab:f674904-2025` hand: uncertain_match; judge: own: The page concerns the University of Helsinki’s own cryoEM facility, reports 2025 instrument funding, and describes plans for the same 300 keV microscope and cryo-FIB/SEM sought in the tender, although it does not explici
- `filab:f593251-2026` hand: date_not_supported; judge: own: The page describes the University of Oulu’s own ERDF-funded BioParts project and says it will add microthermophoresis equipment to Biocenter Oulu’s research services, matching the tender’s stated BioParts funding cause.
- `filab:f827374-2026` hand: date_not_supported; judge: own: The page describes Tulli’s own CCEI-funded Finnish Customs Laboratory project, whose instrument-acquisition and pesticide-analysis objectives match the GC-MSMS purchase, making it the project-level cause rather than the 
