# Route test, test period (2025-01-01 to 2026-11-28)

n = 65 fit-out furniture purchases; prediction made 365 days before the award notice.

Actual routes: OPEN 43, DPS 22, FRAMEWORK 0

| Predictor | Correct | Accuracy | DPS caught | DPS predicted, right | Said UNCLEAR |
|---|---|---|---|---|---|
| Always OPEN (baseline) | 43/65 | 66% | 0/22 | 0/0 | 0 |
| v1 (own notices) | 20/65 | 31% | 1/22 | 1/1 | 20 |
| v2 (+ past call-offs) | 33/65 | 51% | 14/22 | 14/15 | 13 |

Confusion, v2 (rows = actual, columns = predicted):

| actual \ predicted | OPEN | DPS | FRAMEWORK | UNCLEAR |
|---|---|---|---|---|
| OPEN | 19 | 1 | 13 | 10 |
| DPS | 2 | 14 | 3 | 3 |
| FRAMEWORK | 0 | 0 | 0 | 0 |
