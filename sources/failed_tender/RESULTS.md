# A failed tender comes back — result

Run once on 29 Nov 2026, after the rule was fixed and committed (PROTOCOL.md, commit cf0a3d5).

**Verdict: the test FAILS as written.** A tender that closed with no winner is followed by a new
tender from the same buyer for the same kind of product 68% of the time. But a tender that DID
find a winner is followed the same way 51% of the time. The failed ones come back 1.33 times as
often, and the line was 1.5 times.

## Counts

Sample: the first 1,500 result notices of 2025 (by notice number) in which at least one lot
closed with no winner, supplies in product divisions 30, 32, 33, 34, 38, 39, 42, EU/EEA buyers.
They were published 2 to 23 January 2025. The full half year has 11,817 such notices; this is
the first 13% of them, not a random draw. 1,500 notices give 1,282 units (same buyer, same
5-digit product code, same day counted once).

Follow-up: every call for tenders in those divisions from 3 Jan 2025 to 23 Jan 2026 (114,226
calls fetched).

| | units | followed by a new tender within 365 days | share |
|---|---|---|---|
| closed with no winner | 1,282 | 868 | **67.7%** |
| control (a winner was chosen) | 1,097 | 557 | **50.8%** |
| closed with no winner, only the units that got a control | 1,097 | 729 | 66.5% |

185 failed units got no control because the pool ran out (mostly Romania: not enough
winner-chosen notices in the same country and product division in those three weeks).

Days from the failed result (X) to the new tender (Y), for the 868 that came back:
median 43 days, middle half 15 to 108 days.

## Pass lines

| line | needed | got | |
|---|---|---|---|
| 1. failed share | at least 30% | 67.7% | **pass** |
| 2. failed share ÷ control share | at least 1.5 | 67.7 ÷ 50.8 = 1.33 | **fail** |

Both had to hold. **Overall: fail.**

## By country (20 or more failed units)

| country | failed units | came back | share | controls | controls followed | share |
|---|---|---|---|---|---|---|
| Poland | 462 | 370 | 80.1% | 405 | 268 | 66.2% |
| Romania | 267 | 171 | 64.0% | 155 | 63 | 40.6% |
| Czechia | 81 | 64 | 79.0% | 81 | 46 | 56.8% |
| France | 71 | 18 | 25.4% | 71 | 15 | 21.1% |
| Germany | 59 | 34 | 57.6% | 59 | 20 | 33.9% |
| Bulgaria | 54 | 40 | 74.1% | 54 | 22 | 40.7% |
| Spain | 37 | 17 | 45.9% | 37 | 17 | 45.9% |
| Lithuania | 31 | 17 | 54.8% | 31 | 15 | 48.4% |
| Hungary | 27 | 15 | 55.6% | 27 | 9 | 33.3% |
| Estonia | 21 | 17 | 81.0% | 21 | 14 | 66.7% |
| Slovenia | 21 | 13 | 61.9% | 17 | 6 | 35.3% |
| Latvia | 20 | 18 | 90.0% | 14 | 10 | 71.4% |

Poland and Romania are 57% of the units. Small countries here are 20 to 80 units each, so their
shares can move a lot by chance.

## 8 dated examples, picked by the fixed rule, then read by hand

Rule (from the protocol): among failed units that came back, those where the two titles share a
distinctive word, ordered by X then notice number, first 8, one per buyer. All 8 are from
2 January 2025 because the rule takes the earliest.

How they were read: through the portal's API (title, description, lot titles, which lots closed
with no winner). The portal's own web pages could not be opened from this machine. "Same
purchase" means the thing that found no winner can be seen again in the new tender.

1. saw: 2025-01-02, Spitalul Clinic Dr. C. I. Parhon, Romania, tender for "LICITATIE MEDICAMENTE, PE LOTURI -6 luni,1024" (medicines, in lots) closed with no winner (44-2025) → happened: 2025-02-24, new tender "LICITATIE MEDICAMENTE, PE LOTURI 012025" (119776-2025), 53 days later
   **same purchase** — the one lot with no winner was the medicine Osvaren; the new tender's lot 352 is its active ingredients (calcium acetate + magnesium subcarbonate 435/235 mg). But the new tender has 363 lots; the failed one is a small part of a regular big round.
2. saw: 2025-01-02, Areszt Śledczy w Gdańsku (remand prison), Poland, tender for "DOSTAWY PRODUKTÓW FARMACEUTYCZNYCH" (pharmaceutical products) closed with no winner (71-2025) → happened: 2025-09-17, new tender "DOSTAWY PRODUKTÓW FARMACEUTYCZNYCH" (606124-2025), 258 days later
   **cannot tell** — one of 8 parts found no winner. The new tender is next year's regular round of the same 8-part contract (reference PN/05/2024 → PN/08/2025). Part 8 is in it again, but it would have been there anyway.
3. saw: 2025-01-02, Ortopedyczno-Rehabilitacyjny Szpital Kliniczny im. Wiktora Degi, Poznań, Poland, tender for "Dostawa urządzeń oraz aparatury medycznej na potrzeby projektu" (medical devices for a project) closed with no winner (306-2025) → happened: 2025-03-25, new tender "Dostawa aparatury medycznej, sprzętu rehabilitacyjnego i mebli medycznych ”1”" (191655-2025), 82 days later
   **different purchase** — what found no winner was an electronic skinfold caliper for a research project; the new tender's 14 lots (ECG, patient trolleys, medical furniture, scales...) do not include it.
4. saw: 2025-01-02, Szpital Specjalistyczny im. Ludwika Rydygiera w Krakowie, Poland, tender for "DOSTARCZANIE LEKÓW RÓŻNYCH WG 32 PAKIETÓW" (various medicines, 32 packages) closed with no winner (317-2025) → happened: 2025-01-22, new tender "DOSTARCZANIE LEKÓW RÓŻNYCH WG 74 PAKIETÓW" (43849-2025), 20 days later
   **cannot tell** — package 19 of 32 found no winner; the new tender is a different set of 74 packages and the notice does not say what is in each package.
5. saw: 2025-01-02, МБАЛ Свиленград (hospital), Bulgaria, tender for "Доставка на лекарствени продукти ... за нуждите на МБАЛ-Свиленград ЕООД - 5" (medicines) closed with no winner (436-2025) → happened: 2025-02-14, new tender "Доставка на лекарствени продукти ... по три обособени позиции" (100576-2025), 43 days later
   **different purchase** — what found no winner was Propofol and Pethidine; the new tender buys glucose solution, electrolytes and sulphur hexafluoride.
6. saw: 2025-01-02, Szpital Kliniczny im. Karola Jonschera, Poznań, Poland, tender for "dostawa leków, środków spożywczych specjalnego przeznaczenia żywieniowego - 197 pakietów" (medicines and medical foods, 197 packages) closed with no winner (649-2025) → happened: 2025-04-04, new tender "dostawa leków, środków spożywczych specjalnego przeznaczenia żywieniowego - 20 pakietów" (218911-2025), 92 days later
   **cannot tell** — 9 packages got no offers and a 20-package tender with the same title follows three months later, which looks like a second round for the leftovers, but the notice does not show what is in the packages.
7. saw: 2025-01-02, Județul Mehedinți (county), Romania, tender for "Furnizare microbuze electrice pentru proiectul Transport școlar verde pentru elevii din Județul Mehedinți" (electric school minibuses) closed with no winner (652-2025) → happened: 2025-04-16, new tender "Furnizare microbuze hibrid plug-in prin proiectul Transport școlar verde pentru elevii din Județul Mehedinți" (248734-2025), 104 days later
   **same purchase** — same project, same internal reference (4337344/2024/1). No offers for electric minibuses; the buyer came back asking for 7 plug-in hybrids, estimated 6.47 million RON.
8. saw: 2025-01-02, УМБАЛ "Александровска" (university hospital), Bulgaria, tender for "Доставка на реактиви и консумативи за нуждите на УМБАЛ Александровска ЕАД за срок от 24 месеца" (lab reagents and consumables) closed with no winner (703-2025) → happened: 2025-03-07, new tender "Доставка на реактиви и консумативи за нуждите на УМБАЛ Александровска ЕАД – част 2" (150256-2025), 64 days later
   **same purchase** — 6 of the 7 lots that got no offers appear by the same name in the new tender (fluorescence microscope reagents, second group of allergens, extraction columns, calibration kit, standards, rabbit anti-human IgG).

**Hand-read count: 3 same purchase, 2 different purchase, 3 cannot tell.** So the match is
confirmed right in 3 of 8 and known wrong in 2 of 8. And these 8 were the easier ones: they
were chosen because the titles share a word. The match rule (same buyer + same 5-digit product
code) is loose.

The two cleanest (7 and 8) are the pattern the idea was about: the whole tender, or named lots,
got no offers, and the same thing is asked for again 2 to 3 months later.

## What makes this result hard to trust, either way

- **Most of the sample is hospitals buying medicines and medical supplies** (division 33 is 789
  of 1,282 units). They put out a new tender with the same product code every few weeks no
  matter what. That is why the control share is 51%: "same buyer, same code within a year" is
  close to a coin flip before anything fails.
- **The unit is the notice, not the lot.** In 824 of 1,282 units only some lots found no winner
  (often 1 lot of dozens). "Came back" then mostly means "the hospital ran its next round".
  Examples 2, 3, 4, 5 show this.
- **The control is a different buyer.** A buyer who splits tenders into many lots has more
  chances both to have one lot fail and to publish again soon. That alone could produce part of
  the 68% against 51% gap. The placebo named as ideal in the brief (the same buyer, the year
  before) was not run for lack of time.
- **The sample is three weeks of January 2025**, right when yearly supply contracts are renewed.
  It may not hold for the rest of the year. The three cases that started the idea (Region
  Hovedstaden, Banedanmark, Bodø) are not in this sample.
- **185 failed units have no control** (Romania mostly). On the 1,097 that do, the result is the
  same: 66.5% against 50.8%.
- Buyers are matched by exact name after cleaning; a buyer who writes its name differently the
  second time is missed. A tender that came back below the EU threshold is not on the portal and
  counts as "did not come back".
- The units are not independent: the 1,282 units come from 818 distinct buyers, and 191 buyers
  appear more than once (several failed notices or product codes in the three weeks).
- The reading of the examples used the API's fields, not the published pages.

## Looked at after the result — NOT part of the test, not a pass

These cuts were made after seeing the numbers. They are leads for a next test with a new fixed
rule, nothing more.

| cut | closed with no winner | control |
|---|---|---|
| every lot closed with no winner | 308 of 458 = 67.2% | 217 of 437 = 49.7% |
| only some lots closed with no winner | 560 of 824 = 68.0% | 340 of 660 = 51.5% |
| medical (division 33) | 618 of 789 = 78.3% | 406 of 625 = 65.0% |
| everything except medical | 250 of 493 = 50.7% | 151 of 472 = 32.0% |
| new tender within 30 days | 362 of 1,282 = 28.2% | 157 of 1,097 = 14.3% |
| new tender in days 31 to 90 | 254 of 1,282 = 19.8% | 159 of 1,097 = 14.5% |
| new tender in days 91 to 180 | 136 of 1,282 = 10.6% | 110 of 1,097 = 10.0% |
| new tender in days 181 to 365 | 116 of 1,282 = 9.0% | 131 of 1,097 = 11.9% |
| came back AND the two titles share a distinctive word | 560 of 1,282 = 43.7% | 367 of 1,097 = 33.5% |

What these suggest: the extra comes in the first 90 days (about twice the control in the first
30 days, nothing extra after day 90), and the gap is wider outside medical supplies. If the idea
is tested again, the rule should be: non-medical supplies, every lot closed with no winner, new
tender within 120 days, matched on the lot's own title or product code, with the same buyer's
previous year as the comparison. That rule has NOT been tested here.

By stated reason for no winner (a notice can have several): no offers received 396 of 522 =
75.9%; all offers rejected 338 of 514 = 65.8%; "other" 100 of 177 = 56.5%; not enough money 82
of 117 = 70.1%.

## Files

- `PROTOCOL.md` — the rule, committed before any outcome was fetched
- `run.py` — `population`, `outcomes`, `score`
- `population.json` — the 1,500 failed notices; `controls_pool.json.gz` — 4,686 winner-chosen notices from the same three weeks
- `calls.json.gz` — the calls for tenders that could match (14,741 of the 114,226 fetched: same buyer and same 5-digit code as a sampled or pool notice; the rest cannot match and were dropped to keep the file small)
- `pairs.json` — every unit with its new tender (if any) and its control; `results.json` — all numbers above
