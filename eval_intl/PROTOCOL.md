# eval_intl: do new hospitals and labs announce their equipment calls? An international, TED-based test

Draft committed **before any exam-country outcome is fetched**. Lessons from the furniture night (`eval_v3/RESULTS.md`) are built in;
each is marked **[L1]…[L6]**.

## Question
When a European public buyer awards the construction contract for a hospital (or a laboratory / university research building), do
its **equipment calls for that building** (medical equipment, CPV 331*; lab equipment, CPV 38*) follow in a predictable window after
the construction award, and can a window learned in some countries predict the calls in other countries?

## Why this industry and this source
- **[L1] The answer must be visible.** Furniture is often bought through unpublished framework call-offs, so 24 of 25 exam buildings
  had no findable route. Hospital and lab equipment is expensive and mostly bought by open calls above EU thresholds, which must be
  published in **TED**; the calls often name the new building (Noodi's lab equipment: 9 tenders named it). Truth comes from TED
  notices automatically, with a hand-checked sample for label precision.
- **[L2] International.** TED covers every EU/EEA country with one format and one API (`api.ted.europa.eu/v3/notices/search`,
  anonymous), so the test can hold out **whole countries**.

## Units
- **Anchor:** a TED **contract award notice** whose main CPV is a hospital / health building (CPV 45215100, 45215140, 45215000-family,
  45215200 social-health) or a laboratory / research / university building (45214600-family, 45214400-family), published
  **2016-01-01 .. 2021-12-31** (so at least five years of follow-up exist), buyer in an EU/EEA country. One unit per buyer and
  building (distinct project name), the earliest award.
- **Completion:** award date + contract duration from the notice XML when stated; otherwise unknown (then only the award anchor is used).
- **Outcome (truth):** the same buyer's (normalised name + country; national ID when TED has it) **contract notices** for medical
  equipment (CPV 331*, excluding 3314* consumables) or lab equipment (CPV 38*, excluding 381*/382* navigation and geology), published
  from 12 months before to 72 months after the anchor. A call is **named** if its title or description shares a distinctive token
  with the anchor's project (building or place name, not generic words); named calls are the primary truth, all buyer calls secondary.

## Split [L3]
- **By country:** a country is **exam** iff `int(sha1(ISO3), 16) % 3 == 0` → AUT, BEL, BGR, CZE, HUN, MLT, POL, SVK, ESP. All other
  EU/EEA countries are **practice** (Finland included, the only country we studied before).
- No forced-train buyers are needed: no exam-country buyer was ever studied. (The furniture exam was hollowed out by forcing every
  well-documented buyer into practice.)
- Inside practice, a temporal check (anchors 2016–2018 vs 2019–2021) is used for development only.

## Power check before the freeze [L4]
On practice countries only: the share of anchors with ≥ 1 named equipment call and the number of named calls. Expected exam n =
exam anchors × practice rate. **The exam runs only if expected named calls ≥ 30**; otherwise widen the anchor period or CPV list
(allowed: no exam outcome has been fetched). The builder fetches outcomes **only for practice countries** until the freeze commit.

## Predictor (developed on practice, frozen before the exam) [L5]
A window W = [anchor + a, anchor + b] months (and, where completion is known, [completion − c, completion + d]) set from the practice
lag distribution (p10–p90 of named calls' lags), plus a **placebo**: the same window shifted by ±24 months on the same units [L6].

## Metrics (exam, reported with n and Wilson intervals, failures kept)
1. Share of named exam calls inside W, against the placebo share.
2. Share of exam anchors with ≥ 1 named call inside W, against placebo.
3. The same for buyer-level (unnamed) calls, secondary.
4. Per exam country, so one country can't carry the result.
**Pass criteria (fixed now):** (1) share inside W ≥ 0.5 and ≥ 1.5 × placebo; (2) holds in at least half of the exam countries with
≥ 5 named calls. Results reported whatever they show. One exam run; if anything changes after it, both results are reported.

## Files
`eval_intl/ted.py` (TED client with disk cache and retry), `build.py` (anchors, outcomes for practice only, power check),
`calibrate.py`, `run_exam.py` (refuses to run without the freeze commit or twice), `RESULTS.md`.
