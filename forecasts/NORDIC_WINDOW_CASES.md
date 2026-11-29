# Sweden and Norway: when did the furniture call come? (worked cases, development, hand-read; not a test of the rule)

Made 29 Nov 2026 by `python -m forecasts.nordic_window_cases` (rule in its docstring, committed before the finder ran). Units: the 25
TED calls since 2024 by Swedish and Norwegian public buyers whose title names one building (11 SE, 14 NO); opening dates from the
evidence finder, counted only if the quote is found word for word on the page. Every case below was read by hand. Window v2, the rule
the Swedish and Norwegian forward lists use, is "the year before the building opens" (tested in Finland: 22 of 32).

## Counted by the rule: 12 cases
| Building | Country | First call | Opened / opens | Months before | Where | Hand read |
|---|---|---|---|---|---|---|
| Kyrkkläppens förskola (Boden) | SE | 27 Feb 2024 | Jan 2025 | 10.6 | inside | "Kyrkkläppens förskola öppnade i januari 2025 i helt nya lokaler" |
| Västerängskolan (Skurup) | SE | 12 Jan 2026 | 28 Aug 2026 | 7.5 | inside | inaugurated 28 Aug 2026 |
| Henriksdalskolan (Vellinge) | SE | 26 Sep 2024 | Nov 2025 | 13.6 | earlier | "Skolan tog i bruk i november 2025." |
| Hammerfest health centre | NO | 19 Jun 2024 | 14 Jan 2025 | 6.9 | inside | **uncertain**: the quote is about the new Hammerfest hospital; whether the municipal health centre is in it is not checked |
| Aursmoen barnehage og skole | NO | 26 Aug 2024 | 27 Jun 2025 | 10.0 | inside | handover date of the school building |
| Nye Stavanger universitetssjukehus | NO | 24 Dec 2024 | 16 Nov 2025 | 10.7 | inside | **uncertain**: the call is "Furniture 2"; an earlier furniture call before 2024 is likely |
| Nye Fillan skole (Hitra) | NO | 9 Apr 2025 | 23 Feb 2026 | 10.5 | inside | first school day in the new building |
| Lindesnes omsorgssenter og helsesenter | NO | 10 Apr 2025 | Dec 2027 | 32.2 | earlier | **uncertain**: the quote dates the health house; the care centre beside it may open earlier |
| Ny sikkerhetspsykiatri, Ila | NO | 30 Apr 2025 | 18 Oct 2026 | 17.6 | earlier | moved in 18 Oct 2026 |
| Vitensenteret, Kristiansand | NO | 19 Jun 2025 | 20 Jun 2026 | 12.02 | earlier (by one day) | opens to the public 20 Jun 2026 |
| Kvaløysletta ungdomsskole (Tromsø) | NO | 3 Nov 2025 | 17 Aug 2026 | 9.4 | inside | opened 17 Aug 2026 |
| Jevnaker ungdomsskole | NO | 21 Apr 2026 | Jan 2027 (planned) | 8.8 | inside | opening still ahead; date is a plan |

- **By the rule: 8 of 12 inside the year before opening, 4 earlier, none after.** Without the three uncertain cases: 6 of 9.
  Months are unrounded, as in the Finnish locked test; a first version rounded to one decimal, put Vitensenteret (366 days, 12.02 months)
  inside and said 9 of 12 (corrected 29 Nov after a red-team check).
- Finland's locked test gave 22 of 32 (69%); these cases point the same way. They are few, hand-picked by TED's title wording, and
  not pre-registered against the rule, so the Swedish and Norwegian forecasts stay labelled "Finland's rule, untested here".

## Not counted (quote not found word for word on the page), read anyway
Carlslundsskolan (call Jan 2024, opened autumn 2024, about 7 months), Campus Borlänge (Feb 2024, summer 2024), Tångvalla förskola
(Apr 2025, 9 Jan 2026), Tångvallaskolan (Jan 2026, 14 Aug 2026), Kronetorpsskolan (Mar 2026, 21 Aug 2026), Os skole (Feb 2024, handover
15 Aug 2024), Flisa barneskole (Nov 2024, school start 18 Aug 2025), Harstad health centre (Apr 2025, handover 1 Sep 2025), Finnsnes
barneskole (Jul 2025, handover 8 Jan 2026): all inside the year before by their own quotes. Haraldsvang (Aug 2024): the quote dates the
arena (Nov 2026), not the school. KTH library and Huddinge (year only) have no usable date.
