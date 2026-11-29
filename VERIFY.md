# Verifier

`verify.py` checks that every case file follows our rules, so each claim in the demo can be traced and nothing from the future leaks into a score.

```bash
pip install -r requirements.txt
python verify.py                                   # schema/examples/*.json and cases/*.json
python verify.py --dataset ../Data/win-before-the-tender-drops/data/notices.parquet
python -m pytest -q tests                          # 57 tests: one broken rule each
```

Exit code is 1 if any check fails.

## Checks

| Code | Rule | FAIL when |
|---|---|---|
| R01–R03 | Registry is well-formed | A signal type is missing a name or status, or is marked `calibrated` without a measured source |
| R04 | Per-country lag overrides are complete | A `lag.by_country.<CC>` entry lacks a source, `cpv_divisions`, or has lo > hi |
| C01 | Schema | The case file doesn't match `signal.schema.json` |
| C02 | References resolve | An id is reused, or a milestone, signal, prediction or outcome cites something that doesn't exist |
| C03 | Known signal types | A signal uses a type that isn't in `signal_types.yaml` |
| C04 | Dates come from evidence | A signal's `knowable_at` isn't the latest date of the evidence it cites |
| C05 | Evidence is sane | Retrieved before it was published, or no excerpt |
| C06 | No future evidence | A prediction uses a signal that wasn't knowable on `made_as_of` |
| C07 | Proof-grade dates | A **test** case relies on a page-metadata or inferred date (warning elsewhere) |
| C08 | Window rule is traceable | The window doesn't name a signal the prediction uses, or a **test** case is scored with a hypothesis rule |
| C09 | Window is sane | Ends before it starts, or closed before the prediction was made |
| C10 | Frozen lags | The window's months differ from the registry, or its dates don't follow from its anchor. A `lag.by_country` override (ST02: FI, CPV 39, 0..12 months, window v2 since 29 Nov 2026; a window made with the superseded 8..17 passes with a warning) applies only when the buyer's country and the prediction's `expected.cpv_division` both match; otherwise the default lag (0..9) is the frozen one |
| C11 | Honest outcomes | A `hit` outside the window, wrong `lead_days`, a `miss` before the window closed, or a framework excuse with no ST09 signal |
| C12 | Matches are real (`--dataset`) | A matched notice isn't in the dataset, has the wrong date or CPV, or its title doesn't contain a project alias. Dates are compared in the notice's country timezone (`local_date`, `COUNTRY_TZ`). A `hilma:FI:<id>_<yyyymmdd>` ref missing from the dataset is a WARN only if the case holds a snapshot-backed evidence record (`offline_notice`); otherwise FAIL |
| C13 | Human check | Warning only: a hit hasn't been confirmed by a person |
| C14 | Triage follows the rule | A traffic light differs from what the rule gives. Red only when CPV or region fails or the window has closed; green when the stage is high enough and the window opens within the supplier's runway or is already open; otherwise yellow |
| C15 | Split set | Warning only: no `train` / `test` / `worked_example` / `live` label |
| C16 | Quotes are in the source | A quote (excerpt or fact) isn't found, verbatim and in order, in its saved snapshot. FAIL in a **test** case; WARN elsewhere if there is no snapshot |
| C17 | Money is in its quote | Warning only: a `budget_eur` or `funding_eur` fact whose number doesn't appear in its own quote |

## Scoring

The scorecard counts **only `test` cases**. Worked examples (Neumarkt, Alter do Chão, Ikaalinen) were studied by hand, so they can illustrate the method but never count in a score.

## What it caught on the first run

- **The registry and the Neumarkt example disagreed** on the ST02 window (3–9 vs 0–9 months). The registry was wrong: the call came 2 weeks before completion. Fixed in the registry.
- **One milestone cited two sources from different years** (2023 and 2025), so what was known in 2023 was ambiguous. It's now split into one milestone per source.
