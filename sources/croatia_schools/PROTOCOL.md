# Croatia: does a school's furniture call follow its construction call, and when?

Written and committed **before** any timing or order was looked at. Seen so far (counts only, from `sources/grant_chain/calls.json.gz`):
Croatian TED calls print grant numbers of the form NPOO.C3.1.R1-I2.01[.V1|.V2].NNNN (recovery-plan school building programme);
about 99 project numbers, 853 calls; by main product code: 520 construction (45), 236 furniture (39), 72 engineering (71),
22 IT (30); dates Feb 2024 to Nov 2026. Nothing about which comes first, or how far apart.

## Why
This is the Finnish furniture question (construction → fit-out) in a second country, with one difference that makes it scale:
the link between the two tenders is the grant number printed on both, an exact match by code, where Finland needed building
names. It is the one cell of the earlier EU-wide test (`sources/grant_chain/`, not powered) that has enough projects.

## Units
- **Project:** the programme version (none, V1, V2) plus the four-digit number, read from the grant-identifier field of a
  Croatian call for tenders. Spelling variants (missing dot, hyphen) are folded together.
- **t0:** the project's first construction call (main product code 45*).
- **Furniture call:** a call of the same project with main product code 39*.

## Measures and pass lines (fixed now; one run)
1. **Power:** at least 30 projects have both a construction call and a furniture call.
2. **Order:** among those, the first furniture call comes after t0 in at least 80%.
3. **Window, split in half:** projects with an even number calibrate the window (10th to 90th percentile of days from t0 to the
   first furniture call, among projects where furniture came after t0). Projects with an odd number test it: at least 60% of
   their first furniture calls fall inside that window. (If the two halves behave alike, about 80% should.)
4. Reported without a pass line: median and middle half of the lag; share of projects with t0 at least 12 (18) months old
   that have published a furniture call within 12 (18) months.

## Forecasts (made after the run, scored later)
Projects with a construction call and no furniture call yet: expected furniture call between t0 + the window's start and
t0 + its end. Listed with buyer, t0 and the window; a forecast is right if a furniture call with that project number is
published inside it.

## Known limits (stated before the run)
- Lags are measured only on projects whose furniture call has already come; projects still waiting have longer lags, so the
  window leans early. Grant numbers on notices start in 2024, so no lag above about 33 months can be seen.
- One programme in one country. School furniture under the EU threshold is not on TED.
- A project can have several construction calls (re-tenders, lots); t0 is the first.
