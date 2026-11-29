# Live predictions (as of 2026-11-28)

> Updated 29 Nov 2026: this file predates the promotion of window v2 (the year before opening) into the registry; windows and lights here use the superseded −17..−8 window. Current: `forecasts/FORECASTS.md` and `NIGHT_RESULTS.md`.


Five public buildings under construction with a stated completion between 2027-05 and 2028-04 and **no furniture (CPV 39) call published yet** (checked on Hilma by the buyer's business ID, and in the Viran dataset). Each file `<slug>.json` holds project, buyer, evidence ids (`cases/evidence/ev_live_*.json`, quotes verbatim in `cases/sources/`), signals, window with arithmetic, traffic light, buying route (`cases/evidence/route_live_<slug>.json`) and supplier action.

Rules used: **ST02 Finnish window = completion minus 17 .. minus 8 months** (registry `ST02.lag.by_country.FI`, frozen in `45c5385` before round 2; fitted on round 1 + Noodi + Ikaalinen; held-out round 2 timing 3/4, see `cases/heldout/RESULTS.md`). ST02 is still a hypothesis; the old default 0..9 months (round 1: 1/17, failed) stays only for non-Finnish buyers. Light per `schema/supplier_profile.fi_furniture.yaml` and `verify.triage_light`: stage >= L3 and window start <= 6 months away = green, and green stays while the window is open; window closed = red; ST09 caps the light at yellow for suppliers outside a buyer's framework. Today = 2026-11-28.

## Before and after

Before = the old 0..9 month window and its light; after = the Finnish window.

| Slug | Completion anchor | Window before | Light before | Window now | Timing light | Route | Light now |
|---|---|---|---|---|---|---|---|
| `kokkola_halkokari` | 2028-04-30 | 2027-07-30 to 2028-04-30 | yellow | 2026-11-30 to 2027-08-30 | green | DPS (route v2; was OPEN) | **green**: join the DPS |
| `pirha_psykiatria` | 2028-03-31 | 2027-06-30 to 2028-03-31 | yellow | 2026-10-31 to 2027-07-31 | green | OPEN | **green** |
| `pohde_l_talo` | 2027-11-30 | 2027-02-28 to 2027-11-30 | yellow | 2026-06-30 to 2027-03-30 | green | FRAMEWORK likely (manual) | yellow (ST09 cap) |
| `ii_valtari` | 2027-08-31 | 2026-11-30 to 2027-08-31 | yellow | 2026-03-31 to 2026-12-31 | green | FRAMEWORK | yellow (ST09 cap) |
| `kampin_thk` | 2027-05-31 | 2026-08-31 to 2027-05-31 | yellow | 2025-12-31 to 2026-09-30 | red | FRAMEWORK | **red** (window closed) |

## Arithmetic (today 2026-11-28, runway 6 months)

- **kokkola_halkokari**: 2028-04-30 - 17 mo = 2026-11-30; - 8 mo = 2027-08-30. Opens in 2 days (0.07 months <= 6), stage L4 >= L3 -> green. Route OPEN, no cap. **Route update 29 Nov:** route v2 says DPS (Kokkola's last furniture purchase, 2023, went through Hansel's Toimitilakalusteet DPS); the light stays green because a DPS can be joined at any time, and the action is to join it. Caveat: that was an office-furniture DPS; Hansel's school furniture sits in a separate procurement being prepared (Päiväkoti- ja koulukalusteet 2027).
- **pirha_psykiatria**: 2028-03-31 - 17 = 2026-10-31; - 8 = 2027-07-31. Open since 28 days, 245 days left -> green. Route OPEN (thin history, confirm with the buyer).
- **pohde_l_talo**: 2027-11-30 - 17 = 2026-06-30; - 8 = 2027-03-30. Open since 151 days, 122 left -> timing green; route is FRAMEWORK likely (Monetra Oulu names Pohde), ST09 caps an outsider at yellow. Green for a holder.
- **ii_valtari**: 2027-08-31 - 17 = 2026-03-31; - 8 = 2026-12-31. Open since 242 days, 33 left -> timing green; Monetra framework names Ii, ST09 cap -> yellow. Green for a holder; the window closes in 33 days.
- **kampin_thk**: 2027-05-31 - 17 = 2025-12-31; - 8 = 2026-09-30. Window closed 59 days ago and no named furniture call is visible -> red (check Hilma: a framework call-off or a late call). This is the honest result of the rule, and it is a test of it: if the call turns up inside Helsinki's frameworks it will be invisible, as in 18 of 29 held-out buildings.

**Green now (as of 2026-11-28): Kokkola Halkokari and Pirha psychiatry.** Halkokari's route is DPS since 29 Nov (route v2), so its green means: join the DPS now. Pohde and Ii are green on timing but yellow for an outsider (framework); Kampin is red.

## One line each

- **kokkola_halkokari**: Kokkola is building a EUR 28M, 9,700 m2 school and daycare (Lujatalo, ready April 2028) and has not yet tendered a single chair: the furniture purchase should come between 30 November 2026 and 30 August 2027, and because Kokkola has bought furniture through Hansel's DPS before, the move today is to join the school-furniture DPS.
- **pirha_psykiatria**: Tampere University Hospital's child psychiatry building topped out in September; services start early 2028 and Pirkanmaa has not tendered the furniture: on the Finnish window the call is due between 31 October 2026 and 31 July 2027, so the light is green today (route OPEN, thin history).
- **pohde_l_talo**: OYS's EUR 10M child psychiatry and hospital-school building (NCC) opens autumn 2027; its furniture window opened 30 June 2026 and closes 30 March 2027, and the twist is that Pohde may buy it through a framework, which is exactly the check the route step makes.
- **ii_valtari**: Ii's new 450-pupil school (Skanska) is ready for the autumn 2027 term and its furniture window has been open since 31 March 2026 and closes on 31 December, but the municipality sits in a Monetra framework: the live demo shows 'who can bid' rather than 'when'.
- **kampin_thk**: Helsinki's EUR-scale Kamppi health centre (8 floors, 122,000 residents, YIT) opens in spring 2027 and the gym equipment is already tendered; the Finnish window for its furniture closed on 30 September 2026 with no named call, so the light is red and the route step says 'framework': the play is partnering with a holder, not waiting for a call.

## Caveats

- None of these is scored. The Finnish window is a hypothesis (round 2: 3/4 dated calls inside, n tiny; promote at >= 20 visible dated calls). These are `live`, not `test`.
- Five buildings, all window starts earlier than the old rule gave: the move from 0..9 to 8..17 months pulls every window about 8 to 17 months forward, so some are already open or closed. That is what the Finnish data says (calls come about a year before completion), not a tuning to make lights green.
- Pohde: `buying_route.py` returned OPEN but missed that Monetra Oulu's furniture framework names the buyer (hyphenated first word defeats the joint search). Verdict corrected by hand in `pohde_l_talo.json`; the saved route file is the tool's raw output.
- Season/term anchors (autumn -> 30 Nov, early 2028 -> 31 Mar, spring -> 31 May, autumn term -> 31 Aug) are our conventions, not source statements; a one-month shift moves the window by a month.
- Tays (Pirha) rests on a news site quoting a local paper; Ii's page has no date in the text (Wayback snapshot 2026-07-16 used).
