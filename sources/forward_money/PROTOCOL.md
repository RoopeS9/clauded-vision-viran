# Forward test of a Money source: one funding list, watched from the day it was published

Written and committed **before** any list row is linked to a tender. Seen so far: the Ministry's result pages (titles, dates,
counts) and that 1,504 Polish TED calls mention "KPOD.07.02" somewhere in their text; no row-level outcome.

## Why
The trace-back (`sources/results/money_traceback.md`) starts from tenders, so it gives lead time but no hit rate. This test starts
from the source: everyone on a public funding list, followed forward.

## The source
Polish Ministry of Health, recovery-plan investment D1.1.1 (hospital oncology infrastructure and equipment), call
KPOD.07.02-IP.10-001/24. Result lists published on gov.pl on **10 March 2025** (X):
https://www.gov.pl/web/zdrowie/wyniki-naboru-na-objecie-przedsiewziec-wsparciem-w-zakresie-rozwoju-i-modernizacji-infrastruktury-centrow-opieki-wysokospecjalistycznej-i-innych-podmiotow-leczniczych-ze-srodkow-kpo-nr-naboru-kpod0702-ip10-00124
Each row has an application number (KPOD.07.02-IP.10-NNNN/24), the hospital and the project title.

## Groups (as known on X; later list updates do not move a row)
- **Funded (F):** rows on the three "recommended for support" lists (levels SOLO I, II, III) of 10 March 2025.
- **Not funded (N):** rows on the "positive but not recommended" and "negative on formal criteria" lists of the same day.

## Outcome (computed by code, no reading)
A TED call for tenders (notice type cn-standard) published after X and up to 28 Nov 2026 whose text fields contain the row's
application number. The number printed on the list is the number printed on the tender, so no name matching is used.

## Measures
1. Share of F rows with at least one such call (hit rate), with a 95% Wilson interval.
2. Lead: days from X to each F row's first call: median, middle half, share within 6, 12 and 18 months.
3. The same share for N rows. Expected near zero; an N row with a call was funded later (list updates of 24 Apr and 4 Jun 2025).
   This is the check that the number-match does not fire by accident.
4. Product codes of the calls (which kinds of supplier the list announces).

## Pass lines (fixed now)
- Hit rate of F at least 50%.
- Median lead at least 90 days (time to act).
Both reported whatever they show. One run. Anything changed afterwards is reported next to the first result.

## Known limits (stated before the run)
- TED only: purchases below EU thresholds, or published only on the national portal, are missed. The hit rate is a floor.
- A call that names the grant only in its documents, not in the notice text, is missed. Also a floor.
- One country, one programme, one list. It tests the source type, not every funding list.
