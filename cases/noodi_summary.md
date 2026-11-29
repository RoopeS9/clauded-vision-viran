# Noodi: dated timeline (lead case)

> Updated 29 Nov 2026: this file predates the promotion of window v2 (the year before opening) into the registry; windows and lights here use the superseded −17..−8 window. With window v2 Noodi's window is 31 Aug 2025 – 31 Aug 2026, the call (21 Dec 2025) is still inside, and green starts 28 Feb 2025, 296 days before the call (447 here is retired). Current: `forecasts/FORECASTS.md` and `NIGHT_RESULTS.md`.


Project: Noodi (SRV working title "Research Hub"), Tampere University, Hervanta campus. Buyer: Tampereen korkeakoulusäätiö sr.
Case file: `cases/noodi_research_hub.json` (split `worked_example`, passes `verify.py` incl. the dataset cross-check).
Predictions are made as of **7 May 2024**. Windows come from the frozen registry: ST02 and ST01 (construction + 13..29 months). ST02 has two rules here: for furniture (CPV 39) at a Finnish buyer the round-2 window, completion minus 17..8 months; for lab equipment (CPV 38) the default, completion minus 0..9 months, because the Finnish window was fitted on furniture calls only. Nothing after 7 May 2024 is used to make them.

| Date | What happened | Verbatim quote | Source |
|---|---|---|---|
| 7 May 2024 | SRV announces the contract and the planned completion. **Prediction made.** ST02 windows: lab furniture 31 Mar 2025 to 31 Dec 2025 (Finnish window); lab equipment 30 Nov 2025 to 31 Aug 2026 (default window) | "Uudisosan rakennustyöt aloitetaan syksyllä 2024 ja Research Hub valmistuu kesällä 2026." | [SRV investor release](https://www.srv.fi/srv-yrityksena/ajankohtaista/sijoittajauutinen/srv-toteuttaa-research-hubin-tampereen-sahkotalon-yhteyteen-ja-peruskorjaa-vanhan-rakennuksen-4814210) |
| 7 May 2024 | Same day, the university says the new wing is for laboratory work (this is the supplier-type signal) | "Tekniikan ja luonnontieteiden tiedekunta on pääkäyttäjänä tulevan laboratorioympäristöihin keskittyvän uudisosan tiloissa." | [Tampere University news](https://www.tuni.fi/fi/tau/ajankohtaista/tampereen-yliopiston-hervannan-kampukselle-rakennetaan-uusi-kokeellisen) |
| 30 Sep 2024 | Light turns **green** for a furniture supplier (Finnish window opens 31 Mar 2025, which is 6.0 months away; computed by the triage rule, not placed by hand). 447 days (about 15 months) before the call (corrected 29 Nov: was "18 months") | (rule output, see `triage` in the case file) | `cases/noodi_research_hub.json` |
| 21 Dec 2025 | **Lab-furniture call published**, 4 lots. **593 days** after the prediction, inside the furniture window (10 days before it closes; Noodi was one of the points the Finnish window was fitted on) | "Hankinnassa on neljä (4) osa-aluetta:" and "Kalusteiden toimituksen aikataulu on vuoden 2026 toukokuun lopulla kohteen valmistumisen yhteydessä." | [Hilma notice 37017 (2025-037017)](https://www.hankintailmoitukset.fi/fi/public/procedure/24827/enotice/37017/) |
| 2 Feb 2026 | Bids due: 43 calendar days after publication (42 full days, deadline 10:00 UTC) | "TenderSubmissionDeadlinePeriod/EndDate: 2026-02-02+00:00" | same notice |
| 17 Mar 2026 | First lab-equipment tender (washers). 679 days after the prediction, inside the lab-equipment window | "Laitteet tulevat kahteen eri sijaintiin ja käyttötarkoitukseen uudessa Noodi-laboratoriotilassa (uudessa rakennuksessa, Hervannan kampus)." | [Hilma 43988](https://www.hankintailmoitukset.fi/fi/public/procedure/29325/enotice/43988/) |
| 22 Apr 2026 | Cold-storage tender | "hankkii laboratoriotason kylmälaitteita uuteen Noodi-rakennukseen Hervannan kampukselle" | [Hilma 47032](https://www.hankintailmoitukset.fi/fi/public/procedure/31374/enotice/47032/) |
| 11 May 2026 | Furniture contracts concluded (the award notice is published only on 12 Nov) | "SettledContract/IssueDate: 2026-05-11+03:00" | [Hilma 61695](https://www.hankintailmoitukset.fi/fi/public/procedure/24827/enotice/61695/) |
| 17 May 2026 | Biosafety cabinets and glove boxes | "Devices are going to be located in brand new laboratory facility called 'Noodi' (new building at Hervanta campus, Tampere)." | [Hilma 49199](https://www.hankintailmoitukset.fi/fi/public/procedure/32751/enotice/49199/) |
| 1 Jun 2026 | Grinding and polishing machines | "Devices will be in use in new laboratory facility (Noodi) at Hervanta campus, Tampere." | [Hilma 50452](https://www.hankintailmoitukset.fi/fi/public/procedure/33554/enotice/50452/) |
| 29 Jun 2026 | Incubators, under an urgency procedure | "must be acquired as quickly as possible for Noodi, the new centre for experimental research to be completed on the Hervanta campus in late summer 2026" | [Hilma 52641](https://www.hankintailmoitukset.fi/fi/public/procedure/34817/enotice/52641/) |
| 8 Jul 2026 | Heating cabinets and chamber furnaces | "Equipment is going to be located in brand new laboratory facility called 'Noodi' (new building at Hervanta campus, Tampere)." | [Hilma 53315](https://www.hankintailmoitukset.fi/fi/public/procedure/35190/enotice/53315/) |
| 8 Aug 2026 | Sterilizing and drying devices | same sentence | [Hilma 54453](https://www.hankintailmoitukset.fi/fi/public/procedure/35760/enotice/54453/) |
| Aug 2026 | Building handed over (end of the ST02 window: 31 Aug) | "Uudisrakennuksen rakennustyöt käynnistyivät vuoden 2025 alussa, ja tilat luovutettiin Tampereen yliopiston käyttöön elokuussa 2026." | [Tampere University news, 10 Sep 2026](https://www.tuni.fi/fi/tau/ajankohtaista/tampereen-yliopiston-uusi-tutkimusrakennus-noodi-valmistui-hervannan-kampukselle) |
| 28 Sep 2026 | Vibration isolation tables. **After the window** (28 days) | same sentence | [Hilma 58041](https://www.hankintailmoitukset.fi/fi/public/procedure/37784/enotice/58041/) |
| 19 Oct 2026 | Freeze dryers and vacuum ovens. **After the window** (49 days; also outside the ST01 window) | same sentence | [Hilma 59741](https://www.hankintailmoitukset.fi/fi/public/procedure/38853/enotice/59741/) |
| 12 Nov 2026 | Furniture award notice: bids per lot 5 / 3 / 2 / 3 | "LOT-0001: tenders received 5" ... "LOT-0004: tenders received 3" | [Hilma 61695](https://www.hankintailmoitukset.fi/fi/public/procedure/24827/enotice/61695/) |

## Score (honest)

- Lab furniture (CPV 39): **hit**, 593 days of lead, inside the Finnish ST02 window (31 Mar to 31 Dec 2025, a training point, so not independent proof) and inside ST01 (16 months wide).
- Lab equipment (CPV 38), nine tenders whose notice names Noodi: **7 inside the ST02 default window (0..9 months), 2 after it**. First one 679 days after the prediction. ST01 window: 8 inside, 1 after (19 Oct).
- Not scored: a tenth tender, "Metallographic sample preparation devices (for new laboratory facility)", 16 Jun 2026, Hilma 51789. Its text never says Noodi; it is a sibling of the grinding tender (TAU/2837B next to 2837A) and shares its wording. Excluded because the link is inferred.
- Not a lab-equipment prediction, so not scored: Noodi-named CCTV (8 May 2026) and gas and condition monitoring (20 Mar 2026) tenders.

## Numbers checked against the notices

- 7 May 2024 to 21 Dec 2025 = **593 days**. Confirmed.
- Furniture bid window: published 21 Dec 2025, due 2 Feb 2026 = **43 calendar days** (42 full days at the 10:00 UTC deadline). HANDOFF's "42" is right only as full days; say "six weeks".
- Bids per lot **5 / 3 / 2 / 3**. Confirmed in the award notice.
- Furniture value: the award notice header says **EUR 286,600**; its four winning tenders sum to **EUR 286,800.59** (97,796.20 + 151,157.27 + 7,022.00 + 30,825.12). Both HANDOFF figures come from the same notice. In the pitch use "about EUR 0.29M".
- Follow-on value in HANDOFF (EUR 0.98M = 286,600 + 351,000 + 212,000 + 130,000) mixes in cold storage at its **call estimate** 351,000; the award is 323,300. On awarded values the same four sum to **951,900**. Summing every award notice for the Noodi-named tenders (washers 147,000, cold storage 323,300, biosafety 212,000, grinding 53,300, incubators 130,000, heating 57,500, sterilizing 70,500, plus furniture 286,600) gives about **EUR 1.28M**; vibration tables and freeze dryers are not yet awarded.

## Caveats

- The name "Noodi" did not exist on 7 May 2024 (SRV called it "Research Hub"). The tender match used the later name; a live system would match on buyer, CPV and "Hervanta".
- ST02 is still a hypothesis in the registry. That is why this case is a `worked_example` and never counts in a score.
- Hits are not yet confirmed by a person (`verified_by_human: false`).
- Notice 37017 is not in the Viran dataset sample; the verifier checks it against the saved Hilma API snapshot and prints a warning.
