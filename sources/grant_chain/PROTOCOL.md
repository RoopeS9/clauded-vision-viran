# The grant number as a building's ID: does the fit-out call follow the construction call?

Written and committed **before** any data for this test is fetched. Known so far: 37,130 TED calls for tenders carry a grant
identifier (count only).

## Why
The international hospital and lab test (`eval_intl/`) could not run: old notices do not say which building a call is for, and
name matching was right 5 times in 30. EU-funded projects print their grant identifier on every tender they publish (eForms
BT-5010). If the same identifier sits on a project's construction call and on its later furniture or equipment calls, the chain
"construction → fit-out" can be followed by an exact match, in any EU country, with no names.

## Data
Every TED call for tenders (notice type cn-standard) with a grant identifier, all countries, from 1 Jan 2024 (the eForms era)
to 28 Nov 2026. Fields: publication number and date, buyer country, buyer name, main product code, grant identifier.

## Units
- **Identifier:** each ID-like token in the grant-identifier field: letters/digits joined by `-`, `.`, `/` or `_`, at least 8
  characters, at least 4 digits, upper-cased. Free text without such a token is ignored.
- **Project:** an identifier within one buyer country. Identifiers used by **more than 3 distinct buyers** are programme numbers,
  not projects, and are dropped.
- **Anchor t0:** the project's first construction call (main product code 45*). Only projects with t0 from 1 Jan 2025 to
  28 Nov 2025 are scored, so that a full year is observable on both sides of t0.
- **Fit-out call:** a call with the same project identifier and a main product code in division 39 (furniture), 30 or 32
  (IT, AV, telecom), 33 (medical), 38 (lab), 37 (sports, music, play).

## Measures
1. Projects with at least one fit-out call in the year **after** t0, and in the year **before** t0. The year before is the
   placebo: if fit-out calls merely cluster around a project at random, both sides are equal.
2. Days from t0 to the first fit-out call after it: median and middle half, overall and per product division.
3. The after : before comparison per country.

## Pass lines (fixed now)
- Power: at least 30 scored projects have a fit-out call on either side.
- Order: projects with a fit-out call after t0 are at least **twice** those with one before.
- Breadth: the after side is larger in at least half of the countries that have 5 or more such projects.
One run. Reported whatever it shows; anything changed afterwards is reported next to the first result.

## Known limits (stated before the run)
- Only one year after t0 is visible. In Finland furniture came a median of about 22 months after the first construction notice,
  so many fit-out calls are still in the future: the share of projects with a fit-out call is a floor, and lags are cut at 365 days.
- Only EU-funded projects whose buyers fill in the identifier the same way on each call.
- Purchases under the EU threshold are not on TED.
