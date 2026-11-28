# Route test, dev period (2023-08-01 to 2024-12-31)

n = 33 fit-out furniture purchases; prediction made 365 days before the award notice.

Actual routes: OPEN 17, DPS 16, FRAMEWORK 0

| Predictor | Correct | Accuracy | DPS caught | DPS predicted, right | Said UNCLEAR |
|---|---|---|---|---|---|
| Always OPEN (baseline) | 17/33 | 52% | 0/16 | 0/0 | 0 |
| v1 (own notices) | 7/33 | 21% | 0/16 | 0/0 | 9 |
| v2 (+ past call-offs) | 12/33 | 36% | 5/16 | 5/6 | 7 |

Confusion, v2 (rows = actual, columns = predicted):

| actual \ predicted | OPEN | DPS | FRAMEWORK | UNCLEAR |
|---|---|---|---|---|
| OPEN | 7 | 1 | 3 | 6 |
| DPS | 10 | 5 | 0 | 1 |
| FRAMEWORK | 0 | 0 | 0 | 0 |
