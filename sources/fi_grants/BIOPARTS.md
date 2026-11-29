# Money, Finland, lab equipment: a grant's shopping list, four items in and three to come

Made on 29 Nov 2026 by the process in `sources/README.md` (section 3). Every quote below was found word for word on its page; every notice was read in Hilma.

## University of Oulu, Biocenter Oulu: BioParts (ERDF, project A81573)

- **In one line:** the University of Oulu got EU regional money to buy seven pieces of lab equipment by the end of 2027 and wrote the list on its project page. Four have been tendered, each tender naming the grant. Three have not: we expect them before 31 Dec 2027.
- **Saw:** 10 Sep 2025, "The BioParts project started in May 2025 and will continue until the end of 2027." ([launch news](https://ouluhealth.fi/biocenter-oulu-launched-a-bioparts-eakr-project/)). The project page ([source](https://www.oulu.fi/fi/projektit/bioparts-biologisten-nanopartikkelien-karakterisoimisen-infrastruktuuri), read 29 Nov 2026; its own date is not stated; project period 1 May 2025 to 31 Dec 2027) lists the purchases: "Hankittavat laitteistot näytteen käsittelyyn (nanonestegromatografia, ultrasentrifugaatio ja vitrifikaatio), karakterisointiin (dynaaminen valonsironta, massafotometria ja mikrotermoforeesi) sekä mallintamiseen (GPU laskentaklusteri) integroidaan osaksi olemassa olevia Biocenter Oulun tutkimusinfrastruktuuripalveluita." In English: sample preparation (nano liquid chromatography, ultracentrifugation, vitrification), characterisation (dynamic light scattering, mass photometry, microscale thermophoresis) and modelling (GPU computing cluster).
- **Happened** (first call for each item, all in Hilma, all naming "BioParts"):

  | Item on the list | First call | Days after the launch news | Hilma notice | Stated maximum price |
  |---|---|---|---|---|
  | Device measuring dynamic, electrophoretic and static light scattering (DLS, ELS, SLS) with sample automation | 2025-10-08 | 28 | 2025-031597 | €140 000 |
  | A mass photometry system | 2025-11-09 | 60 | 2025-033624 | €260 000 |
  | Ultracentrifuge and rotors | 2026-06-12 | 275 | 2026-051532 | not read |
  | Microscale thermophoresis device | 2026-08-27 | 351 | 2026-055613 | not read |

- **Say:** three more calls for tenders by the University of Oulu, each naming BioParts: **a nano liquid chromatography system, a vitrification device, a GPU computing cluster**. For suppliers of chromatography instruments, cryo-sample preparation and research computing. **When:** before the project ends on 31 Dec 2027. The four so far came 28, 60, 275 and 351 days after the launch news.
- **Rule:** Money family, signal ST04 (funding granted with scope): a grant-funded investment project buys what its public equipment list names, before the project's end date, and its calls name the project.
- **What you will see:** an open call in Hilma, written in English, with the maximum price stated in the text (the light-scattering call said €140,000, the mass photometry call €260,000). The larger ones also appear on TED.
- **What a supplier does now:** the project page names the unit and the project's contact route; the specification for each remaining instrument is still unwritten.
- **Not out yet:** checked 2026-11-29 04:25–04:40 Helsinki. Hilma: full-text search within notices of business ID 0245895-5 published since 2025-05-01: 'BioParts OR A81573' -> 9 notices (4 purchases); 'chromatograph* OR kromatograf* OR nanoLC' -> 0 naming BioParts (one GC-MS call of 3 Mar 2026 belongs to another purchase); 'vitrif* OR plunge freez* OR cryo*' -> 0; 'GPU OR laskentaklust*' -> 0. TED: calls by 'Oulun yliopisto' since 2025-05-01 in product divisions 38, 33, 42, 09, 24, 31, 51: mass photometry (10 Nov 2025) and microscale thermophoresis (27 Aug 2026) name BioParts; none for the three remaining items. Division 30/48 (computing) not searched on TED.
- **How it will be scored (fixed now):** right for each item if a Hilma or TED call by the University of Oulu that names BioParts or A81573 and is for that item is published by 31 Dec 2027.

## What this case shows

- The diagram's Money box for lab equipment works as drawn: the grant comes first, the list of instruments is public, and each tender prints the grant's name. The link from list to tender is exact, with no name guessing.
- The public list alone is not enough to say "not out yet": two of the four published calls are too small for TED and have no Finnish title in Hilma's index. A TED-only or title-only check would have wrongly forecast them. The check must search Hilma's full text for the project's name.
- One case, read by hand. It is a worked example and three registered forecasts. For the rate across all Finnish lab-equipment calls see `sources/fi_lab/RESULTS.md` (a public page gives a grant or project date at least 90 days ahead for 22 of 263).

## Two more grants, checked the same way

| Grant (page says it will buy) | Then, in Hilma | Status |
|---|---|---|
| **University of Oulu, H2Go Invest** (ERDF, 1 May 2025 to 31 Dec 2027): "a mobile hydrogen refueling station will be acquired" ([page](https://www.oulu.fi/en/projects/h2go-invest)) | 10 Jun 2026, call 2026-051165: "Procurement of Relocatable filling and Hydrogen Production (electrolyser) device with transportable hydrogen storage (H2Go Invest Project)"; the notice says it "is carried out as part of the H2Go Invest project". Award notice 16 Aug 2026, a further call 22 Aug 2026 | **happened**; notice opened and read |
| **University of Eastern Finland, cancer laboratory SYLI** (ERDF, 1 Jan 2025 to 30 Jun 2027): "soludiagnistiikkalaite syöpäsolujen eristämiseksi verenkierrosta, kuoppalevypipetointirobotti" (an instrument to isolate cancer cells from the bloodstream, a microplate pipetting robot) ([page](https://uefconnect.uef.fi/syli-investointihanke)) | 3 Jul 2025, call 2025-158829: "Identification, isolation, and enumeration of circulating tumor cells"; 26 Nov 2024, call 2024-151290: "An automated pipetting system" | **titles match the list**; these notices are in Hilma's older format and could not be opened through the API, so whether they name SYLI was not confirmed |

Full-text check of Hilma for the other leads' project names (all buyers, notices since Jan 2025, `hilma_project_name_check.json`): KiertoBIO 0 notices, AMPEERI 0, MAGICS 0. Kajaani's "Teknologia kehittyy" investment has four notices so far (a cobot welding station and others, by the City of Kajaani and the university of applied sciences).

## Other Finnish equipment grants found by the same search (leads; not yet checked against Hilma)

`candidates.json` holds 23 projects in 12 regions, 15 with a quote verified on the page. The larger ones:

| Buyer | Grant | Decided or announced | Ends | What the page says it will buy |
|---|---|---|---|---|
| University of Oulu, Centre for Material Analysis | Research Council of Finland, about €1.4M (AMPEERI) | Nov 2025 | 2028 | thin film fabrication devices, a nanoscale 3D printer, an in situ electron microscope |
| Tampere University, Tampere Imaging Facility | Research Council of Finland, €500,000 share | Mar–Apr 2025 | 2027–2028 | equipment for rapid 3D imaging of biological and biomaterial samples |
| University of Eastern Finland (SYLI) | ERDF, €625,240 | Nov 2024 | Jun 2027 | a cell-diagnostics instrument, a microplate pipetting robot, tissue-sample equipment |
| University of Oulu (H2Go Invest) | ERDF, €1,050,000 | 2025 | Dec 2027 | a relocatable hydrogen refuelling station |
| Kajaani University of Applied Sciences | ERDF, €708,884 | May 2025 | Dec 2027 | material-testing equipment, a multifunction lathe, metal 3D printing, robotic welding |

AMPEERI, read on 29 Nov: Oulu's etching-system call of 20 Nov 2026 (TED 807537-2026) is "funded partly by Research Council of Finland" and is for fabricating microstructures for biomedicine and sensors, which fits AMPEERI, but it does not name the project. The "3D-tulostusjärjestelmä" call of 7 Oct 2026 describes an ordinary prototyping printer, not a nanoscale one. So the nanoscale 3D printer and the in situ electron microscope look still to come; not registered as forecasts because the link is not confirmed.

Both universities have published instrument calls since these grants (Tampere: a 3D laser scanning microscope, 1 Jul 2025; Oulu: an ICP-RIE etching system on 20 Nov 2026 "funded partly by Research Council of Finland", a 3D printing system on 7 Oct 2026). Whether those belong to these grants needs each notice read; that was not done tonight.
