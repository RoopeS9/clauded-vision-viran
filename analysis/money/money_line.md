# Money line: what is at stake, and for whom

Prepared 28 Nov 2026. All Finnish figures come from the Hilma API (live pull 28 Nov 2026), scripts in this folder. Web figures were fetched 28 Nov 2026 with Parallel Search; quotes are verbatim.

**Answer to the two open board questions.** "Market size: spend or Viran's revenue?" - use the spend. We have no source for Viran's own revenue, so any revenue number would be invented. "Monetary impact?" - two framings below: (a) public spend that is published only after the spec is fixed, (b) the follow-on value one supplier can see coming (Noodi).

## 1. Noodi / Research Hub follow-on tenders (Hilma)

Buyer: Tampere University Foundation / Tampereen korkeakoulusäätiö sr (Y 2844561-8). Method: all 155 notices of this buyer since 1 Jun 2025 (`noodi.py`), full eForms XML read for each (`noodi_scan.py`), kept if the notice text names Noodi or a "new laboratory facility" (`noodi_table.py`, `noodi_summary.py`; raw rows in `noodi_notices.json`). Hilma's own index shows no title or buyer name for English-only notices, so a title search misses 8 of the 13 packages; the buyer's business ID finds them.

| Call (date, id) | Award (date, id) | Title | CPV | Lots | Awarded EUR (award notice total) | Bids per lot |
|---|---|---|---|---|---|---|
| 2025-12-21 EF-37017 | 2026-11-12 EF-61695 | Noodin laboratoriokalusteiden hankinta (lab furniture) | 39180000 39112000 39121200 | 4 | 286,600 | 5, 3, 2, 3 |
| 2026-03-17 EF-43988 | 2026-05-11 EF-48712 | Laboratory washers (new lab space) | 38000000 39713100 | 2 | 147,000 | 1, 3 (SME count) |
| 2026-03-20 EF-44344 | none found | Noodi gas and condition monitoring | 45000000 45300000 45312000 50700000 | 2 | no award notice found | |
| 2026-04-22 EF-47032 | 2026-07-01 EF-52764 | Lab-scale cold storage for the new Noodi building | 38000000 42513000 | 2 | 323,300 (call states funding 351,000) | 1, 2 (SME count) |
| 2026-05-08 EF-48563 | none found | Noodi CCTV cameras | 32323500 | 1 | no award notice found | |
| 2026-06-01 EF-50452 | 2026-07-29 EF-53952 | Grinding and polishing machines | 38000000 | 1 | 53,300 | 2 (SME count) |
| 2026-06-07 EF-50950 | 2026-07-19 EF-53628 | Biosafety cabinets and glove boxes | 38000000 42514000 | 2 | 212,000 | 5, 2 (SME count) |
| 2026-06-16 EF-51789 | 2026-09-18 EF-57444 | Metallographic sample preparation | 38000000 | 4 | 179,000 | 3, 3, 4, 2 (SME count) |
| 2026-06-29 EF-52641 | 2026-09-27 EF-58008 | Shaking incubators and CO2 incubators | 38000000 33152000 33192350 | 3 | 130,000 | 0, 3, 1 (SME count) |
| 2026-07-08 EF-53315 | 2026-09-23 EF-57810 | Heating cabinets and chamber furnaces | 38000000 42300000 | 10 | 57,500 | 1, 3, 0, 6, 5, 4, 5, 5, 3, 0 (SME count) |
| 2026-08-26 EF-55655 | 2026-09-25 EF-58009 | Sterilizing and drying devices | 38000000 33191000 | 4 | 70,500 | 2, 3, 1, 3 (SME count) |
| 2026-09-28 EF-58041 | none found | Vibration isolation tables | 38000000 39180000 | 2 | no award notice found | |
| 2026-11-05 EF-61246 | none found | Freeze dryers and vacuum ovens | 38000000 42300000 | 3 | no award notice found | |

Totals: 13 packages, 40 lots, 9 packages awarded. **Awarded value: EUR 1,459,200** (sum of the nine award-notice totals). Four calls have no award notice yet (the cameras and gas monitoring calls are from March and May, so they may be awarded without a published notice). Packages are text-matched; a legacy notice (OLD-160081, "glove box ... into a new lab space", 2 Feb 2026) has no Noodi mention and is excluded.

Checks on the HANDOFF claims:

- **Lab furniture 286,600 vs 286,800: both are in the same notice.** The award notice header total is 286,600. The four lot awards sum to 286,800.59 (97,796.20 + 151,157.27 + 7,022.00 + 30,825.12). The header is about EUR 200 short of its own lots. Use "about EUR 0.29M".
- **"At least EUR 0.98M from 4 of 12 notices" mixes call budgets and awards.** It adds 351,000 (the funding stated in the cold-storage *call*: "Tiedekunnat ovat saaneet yliopiston hankintaohjelmasta hankintaan 351 000 euron rahoituksen, jonka puitteissa hankinta tehdään.") to three awards. The cold storage was awarded at 323,300. With all nine awards the figure is EUR 1.46M, so "at least EUR 0.98M" is safe but understated; the better line is "EUR 1.46M awarded so far".
- Bid counts: only the furniture notice reports total tenders (`tenders`). The other award notices report only SME tenders (eForms code `t-sme`), so their counts are a floor. Incubators lot 1 and two furnace lots drew no tender at all.
- Timing: the SRV release on 7 May 2024 gave the completion ("kesällä 2026"); the first follow-on call came 593 days later (21 Dec 2025) and the last award is dated 12 Nov 2026 (919 days). That gap is the early-access window for a supplier.

## 2. Fit-out tenders in Finland per year (Hilma, 2024 and 2025)

Method (`fi_pull.py`, `fi_construction_pull.py`, `fi_analyze.py`; output `fi_fitout_summary.txt/json`): every Hilma notice published in the year whose CPV list contains 39, 30, 32, 38, 33, 44 or 37 (7,469 notices; 4,936 after de-duplication). Rules:

- **call** = contract notice, not cancelled, not a corrigendum; one per procedure (earliest). **award** = contract award notice, not cancelled; one per procedure (latest). Prior-information notices and plans are not counted.
- **Group** = the first CPV code. "39 furniture" = any CPV 391* in the list, or main CPV 39 with a furniture word in the title; "39 other" = cleaning and hygiene products.
- **Value**: award = `noticeResultTotalAmount`; call = `estimatedValue`. A notice that is a framework agreement or DPS, or states a framework maximum, is shown as a **ceiling**, never added to contract value.
- **Outlier rule**: any stated value above EUR 50M or at or below zero is dropped from the sums (a single Finnish fit-out contract that size is a ceiling or a typo). Dropped in these CPVs: 14 notices (e.g. Hansel DPS "Toimitilakalusteet 2021-2025", EUR 240M; Hansel "Päiväkoti- ja koulukalusteet", EUR 85M; Tiera ICT, EUR 784M; listed in `fi_fitout_summary.json`).
- **Coverage**: only 27-28% of furniture calls state a value (25 of 91 in 2025), so call-side euros are a floor. 79-86% of furniture award notices state one (64 of 81 in 2025).
- **Building link, three tests.** (i) Title names a building type (school, daycare, hospital, library, new-build, renovation, campus...), generic "office furniture" category names removed; a hand check of 25 random hits found about 21 true building-bound titles (precision about 85%). (ii) Buyer published a building-type construction notice (CPV 45) in the previous 36 months, from 21,151 construction notices 2021-2025. (iii) Either. A looser test, "any CPV 45 notice by the buyer in 36 months", is true for about 90% of notices and does not discriminate, so it is not used.

**Furniture (CPV 39), the headline**

| | 2024 | 2025 |
|---|---|---|
| Award notices (stated value) | 65 (56) | 81 (64) |
| **Contract value stated in awards** | **EUR 15.5M** | **EUR 32.1M** |
| Framework / DPS ceilings in awards (not contract value) | EUR 59.2M | EUR 33.0M |
| Call notices (stated value) | 76 (21) | 91 (25) |
| Contract value stated in calls | EUR 5.4M | EUR 20.8M |
| Framework / DPS ceilings in calls | EUR 32.7M | EUR 8.8M |
| Award notices with building named in the title | 37% (24) | 38% (31) |
| Award notices with building named or building construction notice in prior 36 months | 60% (39) | 69% (56) |
| Contract value (incl. ceilings) of those named-or-linked awards | EUR 37.8M | EUR 58.7M |
| Contract value in awards with building named in the title | EUR 7.8M | EUR 8.4M |

**All seven fit-out CPVs, award notices (contract value, ceilings in brackets)**

| Group (main CPV) | 2024 notices | 2024 EUR M | 2025 notices | 2025 EUR M |
|---|---|---|---|---|
| 39 furniture | 65 | 15.5 (59.2) | 81 | 32.1 (33.0) |
| 39 other (cleaning etc.) | 63 | 35.5 (51.2) | 55 | 19.5 (55.8) |
| 30 office machinery, computers | 50 | 5.5 (73.9) | 50 | 52.4 (121.0) |
| 32 radio, TV, telecoms (AV) | 48 | 17.1 (44.6) | 47 | 17.4 (63.1) |
| 38 lab, optical, precision equipment | 117 | 51.5 (61.1) | 174 | 106.1 (17.9) |
| 33 medical equipment | 557 | 732.8 (307.1) | 534 | 635.8 (151.4) |
| 44 construction structures | 81 | 44.0 (46.3) | 79 | 42.2 (26.6) |
| 37 musical, sports, craft goods | 25 | 12.8 (7.9) | 24 | 4.3 (5.9) |
| Total excluding 33 (medical, mostly consumables, not fit-out) | 449 | 181.9 (344.2) | 510 | 273.9 (323.3) |
| Total all seven groups | 1,006 | 914.7 (651.3) | 1,044 | 909.7 (474.7) |

Calls (contract value stated, 2025): furniture EUR 20.8M; all groups excluding 33 EUR 157.0M, with 200 of 753 notices stating a value. Per-group call figures, building-link shares by group and the outlier list are in `fi_fitout_summary.txt`.

Reading it honestly: Hilma shows about EUR 32M of furniture contracts in 2025, about EUR 270M across the equipment groups excluding medical. These are only the notices that were published; much furniture is bought through frameworks and DPS call-offs that never appear as a separate notice. About 60-70% of furniture awards are tied to a building project by one of the two tests; only about 38% name the building in the title.

**EU cut (TED, CPV 39*, `ted_eu.py`, `ted_analyze.py`, `ted_summary.txt`).** Notices published in 2025: 17,094 contract notices and 12,813 contract award notices contain a CPV 39 code (2024: 14,970 and 11,157). Award notices with a stated EUR total: 5,885 notices, EUR 7.7B in 2025 (EUR 5.7B in 2024), after dropping 112 notices above EUR 50M (EUR 8.9B). Notices in other currencies (PLN, RON, CZK, BGN, SEK, NOK: about 40%) are excluded, so this is a floor. CPV 39 on TED also includes catering, cleaning and household goods, so it overstates furniture alone. Finland is 157 of the 12,813 award notices (1.2%).

## 3. Fact-check with sources

| Claim | Verdict | Exact quote, source, date |
|---|---|---|
| Finland public procurement about EUR 45B a year | **Dated; use about EUR 38B.** The 45B is on the advisory unit's page (undated) but the current figure is lower. | JHNY: "In Finland roughly 45 billion euros are yearly spent by the government, municipalities and congregations on the procurement of goods, services and public works." (https://www.publicprocurement.fi/, retrieved 28 Nov 2026, page undated). Newer: "Vuonna 2024 ... julkiset hankinnat ... olivat yhteensä 38,3 miljardia euroa" and "Vuonna 2022 hankintojen kokonaissumma oli vielä 45,4 miljardia euroa." (State Treasury, tutkihallintoa.fi, 4 Jul 2025, https://www.tutkihallintoa.fi/uutiset/hankintojen-kokonaisarvo-nousi-hieman-vuonna-2024). "The total value of public procurement in Finland amounts to approximately EUR 38 billion a year." (Ministry of Economic Affairs and Employment press release, 16 Jun 2026, https://tem.fi/en/-/new-public-procurement-act-enters-into-force-competition-in-public-procurement-to-increase). The drop is the 2023 move of health and social services to wellbeing counties. |
| EU about EUR 2.6T a year | **Confirmed** | European Commission: "Every year, over 250 000 public authorities in the EU spend around €2.6 trillion, or 15% of EU GDP, on services, works and supplies." (https://single-market-economy.ec.europa.eu/single-market/public-procurement_en, retrieved 28 Nov 2026). Repeated: "Public authorities in the EU spend around €2.6 trillion (15% of GDP) a year on public procurement." (Commission Q&A on the EU Public Procurement Act, 9 Sep 2026, https://ec.europa.eu/commission/presscorner/api/files/document/print/en/qanda_26_1819/QANDA_26_1819_EN.pdf). |
| 1% efficiency is about EUR 20B a year | **Quote is real, arithmetic is off.** | "Improving public procurement can yield big savings: even a 1% efficiency gain could save €20 billion per year." (same Commission page). 1% of EUR 2.6T is EUR 26B; the EUR 20B comes from an older EUR 2T base. Quote it as the Commission's figure ("the Commission says even 1% could save EUR 20 billion a year") or say "EUR 20-26 billion". |
| Fewer bids in the 10 years to 2021 | **Confirmed, with numbers** | European Court of Auditors, Special report 28/2023, 4 Dec 2023: "Over the 2011-2021 period, the single bidding rate across the EU single market increased significantly from 23.5 % (2011) to 41.8 % (2021) of all procedures. At the same time, the number of bidders per procedure almost halved, decreasing from an average of 5.7 bidders to 3.2 bidders per procedure" (para 36, http://www.eca.europa.eu/en/publications/SR-2023-28). Title: "Public procurement in the EU - Less competition for contracts awarded for works, goods and services in the 10 years up to 2021". |
| Finland has little competition too | Confirmed | "a maximum of two tenderers participate in 40 per cent of all public tendering processes." (TEM press release, 16 Jun 2026, link above). |

**More bidders lower prices: the evidence and its size.** All are associations in observational data, not experiments.

| Study | Effect | Exact quote and source |
|---|---|---|
| Finnish Competition and Consumer Authority, working paper, Finland 2017-2025 (published 25 Feb 2026) | 2+ bidders instead of 1: about 15% lower cost; one more bidder in a single-bid auction: about 9% | "having two or more bidders instead of one is associated with a 15% decrease in procurement costs. Having just one additional bidder in single-bid auctions could reduce costs by 9%." Also: "annual savings between 144 and 176 million euros if more bidders were attracted." The effect is weaker for products and services than for construction ("appears slightly weaker"), and flattens after about six bids. https://www.kkv.fi/uploads/sites/2/2026-01-working-papers-are-we-paying-too-much-the-cost-of-low-competition-in-public-procurement.pdf |
| Danish Competition and Consumer Authority, discussion paper, 2,000+ Danish tenders 2015-2022 (Oct 2024) | 2.5-3% lower per extra bid; 10-13% lower with four bids instead of one | "On average, the price is 2.5-3% lower for each additional bid received." "when there are two bids instead of one, the price is nearly 5% lower on average." https://kfst.dk/media/bmgjjy3w/the-impact-of-competition-for-public-contracts-on-public-finances.pdf |
| Matilla-Garcia and Vega, Applied Economics 2024, Spain 2012-2017 | 2.1% lower per extra participant | "the increase by one unit of the number of participants would on average lead to a 2.1% decrease in the procurement price." https://www.tandfonline.com/doi/full/10.1080/00036846.2024.2382934 |

Safe wording for the pitch: "Finland's own competition authority finds that one extra bidder on a single-bid tender is associated with about 9% lower cost." Furniture is a product category, where the Finnish paper reports a weaker link, so do not apply the 9% to furniture without saying so.

Context from the Viran dataset (HANDOFF): 36% of awarded lots with a bid count have a single bid (n=14,418). Noodi's lab-equipment lots (SME-counted) show 8 of 32 awarded lots with 0 or 1 reported bids (3 with none; mostly SME-only counts, so a floor).

## 4. Proposed pitch money line

**(a) Addressable spend.** "Finnish buyers published about EUR 32M of furniture contracts in 2025 (EUR 274M across lab, IT, AV and other fit-out equipment, excluding medical), and 60-70% of the furniture was tied to a specific building project (Hilma, 2025) - every euro of it tendered after the spec was already written."

*Optional macro frame, if a bigger number is wanted:* "Public buyers in Finland spend about EUR 38B a year (Ministry of Economic Affairs and Employment, Jun 2026), and Finland's competition authority links each extra bidder on a single-bid tender to about 9% lower cost (KKV, Feb 2026)." Do not multiply these together; the 9% is not measured on furniture.

**(b) Value to one supplier.** "At Noodi, Tampere University's new research hub, 13 follow-on tenders in 12 months (Dec 2025 - Nov 2026) have so far awarded EUR 1.46M across 32 lots, and the first call came 593 days after the builder said it would finish; a supplier who read that signal in May 2024 had a year and a half to prepare for EUR 1.46M of lab furniture and equipment (Hilma, notices 37017 to 61695; SRV release 7 May 2024)."

**Do not say:** "EUR 45B" without the date (use EUR 38B, 2024), "1% of EUR 2.6T is EUR 20B" (it is EUR 26B; quote the Commission as saying EUR 20B), "at least EUR 0.98M" (understated and mixes a budget with awards), or any Viran revenue figure (none sourced).

## Files

`hilma.py` (request and XML parsing helper), `noodi.py`, `noodi_scan.py`, `noodi_table.py`, `noodi_summary.py` (Noodi), `fi_pull.py`, `fi_construction_pull.py`, `fi_analyze.py` (Finland yearly), `ted_eu.py`, `ted_analyze.py` (EU cut). Outputs: `noodi_notices.json`, `noodi_table.md`, `fi_fitout_summary.json/.txt`, `ted_summary.txt`. Raw pulls are cached in the session scratchpad (paths in `hilma.py`); rerun the scripts in the order above with `HILMA_API_KEY` set.
