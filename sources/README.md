# Sources: where a tender's first trace is found, and how a new source gets defined

Everything here is on branch `claude/eager-rubin-rqejup`. Numbers are from the night of 28–29 Nov 2026 and are **development
numbers** unless a line says "rule fixed before the run".

## In seven lines

1. **The framework holds on data.** Of 60 random tenders that state a reason, 52 name one of the four families (Money, Change,
   Expiry, Intent). Lab equipment is the Money industry (21% grant-funded); furniture and medical are led by Expiry.
2. **A source is defined by walking back from finished tenders**, not by guessing: read the cause off the tender, find where it
   was first public, admit the source only if a machine can reach it, date it and check its quotes. Fifteen sources are in the registry.
3. **A grant is a shopping list.** University of Oulu, BioParts: seven instruments listed, four tendered naming the grant, three
   registered as forecasts. Across Finland, for 22 of 263 lab-equipment calls a public page gives a grant or project date at least 90 days before the tender (11 with the page's own date confirmed, 11 dated by the project's start).
   Twelve more funded projects checked in the tender register's full text: 2 tendered naming the project, 10 open (`fi_grants/WATCH.md`).
4. **The same thing shows in another country.** Poland: 39 of 102 funded hospital projects published tenders printing their grant
   number, the first a median 127 days after the list (our 50% bar was not met; the national portal adds one more).
5. **About one tender in four can be seen coming**: for 31 of 120 random tenders a public page, found by a machine and checked
   word for word, showed the cause months earlier. Upper range about 40%.
6. **Two tests did not have enough cases yet** (the grant number as a building's ID across the EU, and Croatian schools). They are
   reported as not powered; 64 Croatian school forecasts will score themselves.
7. **A fifth reason was tested and not admitted.** "A tender that found no winner comes back": 68% did within a year, but so did
   51% of tenders that found a winner (1.33 times; our line was 1.5). It stays out of the forecasts (`failed_tender/RESULTS.md`).

"Hand check", "read by hand" and "second reading" in this repository mean a second, row-by-row reading by an AI session, separate from the automated run, from each row's quote, event and link. No team member re-opened the pages.

Everything below gives the tables, the rules and the limits. Tests for the rules: `python -m pytest -q sources/tests`.

## 1. The framework: four reasons a public buyer buys

![Framework](framework.jpg)

A tender exists because one of four things happened earlier. Each has a trace that becomes public first, and a clock.

| Family | In plain words | The trace that is public first | The clock | Mark it leaves on the finished tender |
|---|---|---|---|---|
| **Money** | Someone was given money to buy it | the grant decision (funding register, the buyer's own news) | grant date → spending deadline | the notice says "EU funds" and names the grant |
| **Change** | Something new needs filling | the building decision, the construction award, the stated opening date | opening date − lag | the documents name the building |
| **Expiry** | The old deal runs out | the earlier award notice with its duration | contract end − lag | the notice says "recurring", or sets up a framework or DPS |
| **Intent** | The buyer says it will buy | a plan notice, a market consultation, a procurement plan | plan date + lag | an earlier notice of the same procedure |

After the family comes one question per industry (the second row of the diagram): furniture asks **which door** (framework, DPS
or open call); lab equipment asks **what is needed** (an instrument with its own tender, or supplies through a framework). The
answer decides what the supplier does: join the club, partner, or prepare a bid. The families and the question are written per
industry in `industries/*.yaml`; the clocks live in `schema/signal_types.yaml`.

### Does the framework hold on real tenders? Two checks

**Check A: marks on the notice** (`family_markers.py`, all TED calls in Viran's dataset, code only). A mark is a field the buyer
fills in, so shares are floors.

| Industry | Calls | Money: EU funds | Expiry: recurring or club | Intent: plan notice 30+ days before |
|---|---|---|---|---|
| Lab equipment | 373 | 77 (21%) | 64 (17%) | 0 |
| Medical equipment | 725 | 52 (7%) | 274 (38%) | 4 (1%) |
| Furniture | 79 | 4 (5%) | 34 (43%) | 0 |
| IT hardware | 160 | 45 (28%) | 48 (30%) | 1 (1%) |
| Vehicles | 170 | 31 (18%) | 49 (29%) | 5 (3%) |

Full table: `results/family_markers.md`. Change has no field on a notice, so it is measured in check B.

**Check B: a hand-read sample** (`cause_sample.py`; sampling and labels fixed in git before reading; 30 random calls per industry;
four readers; every label needs a quote, and all 60 quotes were found word for word in the documents).

| Industry | n | Money | Change | Expiry | Intent | Replacement | Other | No reason stated |
|---|---|---|---|---|---|---|---|---|
| Furniture | 30 | 5 | 5 | 11 | 0 | 1 | 1 | 7 |
| Lab equipment | 30 | 7 | 3 | 1 | 0 | 1 | 1 | 18 |
| Medical equipment | 30 | 1 | 2 | 6 | 1 | 1 | 0 | 20 |
| Vehicles (no playbook: the "new context") | 30 | 4 | 3 | 4 | 0 | 2 | 3 | 15 |

What the two checks say:
- **The four families cover what tenders say about themselves.** Of 60 tenders that state a reason, 52 name one of the four, 3
  say only that an old asset is being replaced, 5 say something else.
- **The diagram's choices match the data in two places.** Lab equipment is the Money industry (21% EU-funded, 7 of 30 in the
  sample). Medical and furniture are led by Expiry (38% and 43% recurring or club).
- **One box to revisit.** The diagram marks Money "not used" for furniture. In the sample 5 of 30 furniture calls name a grant
  or programme (5% carry the EU-funds mark). Small, but not zero.
- **Replacement** (a worn-out asset) is a fifth, small cause: named in 5 of 120, twice next to a Change. It has no public trace we know of, so it stays outside.
- **Half of all tenders give no reason** (60 of 120). Those can only be seen coming from outside the tender: this is what the
  Change sources (building news) are for.
- **Intent is nearly invisible here**: plan notices precede 0–3% of calls. The dataset covers one year, so earlier plan notices
  are cut off; treat this as "not measurable in this dataset", not as "rare".
- **Caveat on Expiry**: the mark says a club is being set up or the purchase recurs. None of the sampled tenders states which
  earlier contract ran out. It shows the family applies, not when the old deal ends.

## 2. What a source is

A source is a place where one family's trace becomes public. It is defined by nine fields (`registry.yaml`):

| Field | Meaning |
|---|---|
| `id`, `country`, `family` | which trace, where |
| `source_type` | one of the types in `schema/signal.schema.json` |
| `holds` | the record it carries (a grant row, an award notice, a news item) |
| `reach` | how a machine gets it: API, bulk file, URL pattern, or search question |
| `date_field` | which date says "this was public on day X" |
| `key` | what links it to the later tender: buyer ID, grant number, building name |
| `cues` | words that mark the trace, per language |
| `feeds` | the signal types it can fire (`schema/signal_types.yaml`) |
| `status`, `evidence` | candidate / traced / in use, with n, lead time and where the numbers live |

## 3. How a source gets defined: ask finished tenders where they came from

We do not guess where signals might be. We take tenders that already happened and walk backwards.

| Step | What happens | Who does it | Check |
|---|---|---|---|
| 1. Take past tenders | calls for the industry and country, from TED or Viran's data | code | — |
| 2. Read the cause off the tender | a mark on the notice (EU funds + grant number, recurring, framework), or the sentence in the documents that says why | code for marks; a language model for sentences | every sentence quoted word for word |
| 3. Trace the cause back | one research question per cause: "where and when was this first public?" | Parallel Task API (`collect/parallel_task.py`), $0.01 per question | the quote is fetched and matched word for word |
| 4. Admit the source | it enters the registry only if a machine can reach it, it carries a date, its quotes can be checked, and it came before the tender often enough | code + a hand check of the accepted traces | counts in `registry.yaml` |
| 5. Test it forward | the source becomes a signal rule with a frozen window and a held-out test | the signal lab (`signal_lab.py`) | frozen rule, placebo, misses shown |

For a new industry or country a person supplies the product codes and the country. Steps 1–4 then run without a person, apart
from the hand check.

## 4. The process run once: the Money family across Europe

`traceback_money.py`, rule fixed in git (`109e525`) before the first run. Full results and case cards: `results/money_traceback.md`.

**The finding that makes it automatic:** EU tender notices carry two fields the buyer fills in: "EU funds: yes/no" and the
grant's identifier ([eForms BT-60 and BT-5010, TED developer docs](https://docs.ted.europa.eu/eforms/latest/schema/all-in-one.html)).
So a tender names its own grant, and the grant has a date.

| Step | Count |
|---|---|
| TED calls for tenders in Viran's dataset | 5,164 |
| ... that say EU funds pay for it | 804 (16%) |
| ... and name the grant | 205 |
| Distinct grants researched | 90, in 12 countries |
| A public record reported found | 83 |
| **Accepted by the rule** (quote matched word for word, and a grant date) | **45** (31 with the plain fetcher, 14 more with the rendering fetcher, section 6) |
| ... the grant came before the call | 44 of 45 |
| **Clean after a hand check** (the buyer's own grant, date in the quote, source separate from the tender) | **27**, in 11 countries (23 on the first reading; revised after a third reading, see the end of this section) |

**Lead time, clean set (n = 27): the grant was decided a median of 350 days (11.5 months) before the call; middle half 188 to
652 days; shortest 45 days.** 24 of 27 gave at least 3 months, 20 of 27 at least 6.

Where the grant was public: the buyer's own "EU projects" news page in 17 of 27, a funding register in 5, a government news page in 3,
other in 2.

What this does and does not show:
- It shows **lead time**: when a tender is grant-funded, the grant was visible months earlier, in any of these countries, found
  by the same question.
- It does **not** show a hit rate. We started from tenders, so every grant here led to one. How many grants lead to a tender,
  and in what window, needs the forward test (step 5).
- The date is the **decision or signing date**. Some pages that state it were published later (an annual report, a council
  minute). So 350 days is the most a watcher could have had; the true lead is the same or shorter.
- 18 of 45 accepted traces were set aside: 8 had no date in the quote, 6 were programme-level dates (not the buyer's grant),
  2 where the "source" was the tender itself, 1 duplicate, 1 where the grant came after the call.
  The rule alone is not enough; the hand check stays in the process until a stricter rule replaces it.
- **Can a rule replace the hand check? Not yet** (`results/money_rule_v2_vs_hand.json`, tried after the runs). "Date in the quote,
  source is not the tender, no duplicates" keeps 20 of the 23 good traces but also 9 the hand check set aside (69% right). Adding
  "the quote names the buyer or the grant number" keeps 9 good and 2 bad and drops 14 good ones. What still needs a reader is one
  question: is this the buyer's own grant, or the programme it belongs to?
- **Can a model be that reader? Probably, but it has not passed a test yet** (`judge.py`, `results/judge/RESULTS.md`). A model
  judge, blind to the hand labels, agreed with them on 83 of 114 traces (73%; the bar fixed beforehand was 90%, so it failed).
  A blind third reading of the 17 disagreements on the identity question, mixed with 8 controls, sided with the judge 12 times,
  with the first hand reading 3 times, and could not tell twice; all 8 controls matched. The quick hand reading had set aside
  traces it could not settle from the quote alone. The labels were revised where judge and third reader agreed (11 traces),
  which is why the clean counts here and in section 5 rose. For a thousand clients: code checks dates, duplicates and "the
  source is the tender itself"; a model judge answers the identity question; a fresh test with its bar fixed first is still owed.
- 37 of 83 found records could still not be matched word for word, even with the rendering fetcher. They are leads, not counted.
- Poland is 13 of the 27.

### The same family tested forward: one funding list, watched from the day it was published

`forward_money/` (protocol and pass lines committed in `a3235d8` before any row was linked to a tender; one run).

On **10 March 2025** the Polish Ministry of Health published who would get recovery-plan money for hospital cancer care: 102
projects funded, 155 not. Every row has an application number, and the tenders print that number. So the match is exact, by code.

| On the list of 10 March 2025 | Rows | Published an EU-level call naming their number by 28 Nov 2026 |
|---|---|---|
| **Funded** | 102 | **39 (38%**, 95% interval 29–48%) |
| Not funded | 155 | 1 (1%) |

- The 39 hospitals published **719 calls**, a median of 11 each. 36 of the 39 bought medical equipment; 10 construction, 8 software,
  6 lab equipment, 5 furniture.
- First call a **median of 127 days after the list** (middle half 84 to 204 days); 38 of the 39 within a year. No call naming one
  of these numbers existed before the list.
- **Pass lines:** hit rate at least 50%: **fail** (38%; 41% when hospitals whose notices leave the number out are matched by
  name, a check added after the run). Median lead at least 90 days: **pass**.
- Is 38% only because smaller purchases are not on TED? We checked afterwards: of the 63 funded hospitals with no TED call, 43 were
  found on Poland's national portal and only 1 had a call there naming its number. So "about 4 in 10" stands. It remains a floor
  for one reason only: 179 TED calls mention the programme without printing a number.

In plain words: the day the list came out, a supplier could know 102 hospitals with money to spend. At least 4 in 10 then
published tenders we can tie to the grant, starting about four months later. The one turned-down hospital that also did was
funded six weeks later, on the list update of 24 April 2025.

### A third use, tried and not yet countable: the grant number as a building's ID

`grant_chain/` (protocol committed in `aa57bf6` before the data was fetched; one run). 36,830 EU tender calls in 40 countries
print a grant number. If a project's construction call and its later furniture or equipment calls carry the same number, the
chain "building → fit-out" can be followed by exact match in any EU country, which name matching could not do (`eval_intl/`).

Of 281 projects whose first construction call came in 2025, 20 published a fit-out call with the same number in the year after
it and 6 in the year before (the placebo); first fit-out call a median 182 days after. The order is as expected and holds in
both countries with enough cases (Poland 8 vs 1, Croatia 4 vs 3). **But only 23 projects have a fit-out call on either side,
under the 30 the protocol required, so the test is not powered and proves nothing yet.** The reason was stated beforehand:
grant numbers on notices exist only since 2024, and fit-out usually comes later than one year after the construction call.
The method is in place; the data needs another year.

The one country with many such projects, Croatia's school-building grants (`croatia_schools/`, own protocol, one run), says the
same: 101 school projects print their grant number, but only 7 have both a construction and a furniture call so far (30 were
required). In all 7 the furniture call came after, a median of 440 days later. The 64 schools with a construction call and no
furniture call yet are registered as forecasts; they score themselves when a furniture call with the same number appears.

### The Money box in Finland, for lab equipment: one grant's shopping list

`fi_grants/BIOPARTS.md`. The University of Oulu's BioParts project (ERDF, code A81573, 1 May 2025 to 31 Dec 2027) lists seven
purchases on its public project page. Four have been tendered so far (light scattering 8 Oct 2025, mass photometry 9 Nov 2025,
ultracentrifuge 12 Jun 2026, microscale thermophoresis 27 Aug 2026), and every one of those calls names "BioParts". Three have
not (nano liquid chromatography, a vitrification device, a GPU cluster): they are registered as forecasts, due before the
project ends. A worked case and three forecasts, not a rate. The same search found 23 Finnish equipment grants in 12 regions
(15 with a verified quote); the larger ones are listed there as leads.

**From one case to a rate** (`fi_lab/`, same acceptance rule as section 5, development numbers). All 263 Finnish
lab-equipment calls on TED from Jan 2025 to Nov 2026: 49 (19%) carry a Money mark (the EU-funds field, or a sentence naming the
funder or project). For 24 of those 49 we found and checked a public page of the grant or project dated before the call, and
for **22 it was at least 90 days earlier** (8% of all Finnish lab calls; median lead about 12
months). A date check on 29 Nov re-opened every page (`fi_lab/date_check.json`): it removed two calls whose project page turned out
to be one day older than the tender (first count: 24), confirmed the page's own date for 11 of the 22, and found that the other
11 are dated only by the project's start. The dates are the ones the page or the search gives: at least 5 are project start dates on undated pages, and the
pages were not re-opened to prove they were online that day. The 22 calls are 18 distinct purchases. The buyers are the Universities of Oulu, Helsinki and Eastern Finland, Tampere University, LUT, Customs, VTT, Luke and
three universities of applied sciences. Several pages name the instrument outright ("ERDF funding will be used to purchase a
400 MHz NMR spectrometer"; "TDS-MS -laitteisto"; Customs' annual report naming the scintillation counter it then tendered).
Caveat: project pages are often undated, so for those the date is the project's start, not the day the page appeared.

**The forward source this points to.** By EU law every managing authority must publish its list of funded operations, with a
unique code, beneficiary, start date, expected completion date and total cost, in machine-readable form, updated at least every
four months ([Regulation (EU) 2021/1060, Article 49(3)–(4)](https://eur-lex.europa.eu/eli/reg/2021/1060/oj/eng)).
[Kohesio](https://kohesio.ec.europa.eu/en/faq) gathers these lists for 2014–2020 and 2021–2027. That gives beneficiary + money +
deadline before any tender, for every EU country, in one format. It is in the registry as a candidate; it has not been tested
forward, and the Kohesio query service refused requests from this environment (HTTP 403).

## 5. How much of the market can be seen coming? A first floor

`visibility.py` (acceptance rule committed in `1cafa6e` before the run). The same 120 random tenders as check B. For each of
the 52 that state a cause in one of the four families, one research question: where was this cause public before the tender?
A trace counts only if its quote is found word for word on the page, the page is dated before the tender, and it passes a hand
check.

| Product group (CPV division) | Sampled | States a cause in one of the four families | Verified earlier trace, at least 90 days ahead |
|---|---|---|---|
| Furniture and furnishings (39) | 30 | 21 | 16 |
| Lab equipment (38) | 30 | 11 | 8 |
| Medical equipment (33) | 30 | 9 | 3 |
| Vehicles (34) | 30 | 11 | 4 |
| **All** | **120** | **52** | **31 (26%)** |

- **Floor: 26%.** For 31 of 120 random tenders we found and checked a public page, at least 90 days before the tender, that
  showed why it was coming. Median lead of those traces: about two years.
- **How the floor moved:** 18 (15%) with the plain fetcher; 27 (22%) after the rendering fetcher of section 6; 31 (26%) after the
  third reading described in section 4 moved four "could not tell" traces to "the buyer's own cause".
- **Upper range: 37% to 43%.** A page was reported for 44 of the 52; 52 of 120 tenders state a traceable cause at all.
- **The rest (57%) give no reason in their own documents.** They can only be seen from outside, by watching buildings, grants
  and contract ends without knowing which tender they will produce.
- Set aside: 3 uncertain matches, 4 where the "earlier page" was the tender's own plan notice or a failed first round of the
  same tender. That last kind is a signal of its own (a tender closed without a winner comes back), but a supplier who
  saw the first round had already seen the tender, so it is not counted.
- One of the 31 is Ikaalinen's school furniture call, which the random sample drew by chance; it is also one of the Finnish cases.
- Page dates, checked a second way (`results/visibility/date_check.json`): a separate fetch returned a publication date for 17 of the
  31 pages. 15 match the reported date within a month; 2 differ but are still 500 days or more before the tender; none falls
  after it. The other 14 pages carry no machine-readable date, so their dates rest on the research answer alone.
- Limits: 30 per product group is small.

In plain words: pick a tender at random; in about one case out of four, the reason for it was written on a public page
months earlier, and a machine found that page.

## 6. A second fetcher for the quote check

The quote check fetches the page and looks for the quote word for word. Its blind spot was pages built by scripts and tables
inside PDFs: the plain fetcher gets an empty shell or scrambled columns, and a true quote is counted as unverified.
`fetch2.py` adds a rendering fetch (Parallel Extract API: scripts run, PDF tables read) as a second tier. The rule does not
change: every word of the quote, in order. Tier 2 only removes markup (link targets, emphasis marks, table bars) from both sides.

| Run | Pages reported | Verified with the plain fetcher | Verified after adding the rendering fetcher |
|---|---|---|---|
| Money trace-back (`results/money_traces.json`) | 83 | 32 | 46 |
| Market visibility (`results/visibility/traces.json`) | 44 | 23 | 38 |

Every newly verified trace went through the same hand check; 13 of the 29 passed on the first reading (3 money, 10 visibility). Both tiers are stored
per trace (`verified_tier`), so every number can be reported with the plain fetcher only. Use: `from sources.fetch2 import
check_quote`; re-run old answers with `python -m sources.reverify <traces.json>`.

## 7. Files

| File | What |
|---|---|
| `registry.yaml` | the source rows: EU-wide and Finland |
| `family_markers.py`, `results/family_markers.md` | check A |
| `cause_sample.py`, `results/cause_sample/` | check B: labels, quotes, scored table |
| `traceback_money.py`, `score_money.py`, `results/money_*.json|md` | the Money trace-back, hand check, case cards |
| `forward_money/` | the forward test of one funding list: protocol, list rows, TED calls, result |
| `visibility.py`, `results/visibility/` | section 5: units, traces, hand check, result |
| `fetch2.py`, `reverify.py` | section 6: the rendering fetcher and the re-check of old answers |
| `croatia_schools/` | Croatian school grants: construction call → furniture call by grant number (not powered: 7 projects with both; 64 registered forecasts) |
| `fi_lab/` | all 263 Finnish lab-equipment calls on TED: Money mark, trace-back, hand check, result |
| `fi_grants/` | Finnish equipment grants: the BioParts card (4 of 7 tendered, 3 forecast) and 23 candidate projects |
| `grant_chain/` | the grant number as a building's ID: protocol, 36,830 TED calls, result (not powered) |

```bash
python -m sources.family_markers --dataset <dir with notices.parquet>
python -m sources.traceback_money units --dataset <dir> && python -m sources.traceback_money collect && python -m sources.traceback_money score
```
