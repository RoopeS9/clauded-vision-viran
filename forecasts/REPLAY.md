# If the system had run a year ago: the forward recipe replayed as of 30 Nov 2025

Rules in `forecasts/replay.py` (committed `22e9726` before building and scoring; one run). As of 30 Nov 2025, from Hilma construction
notices published by then; opening dates **from the notices only** (the evidence finder cannot be limited to pages published by then);
window = the registry's window v2 (the year before opening); door = the frozen v3 route as of that date; 42 buildings left out because
window v2 was fitted on them. Scored against Hilma notices published 1 Dec 2025 to 28 Nov 2026.

## Result (pre-registered)
| | All 83 forecasts | 59 whose window had opened by 28 Nov 2026 |
|---|---|---|
| Right (named furniture call inside the window) | 1 | 1 |
| Early (before the window) | 5 | 2 |
| Late | 0 | 0 |
| Miss (window over, no named call, door not a club) | 17 | 17 |
| Unscorable: club order (window over, door is a club) | 4 | 4 |
| Unscorable: no name token | 10 | 8 |
| Still open (window not over) | 46 | 27 |

**In one sentence:** if the system had run a year ago with notice dates alone, 59 of its 83 forecasts would have had their window
open by now; 1 was right, 2 came early, 17 saw no named furniture call at all, 12 could not be scored, and 27 are still open.

## Read by hand (post hoc; the table above is unchanged)
- **The 3 real matches:** Kaunisnurmi daycare (call 27 Aug 2026, inside: right); Koivupuhto school (2 Apr 2026, 16 months before its
  stated opening: early); Lintuviita school (7 Dec 2025, about 22 months before: early). The other 3 "early" matches are wrong buildings
  or unclear: Toijala (a different school), Hyllykallio (the call names "Päiväkoti Helmi"), Rudolf Steiner (a city-wide call).
- **Most misses are buildings that published no named furniture call at all**, before or after the replay date (only 3 forecasts had one
  before it): club orders, furniture inside the building contract, or small direct purchases. This is the same "no public trace" the
  exam found (21 of 25 buildings).
- **Some misses are wrong opening dates from the notices.** At least 3 "missed" buildings open later than their notice said: Kivimäki
  school (verified opening Jan 2027), Kalevanniemi campus (Dec 2026), Kauhajoki upper secondary (Sep 2027); their windows are not over.
  This is why the live forward list asks the evidence finder for a stated opening date and checks the quote (43 of 50 right by hand),
  instead of using the notice's contract period.
- **What this does and doesn't say:** it is a fair test of the cheapest variant (notice dates, no finder, name-matched public calls).
  It says that variant rarely gets confirmed by a public call, mostly because the call is never published under the building's name. It
  does not test the window on buildings whose purchase is visible: on those, the locked test gave 22 of 32 (`eval_v3/WINDOW_V2.md`).
