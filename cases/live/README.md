# Live predictions (as of 2026-11-28)

Five public buildings under construction with a stated completion between 2027-05 and 2028-04 and **no furniture (CPV 39) call published yet** (checked on Hilma by the buyer's business ID, and in the Viran dataset). Each file `<slug>.json` holds project, buyer, evidence ids (`cases/evidence/ev_live_*.json`, quotes verbatim in `cases/sources/`), signals, window with arithmetic, traffic light, buying route (`cases/evidence/route_live_<slug>.json`) and supplier action.

Rules used: ST02 window = completion minus 0..9 months (still a hypothesis in the registry); light per `schema/supplier_profile.fi_furniture.yaml` (stage >= L3, window start 1..6 months away = green; ST09 caps the light at yellow for suppliers outside a buyer's framework). Today = 2026-11-28.

| Slug | Buyer | Window | Light today | Route | Pitch |
|---|---|---|---|---|---|
| `kokkola_halkokari` | Kokkolan kaupunki | 2027-07-30 to 2028-04-30 | yellow | OPEN | Kokkola is building a EUR 28M, 9,700 m2 school and daycare (Lujatalo, ready April 2028) and has not yet tendered a single chair: the furniture call should land between July 2027 and April 2028. |
| `pohde_l_talo` | Pohjois-Pohjanmaan hyvinvointialue (Pohde) | 2027-02-28 to 2027-11-30 | yellow | OPEN | OYS's EUR 10M child psychiatry and hospital-school building (NCC) opens autumn 2027; its furniture window opens 28 Feb 2027, and the twist is that Pohde may buy it through a framework, which is exactly the check the route step makes. |
| `pirha_psykiatria` | Pirkanmaan hyvinvointialue | 2027-06-30 to 2028-03-31 | yellow | OPEN | Tampere University Hospital's child psychiatry building topped out in September; services start early 2028 and Pirkanmaa has not tendered the furniture: window opens June 2027, our light turns green on 30 December. |
| `kampin_thk` | Helsingin kaupunki | 2026-08-31 to 2027-05-31 | yellow | FRAMEWORK | Helsinki's EUR-scale Kamppi health centre (8 floors, 122,000 residents, YIT) opens in spring 2027, the gym equipment is already tendered, and furniture is the missing piece: here the route step says 'framework', so the play is partnering with a holder, not waiting for a call. |
| `ii_valtari` | Iin kunta | 2026-11-30 to 2027-08-31 | yellow | FRAMEWORK | Ii's new 450-pupil school (Skanska) is ready for the autumn 2027 term and its furniture window opens this Monday, but the municipality sits in a Monetra framework: the live demo shows 'who can bid' rather than 'when'. |

## One line each

- **kokkola_halkokari**: Kokkola is building a EUR 28M, 9,700 m2 school and daycare (Lujatalo, ready April 2028) and has not yet tendered a single chair: the furniture call should land between July 2027 and April 2028.
- **pohde_l_talo**: OYS's EUR 10M child psychiatry and hospital-school building (NCC) opens autumn 2027; its furniture window opens 28 Feb 2027, and the twist is that Pohde may buy it through a framework, which is exactly the check the route step makes.
- **pirha_psykiatria**: Tampere University Hospital's child psychiatry building topped out in September; services start early 2028 and Pirkanmaa has not tendered the furniture: window opens June 2027, our light turns green on 30 December.
- **kampin_thk**: Helsinki's EUR-scale Kamppi health centre (8 floors, 122,000 residents, YIT) opens in spring 2027, the gym equipment is already tendered, and furniture is the missing piece: here the route step says 'framework', so the play is partnering with a holder, not waiting for a call.
- **ii_valtari**: Ii's new 450-pupil school (Skanska) is ready for the autumn 2027 term and its furniture window opens this Monday, but the municipality sits in a Monetra framework: the live demo shows 'who can bid' rather than 'when'.

## Caveats

- None of these is scored. Windows follow the frozen registry rule; ST02 is a hypothesis, so these are `live`, not `test`.
- Pohde: `buying_route.py` returned OPEN but missed that Monetra Oulu's furniture framework names the buyer (hyphenated first word defeats the joint search). Verdict corrected by hand in `pohde_l_talo.json`; the saved route file is the tool's raw output.
- Kampin and Ii windows are already open or open in 2 days; `verify.py triage_light` would call a past `expected_call` red. We use the pipeline-demo convention (open window = act now).
- Season/term anchors (autumn -> 30 Nov, early 2028 -> 31 Mar, spring -> 31 May, autumn term -> 31 Aug) are our conventions, not source statements.
- Tays (Pirha) rests on a news site quoting a local paper; Ii's page has no date in the text (Wayback snapshot 2026-07-16 used).
