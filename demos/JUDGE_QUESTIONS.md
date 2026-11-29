# What a sceptical Viran judge would ask

Written 29 Nov 2026, about 09:10 UTC, read-only pass over the branch `claude/eager-rubin-rqejup`.
Read: `README.md`, `NIGHT_RESULTS.md`, `sources/README.md`, `demos/redteam_report.md`, the four demo pages (results, rulebook,
supplier, proof wall), `PIPELINE.md`, `forecasts/REPLAY.md`, `sources/failed_tender/RESULTS.md`, and a few files they point to.
Numbers were not recomputed here; `demos/redteam_report.md` did that. This file is about logic.

Verdicts: **ANSWERED** = the repo has a straight answer. **WEAK** = an answer exists but is thin; one sentence would fix it.
**HOLE** = the repo has no answer.

Count: 3 ANSWERED, 6 WEAK, 1 HOLE.

## A. The ten hardest questions

### 1. "We already hold every published tender. What here can we not do with a query on our own data?" — WEAK
- Best honest answer: part of it you can do yourselves. The construction-notice list, the grant number on the notice and the
  earlier contract round all come from notices you hold. What is added comes from outside the notice feed: the builder's news with
  an opening date, grant pages that list instruments, a ministry's funding list, and the "which door" check.
- The weak spot: Viran said on 28 Nov that it already tracks contract ends (`HANDOFF.md` line 20). Yet 10 of the 31 "seen coming"
  tenders are earlier contract rounds (`demos/results/index.html` sheet 5), and so are 10 rows of the proof wall.
- Backed by: `sources/README.md` sections 1 and 3, `HANDOFF.md` lines 16–22.
- One sentence that fixes it: "Without the 10 earlier-round cases you already track, 21 of 120 tenders were visible from sources
  outside the tender feed: grants and buildings."

### 2. "Is your signal earlier than a prior information notice? If the buyer publishes one, we have it the same day." — WEAK
- Best honest answer: in Viran's own data a plan notice came 30 or more days before only 0 to 3% of calls, so for most tenders
  there is no prior notice to beat. The four traces where the "earlier page" was the tender's own plan notice were set aside,
  not counted.
- The weak spot: the dataset covers one year, so older plan notices are cut off; the repo says "not measurable", not "rare". No
  case card says whether its tender had a prior notice. Some forward-list rows start from a construction prior notice
  (`cases/auto/README.md` rows 12, 13), which Viran already holds.
- Backed by: `sources/README.md` lines 50–58, 80–81, 257–259.
- One sentence that fixes it: "For Noodi, BioParts and the Polish list, no prior information notice came before the call" (if
  that is true; it takes one search per case).

### 3. "You find the grant because the tender names it. Is that not reading the answer off the exam paper?" — ANSWERED
- Best honest answer: for the trace-back numbers (27 traces, 24 of 263), yes, and the repo says so: "It does not show a hit
  rate. We started from tenders, so every grant here led to one." The circle is broken twice. The Polish list was fixed first
  and then followed forward (39 of 102, bar missed). The BioParts page listed seven items before any call; three are open
  forecasts.
- Limit to say out loud: one list and one grant. The EU-wide forward source (Kohesio) is not tested.
- Backed by: `sources/README.md` lines 141–147, 165–189, 228–233.

### 4. "22 of 32: out of which buildings? And how many of your 251 forecasts do you expect to come true?" — WEAK
- Best honest answer: the 32 are purchases that were published and that the finder could date (32 of 75 asked). The rule says
  when, given that a purchase is visible. Most are not: for 21 of 25 exam buildings no public record shows the purchase, and the
  replay from a year ago was right once, early twice and missed 17 times.
- The weak spot: no file states an expected hit rate for the ledger. The only scored forward evidence says about 1 in 20 for the
  cheapest variant.
- Backed by: `eval_v3/WINDOW_V2.md`, `forecasts/REPLAY.md`, `NIGHT_RESULTS.md` rows R2 and F6.
- One sentence that fixes it: "We expect most furniture forecasts to end as 'no public call'; the window rule is for the
  minority that publish one, and the door rule tells the supplier what to do for the rest."

### 5. "What would a dumb rule score? 22 of 32 against what?" — WEAK
- Best honest answer: the only comparison shown is the team's own earlier window (8 of 32), which is also shorter (9 months
  against 12). No chance baseline was run for the window, although `README.md` line 31 lists "placebo baselines" as the method.
- What the repo does hold: the misses. 5 purchases came in the time after opening and 5 came more than 12 months before. So the
  year before opening holds 22, and the time on either side holds 5 each.
- Backed by: `eval_v3/WINDOW_V2.md` (result section).
- One sentence that fixes it: "22 fell in the year before opening, 5 after opening and 5 earlier than a year before."

### 6. "Every furniture rep knows a new school needs chairs. Every instrument rep reads grant news. What is the angle we have not thought of?" — WEAK
- Best honest answer: three things. EU notices print their grant's number, so a funding list can be joined to later tenders by
  exact match, with no name guessing. Sources are found by walking back from finished tenders. Half the forecast is the door:
  open call, open club or closed club.
- The weak spot: `README.md` leads with the building and its furniture, the least new idea. The newest idea (the grant number
  as a join key, and as a building's ID) sits in `sources/README.md`, and its EU-wide test is not powered (23 projects, 30
  needed). Nowhere does the repo say what it believes Viran does not already do.
- Backed by: `HANDOFF.md` line 30, `sources/README.md` section 4.
- One sentence that fixes it, at the top of the README: "New here: tenders print their grant's number, so a funding list
  published today can be matched to tenders months later, by code, in any EU country."

### 7. "The light is green. What does the supplier do on Monday that they would not have done anyway?" — WEAK
- Best honest answer: the supplier page gives a door and a date. Halkokari: join Hansel's open club now, watch for the call-off
  from 30 Apr 2027. Closed club: partner with a holder. BioParts: read the page, meet the research group, search the register
  for the grant's name.
- The weak spot: joining an open club is something a furniture supplier does with or without this building. For four of the
  five forecast cards the expected event is "probably no public call". Two of the four BioParts calls came 28 and 60 days after
  the launch news, which is too short to "meet the group before the specification is written". No case shows a supplier gaining
  from the head start.
- Backed by: `demos/supplier/index.html`, `forecasts/FORECASTS.md`.
- One sentence that fixes it: "The gain is time: on Noodi the light was green 296 days before a call that gave 43 days to bid."
  (`NIGHT_RESULTS.md` line 111.)

### 8. "Who checked? Was any page really public on the day you say?" — HOLE
- Best honest answer: every quote was matched word for word by code. Every "hand check" is a second reading by an AI session;
  the README says no team member re-opened the pages. A second fetch confirmed the page date for 15 of the 31 visibility
  traces; 14 have no machine-readable date.
- The hole: no row in the repo was checked by a person. For the 24 Finnish grant pages nothing shows the page was online on the
  stated date; at least 5 dates are project start dates. Web-archive lookups were refused. The model judge disagreed with the
  first AI reading on 31 of 114 traces, and labels were then revised toward the judge.
- Backed by: `README.md` line 33, `sources/README.md` lines 155–161, 222–226, 261–263, `demos/redteam_report.md` A2 and D.
- What would close it: a person opens 10 random rows of the proof wall before the demo and reports "n of 10 right". Until then,
  lead with the cases that rest on dated news pages: Noodi, BioParts, Tampere, the Polish list.

### 9. "What does this cost at 1,000 clients, and what breaks?" — ANSWERED
- Best honest answer: about $0.01 per building per research question, so $10 per 1,000 buildings. A country's forward list takes
  about an hour to set up. What breaks is listed: register rate limits, pages that need rendering, duplicate buildings (Norway),
  and the second reading, which is the slow step.
- Limit to say out loud: the model that was meant to replace the second reading failed its bar (73% against 90%).
- Backed by: `PIPELINE.md` ("Scale, in one list"), `demos/rulebook/index.html` rule 2.

### 10. "What happens when a rule fails?" — ANSWERED
- Best honest answer: it stays on the page, marked red, and is not used for forecasts. The first furniture window was replaced
  only after the new one passed its own locked test, and it stays in the registry as superseded. The re-tender window (1 of 4)
  and the Polish bar (38% against 50%) are shown as fails. A fifth signal, "a failed tender comes back", missed its line (1.33
  against 1.5) and was not admitted.
- Limit to say out loud: the furniture window is still marked "hypothesis" in the registry until 20 more calls are scored.
- Backed by: `demos/rulebook/index.html` (rules 4, 6, 7, 11), `sources/failed_tender/RESULTS.md`, `schema/signal_types.yaml` line 61.

## B. Logic holes: where the words say more than the test showed

1. **Noodi is called a hit, but it helped set the rule.** `demos/results/index.html` line 168: "Green: a hit. Seen 593 days
   ahead. The call fell inside the tested window." `README.md` line 9 puts Noodi and the locked test in one breath.
   `NIGHT_RESULTS.md` lines 10–11 and 35 say Noodi is "a practice building, not proof" and "helped fit the window". Also the
   rule did not exist on 7 May 2024; the light would have been green 296 days ahead, not 593.
   Smallest fix: "Green: worked example. The news was public 593 days ahead; the rule, set later, puts the call inside its window."

2. **"Locked in git before its test" leaves out that the test was swapped.** `README.md` line 9; `demos/results/index.html`
   line 191 ("purchases the rule had never seen"). The first plan was to score the new window on calls after 29 Nov 2026. Two
   minutes later a second plan scored it on 32 purchases already in the repo (`demos/redteam_report.md` B9). Not fitted on them,
   but not new either.
   Smallest fix: "locked in git, then tested the same night on 32 older purchases it was not fitted on; the test on new calls is open."

3. **22 of 32 has no baseline.** `README.md` lines 9 and 31. The comparison is the team's own failed, shorter window.
   Smallest fix: add "5 fell after opening and 5 earlier than a year before" (see question 5).

4. **"Can be seen coming" was measured looking back.** `README.md` line 12, `sources/README.md` line 16,
   `demos/results/index.html` line 246. The test started from 120 known tenders and searched for an earlier page. Nobody counted
   how many such pages lead to no tender. And 10 of the 31 are earlier contract rounds, which Viran tracks already.
   Smallest fix: "For about one tender in four, the reason was on a public page at least 90 days earlier (found looking back from the tender)."

5. **The Polish control group proves less than it seems.** `demos/rulebook/index.html` line 168: "Projects not funded will
   not." `sources/README.md` lines 172–175. A project with no grant has no grant number to print, so 1 of 155 is close to
   certain by construction. It shows the match is clean. It does not show that funded hospitals buy more, or sooner, than they
   would have anyway; no such baseline was run.
   Smallest fix: "The match is exact: 1 of 155 unfunded rows matched, and it was funded six weeks later. Whether funded hospitals tender more than usual was not tested."

6. **"It runs on its own" is not "it works".** `README.md` line 13, `demos/results/index.html` line 268. None of the 251 is
   scored. The one scored replay of this pipeline was right 1 time in 20. 63 of the 251 are Croatian grant forecasts from a
   different recipe, and 19 of the 86 Finnish ones come from fetchers added after the rule was fixed.
   Smallest fix: "It writes forecasts on its own: 251 written, none scored yet; a replay from a year ago was right once in 20."

7. **The proof wall says "the day the signal was public"; for most rows that is not what the date is.** `README.md` line 25,
   `demos/proof_wall/index.html` line 106 ("Every case we can prove"). In `demos/proof_wall/data.json`, 53 of 94 rows are dated
   by a grant decision or a project start, not by the day a page went online; `sources/README.md` lines 146–147 says some pages
   appeared later. The wall sorts longest lead first, so the first row a judge sees is a 4,400-day lead (a 2014 waterworks
   statement and a 2026 tender). Twelve years is not a forecast.
   Smallest fix: "90 cases: the date of the grant, project or page, and the day the tender came", and sort by tender date or
   put the dated-news cases first.

8. **"The framework holds on data" covers half the sample.** `sources/README.md` line 8. 60 of 120 tenders state no reason at
   all. Of the 60 that do, 52 fit four wide boxes, and Intent was named once. No other framework was compared.
   Smallest fix: "Of 120 random tenders, 60 state a reason; 52 of those fit one of the four families."

## C. Broken things a judge would hit

Link check (scripted, 29 Nov about 09:05 UTC):
- `README.md`: 15 relative links, all point to files that exist. 15 file names in code marks, all exist.
- `sources/README.md`: 1 relative link (`framework.jpg`), exists. 43 file names in code marks; **2 do not exist as written**:
  - line 278: `money_traces.json`. The file is `sources/results/money_traces.json` (the rest of the page writes `results/...`).
  - line 279: `visibility/traces.json`. The file is `sources/results/visibility/traces.json`.
- External links (TED docs, EUR-Lex, Kohesio, Luja, University of Oulu) were not opened.

Text leftovers in the four demo pages (grep for TODO, lorem, undefined, NaN, FIXME, TBD, placeholder, `{{`):
- None. The only matches are the word "Nano" and null checks inside scripts. The proof wall's inline data has no NaN or undefined.
- None of the four pages has a broken relative link: they have no relative links at all. File names such as `NIGHT_RESULTS.md`
  and `PIPELINE.md` are plain text there, so a judge cannot click through from a demo page to its source file.

Other things a judge would trip over:
- **Proof wall, missing tender links.** `README.md` line 25 promises "the quote and both links". 22 hit rows have no tender link
  (the page shows "no direct link saved"): all four BioParts tenders, the Oulu hydrogen row and 17 visibility rows. BioParts is
  the lead grant case.
- **Proof wall, row count.** The headline says 90 cases; the table says "Showing 94 of 94 rows" (91 hits, one of them the Polish
  list as a single row, plus 3 open forecasts). Not wrong, but it reads as a mismatch.
- **Results page, sheet count.** `demos/results/index.html` line 136 says "Seven results"; the page has eight sheets (0 to 7)
  and `README.md` line 24 says "eight". Sheet 7 says "Five things failed"; `README.md` item 6 lists six.
- **Two files disagree** (seen in passing, not recomputed): `PIPELINE.md` step 4 says completion dates were checked on "85
  buildings ... 60 within 3 months"; `NIGHT_RESULTS.md` row D1 says 61 of 88.

## D. What to lead with, and what to stop saying

Lead with:
1. The grant number: a funding list published on 10 Mar 2025, 102 funded hospitals, 39 with tenders printing the number,
   matched by code, none before the list, and the 50% bar shown as missed.
2. The way of testing: rule in git first, one run, the fail shown next to the pass (first window 11 of 50, re-tender 1 of 4,
   failed-tender signal not admitted, replay 1 right in 20).
3. BioParts: a public page lists seven instruments, four tendered naming the grant, three written down as forecasts that will
   score themselves.

Stop saying: "about one tender in four can be seen coming". It was found looking back from the tender, a third of it is contract
rounds Viran already tracks, and no page was checked by a person. Say "for about one in four, the reason was already on a public
page".
