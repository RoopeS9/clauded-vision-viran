# A failed tender comes back — test protocol

Written and committed on 29 Nov 2026 BEFORE any second-round outcome was fetched.
One run. Whatever it shows is reported.

## The idea

A buyer puts out a tender, and it closes with no winner (no offers, all offers rejected, too
expensive, and so on). The buyer still needs the thing. The first round's documents already show
the full specification. So a new tender for the same thing should appear some months later, and
nobody else is watching for it.

## What was looked at before this protocol was fixed

Only the first round. Nothing about what came afterwards.

- The field for a lot's result is `winner-selection-status`. Value `clos-nw` = "no winner was
  chosen and the competition is closed"; `selec-w` = "a winner was chosen".
- Checked on five result notices of 4 March 2025 (140017-2025, 140023-2025, 140045-2025,
  140050-2025, 140081-2025) through the API: in each, the number of `clos-nw` lots equals the
  number of stated reasons for no award (`non-award-justification`: no offers received, all
  rejected, not enough money, ...), and the two notices where every lot is `clos-nw` list no
  winner at all. The rendered notice pages on ted.europa.eu could not be opened from this
  machine (the site answers with a bot challenge), so the reading was of the API's fields, not
  of the public page.
- Size of the population: 11,817 result notices from 1 Jan to 30 Jun 2025 with at least one
  no-winner lot and a main product code in the seven divisions. That is more than 3,000, so the
  first 1,500 are taken (see below).

## Population

Result notices (`notice-type = can-standard`) published 1 Jan 2025 to 30 Jun 2025, in which at
least one lot has `winner-selection-status = clos-nw`, whose main product code
(`main-classification-proc`, first code) is in division 30, 32, 33, 34, 38, 39 or 42, and whose
first buyer country is one of the 27 EU countries or Norway, Iceland, Liechtenstein.

Because that is about 11,800 notices, the sample is **the first 1,500 by publication number**
(lowest number first). Publication numbers rise with the date, so the sample is the start of
January 2025 onwards; it is not a random draw over the half year.

## Unit

Buyer (the first buyer name on the notice, lower case, punctuation stripped, spaces collapsed)
+ the first 5 digits of the main product code + the failed notice's publication date X.
Two notices that give the same unit are counted once (the lower publication number is kept).

## Outcome

A new call for tenders (`notice-type = cn-standard`) published from X + 1 day to X + 365 days,
where
- any buyer name on the call, normalised the same way, equals the unit's buyer name, and
- the first 5 digits of the call's main product code equal the unit's, and
- the call does not belong to the same procedure as the failed notice (different
  `procedure-identifier`), so that a correction to the old call cannot count.

Y = the publication date of the first such call. "Followed" = at least one such call exists.

## Control (placebo)

The ideal placebo (the same buyer and product code in the 365 days before the failed tender's
own original call) is NOT used: it needs every call for tenders back into 2023, when notices
were still published in the old format with differently recorded buyer names, and there is not
time to fetch and reconcile that today. The fallback named in the brief is used instead:

For each failed unit, one control: a randomly chosen other supplies result notice in which a
winner WAS chosen (every lot `selec-w`, no lot `clos-nw`), same buyer country, same 2-digit
product division, published within the same date span as the sampled failed notices (first to
last X in the sample; this keeps the follow-up windows the same). Random seed 29
(`random.Random(29)`), units taken in order of (X, publication number), pool sorted by
publication number, drawn without replacement. A notice is not eligible as a control if its
buyer + 5-digit code equals any failed unit's buyer + 5-digit code. If no eligible notice is
left for a unit, it gets no control and that is counted and reported.

A control is followed exactly like a failed unit: its buyer + its 5-digit code + its own date.

## Measures

- Share of failed units followed by a new call within 365 days.
- The same share for controls.
- Days from X to Y for followed failed units: median and middle half (25th to 75th percentile).
- The share by country, for countries with 20 or more failed units.

## Pass lines

1. The failed share is at least 30%.
2. The failed share is at least 1.5 times the control share.

Both must hold. Control share is over all controls drawn; the failed share is over all failed
units (the failed share among only those units that got a control is also shown).

## Examples (rule fixed now)

8 dated pairs, chosen mechanically: among followed failed units, those where the failed
tender's title and the new tender's title share a "distinctive word", ordered by X, then by the
failed notice's publication number; the first 8. A distinctive word = a word of 6 or more
letters (lower case, punctuation stripped) that is not among the 30 most frequent such words in
the titles of the sampled failed notices. At most one example per buyer (the first), so that one
hospital does not fill the list.

Those 8 are then read by hand and each marked "same purchase", "different purchase" or "cannot
tell". That count is the precision of the match and is reported as it comes out.

## Known limits, stated before the run

- Buyers are matched by name. The same buyer writing its name differently is missed; this
  lowers the share for failed units and controls alike.
- A 5-digit product code is broad. A hospital that buys medicines every few months will show a
  "new call with the same code" whether or not anything failed. The control is there for that,
  but the control is a different buyer, so it only partly answers it.
- Purchases under the EU threshold are not on the portal. A failed tender that comes back as a
  small national purchase, or as a direct award without a call, is counted as "did not come
  back".
- Many failed notices are large tenders with dozens of lots where only a few lots found no
  winner. The unit is the notice, not the lot, so "came back" does not prove the failed lots
  are the ones that came back. The hand-read examples are the check on this.
- The sample is January 2025 (the first 1,500), not the whole half year.
- A control "where a winner was chosen" can also be a repeat buyer (yearly supply contracts),
  which pushes the control share up.

## Files

- `run.py population` → `population.json` (failed sample) and `controls_pool.json.gz`
- `run.py outcomes` → `calls.json.gz` (every call for tenders in the seven divisions in the window)
- `run.py score` → `results.json`, numbers for `RESULTS.md`
