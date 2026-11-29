# Signal schema v0.1

The reference model for how we turn public sources into dated, checkable tender predictions.

## Files

| File | What |
|---|---|
| `signal.schema.json` | JSON Schema for one **case file**: project, evidence, signals, predictions, outcomes |
| `signal_types.yaml` | Registry of process-based signal types (ST01 to ST08), their sources, cues and lags |
| `examples/` | Two worked case files: Neumarkt fire station (DE) and Alter do Chão school (PT) |

## The model in one line

```
Evidence (dated public source) -> Project (+ milestones) -> Signal (rule fired) -> Prediction (CPV + window) -> Outcome (backtest)
```

- **Evidence** is one public document: council minutes, a funding register, municipal news, a notice. It holds a verbatim excerpt and the facts pulled from it.
- **Project** is the real-world thing creating demand. Its `aliases` are the strings later tender titles repeat.
- **Signal** is a registry rule that fired. `rule_trace` is the plain-language chain a judge can follow.
- **Prediction** gives a CPV division and a date window, plus the rule used to compute the window.
- **Outcome** records, in a backtest, whether a real tender matched.

## Scaling: process signals x industry maps

Signal types describe *process steps* (decision, funding, construction, completion, contract end). They don't depend on the industry. Per industry, only two things change:

1. `follow_on`: which CPV divisions follow the step (a school leads to furniture and IT; a hospital to medical devices).
2. `lag`: how long until they follow.

An LLM can draft both for a new industry from past notices. A person checks them before they go into the registry. Status stays `hypothesis` until a backtest calibrates it.

## Triage: red / yellow / green

Confidence has two separate parts, and they come from different evidence:

1. **Will it happen?** Set by the highest stage the evidence has reached:

   | Level | Evidence reached | Example |
   |---|---|---|
   | L0 | Need identified | Fire service needs plan, school network study |
   | L1 | Political decision | Council approves the project |
   | L2 | Money committed | Project or cost release, EU funding granted, design contract |
   | L3 | Construction under way | Construction call or award (CPV 45) |
   | L4 | Completion date stated | "Due to be finished in autumn 2026" |
   | L5 | Fit-out announced | Heads-up or market consultation for the fit-out |

2. **When?** Set by the best timing anchor available. Priority: fit-out heads-up, then stated completion date, then construction, then decision. Construction alone gives a wide window: fit-out came 13 to 29 months after the first construction notice (middle half, n=50, matcher_v3; a horizon, not a dated window: held out, a dated window did not beat a random one). A completion date narrows it.

**The rule** (evaluated per supplier profile, re-run whenever new evidence arrives):

- **Red (reject):** wrong CPV, outside the supplier's regions, below `min_value_eur`, project cancelled, or the window has closed.
- **Green (hand to Viran to qualify, then a human):** supplier fit is OK, stage ≥ `min_stage_for_green`, and the expected call is within `runway_months.max` away (or already past, while the window is still open).
- **Yellow (store and watch):** everything else. Yellow projects get their watched pages re-checked on a schedule.

The lag behind `expected_call` comes from the registry and is frozen on the training split. The light changes are always computed by this rule, never placed by hand.

## Temporal integrity rules (backtest)

These rules stop data from the future leaking into a backtest.

1. A prediction made `as_of` a date may only cite evidence with `published_at` on or before that date.
2. Only `date_basis` = `in_document`, `archive_snapshot` or `official_register` counts as proof. Page metadata is often the last-modified date. For example, Neumarkt's 2025 decision list PDF reports a 2026 date.
3. Web search results are retrieved today. For a backtest case, save an `archive_url` (Wayback) where one exists.
4. Window rules are fixed on the training split and then frozen. The Neumarkt example is a training case, used to set the ST02 window.
5. `lead_days` is measured from the prediction's `made_as_of`, the date we could first have acted on it.
6. A `miss` only counts once `checked_at` is past the window's end. Before that, the outcome is `open`.
7. `worked_example` cases were studied by hand and never count in a score. Only `test` cases do, with the frozen rules.

Run `python verify.py` from the project root to check every case file against these rules (see `../VERIFY.md`).

## What the examples show

- **Neumarkt:** city news from **22 Sep 2023** gave the completion date ("Herbst 2026"). The furniture calls came on **13 Nov 2026**, **1,148 days later**.
- **Alter do Chão:** the PRR funding record already named labs, ICT and an auditorium. The ST01 window (call + 13 to 29 months) caught the furniture, AV and IT tenders. The window is 16 months wide, though, so construction alone can't tell a supplier *when* to act; the completion date has to do that.
