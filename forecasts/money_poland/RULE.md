# Money forecasts, Poland: rule and scoring (fixed before any card is made)

- **Units:** cardiology projects that became funded only in an UPDATED result list of the Ministry of Health's KPO investment D1.1.1
  (calls KPOD.07.02-IP.10-001/25 and 002/25): level I update 19 Mar 2026, level II update 12 Feb 2026, level III update 3 Dec 2025.
  Their 12-month windows are still open on 29 Nov 2026. Rows: `new_funded_rows.json`, parsed from the gov.pl PDFs (counts match the
  Ministry's announcements: 242→248, 112→113, 22→24 funded).
- **Rule (tested once):** a funded row on a result list → the hospital's first equipment call a median 127 days later, 38 of 39 within
  a year (the 10 Mar 2025 oncology list, `sources/forward_money/RESULTS.md`; hit rate 39 of 102 = 38%, below our 50% bar; lead passed).
- **Forecast:** a medical-equipment call for cardiology by that hospital within 12 months of its list date.
- **Not out yet:** a same-day TED search per hospital (by buyer name, since list date), recorded with its query and count. A hospital
  with a TED call mentioning KPOD.07.02 since its list date is "already published" and gets no card.
- **Scoring (fixed now):** a card is right if a TED call by that hospital mentioning KPOD.07.02 is published within 12 months of the
  list date. A call only on Poland's national portal (below EU thresholds) doesn't count for this rule, which is why the expected hit rate
  is about 4 in 10.
