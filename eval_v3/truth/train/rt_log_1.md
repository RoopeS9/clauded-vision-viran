# rt log, slice 1 (12 train buildings)

Run 2026-11-29 night. `opened` is true only where I read the Hilma record text through the API myself; all decision and minutes quotes are search-engine extracts (opened:false). Hilma was queried by owner ID through `eval_v3/pipeline.buyer_notices` (CPV 39 notices, title scan); web via Parallel Search.

| Building | Label | Confidence | Value EUR | Key evidence | Sources tried |
|---|---|---|---|---|---|
| Helsinki Päiväkoti Tunturi | FRAMEWORK_CALL_OFF | high | 135000 | paatokset.hel.fi HEL 2024-007764 §12, 19.9.2024: "sisäisenä kevennettynä kilpailutuksena: H066-20/HEL 2020-012513 ... ja/tai H029-21/HEL 2021-005362" [extract] | Hilma by owner, paatokset.hel.fi |
| Helsinki Drumsö lågstadieskola | FRAMEWORK_CALL_OFF | high | 362000 | HEL 2026-000527 §29, 10.4.2026, framework HEL 2025-010537 + H018-24 [extract] | Hilma, paatokset.hel.fi |
| Helsinki Stadin ammattiopisto (Roihupelto) | FRAMEWORK_CALL_OFF | high | 2279000 | HEL 2025-002171, lautakunta §207 27.5.2025, appeal rejected §281 [extract]; built as Lujatalo life-cycle project, furniture bought separately | Hilma, paatokset.hel.fi |
| Tampere Kissanmaan koulu | FRAMEWORK_CALL_OFF | high | 370400 | Perusopetusjohtaja §103, 3.10.2025: mini-competition under Tuomi Logistiikka framework (Hilma EF-18163) [extract] | Hilma by owner/user (none), tampere.cloudnc.fi |
| Mikkeli Ristiinan päiväkoti | OPEN | high | n/a | Hilma OLD-134719, 18.8.2023, open procedure, building-specific irtokalustehankinta [opened] | Hilma |
| Merijärvi Koivupuhdon koulu | OPEN | high | 125000 | Hilma EF-45389 / EF-54328, open procedure, award 7.8.2026 [opened]. Building actually completes 1.4.2027 (unit date wrong) | Hilma |
| Vantaa Kelokuusen päiväkoti | UNKNOWN | route unknown | n/a | opened Jan 2024; no building notice; inferred_label FRAMEWORK_CALL_OFF (Vantaa 2020 framework, est. 12 MEUR), unconfirmed | Hilma, web |
| Kempele Ketolanperän moduulikoulu | UNKNOWN | route unknown | 100000 | tilinpäätös 2024: "Määrärahalla hankittiin Ketolanperän moduulikoulun ensikertainen kalustaminen" (separate from KVR) | Hilma (none), CloudNC extracts |
| Isonkyrö hoivaosasto | UNKNOWN | n/a | n/a | built by municipality, leased to wellbeing county; no furniture evidence | Hilma (none), tilinpäätös |
| Riihimäki Jukolan koulu | UNKNOWN | n/a | n/a | construction notice was shelter plus heating renovation of an old building; likely no furnishing | Hilma (none), web |
| Vantaa Kivimäen koulu | NOT_YET | high | n/a | renovation just started autumn 2025; school in swing space 2026-27 [extract] | Hilma, web |
| Parainen pelastusasema | NOT_YET | high | n/a | piling began June 2026, street works until spring 2027 [extract]; unit date wrong | Hilma, web |

## Notes
- Best source: paatokset.hel.fi (Helsinki decisions name the framework and total in the decision text) and Tampere's CloudNC minutes (Tuomi Logistiikka mini-competitions, per school). Both surface through plain "<building> irtokalusteet" web search.
- Helsinki and Tampere furniture is not in Hilma per building: only the frameworks are, so Hilma by owner alone would have given UNKNOWN or the wrong route.
- Unit completion dates are wrong for Merijärvi (2027), Kivimäki, Parainen, so those buildings are not yet furnished in the intended sense.
