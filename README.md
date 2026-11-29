# Clauded Vision: win before the tender drops

Predict public tenders before they are published, from the public traces a project leaves, with every claim checked against its source. Built for Viran's challenge at the Prompt Strategy Hackathon (Nov 2026).

**Foresee → Collect → Match → Qualify:** we add the step before Viran's pipeline, and a trustworthy way to test any signal idea.

## What we found

**New here:** tenders print their grant's number or name, so a funding list published today can be matched to the tenders that follow, by code, in any EU country.

**Earlier than the buyer's own notices:** for the three flagship cases below (Noodi, the Oulu grant, the Tampere imaging grant) neither buyer published a prior information notice about the purchase in Finland's register or on the EU portal; the first notice of any kind was the tender itself ([`sources/results/prior_notice_check.md`](sources/results/prior_notice_check.md)).

1. **A building tells you its shopping date.** Noodi's builder said on 7 May 2024 it would be ready in summer 2026; the lab-furniture call came 593 days later (a worked case: it helped shape the rule). The rule "furniture is bought in the year before the building opens" was locked in git before its test and then caught 22 of 32 purchases: 5 came after opening and 5 more than a year before. Our first rule caught 8 of the same 32.
2. **A grant tells you the shopping list.** The University of Oulu's grant page lists seven lab instruments; four have been tendered, each tender naming the grant, and three are registered as forecasts. Across Finland, for 22 of 263 lab-equipment calls a public page gives a grant or project date at least 90 days before the tender (11 with the page's own date confirmed, 11 dated by the project's start). A check of 12 more funded Finnish projects found 2 already tendered with the project's name in the tender (139 and 225 days after the funding news) and 10 not yet tendered: a watch list a supplier can use today ([`sources/fi_grants/WATCH.md`](sources/fi_grants/WATCH.md)).
3. **The same shows in another country.** Poland's health ministry listed 102 funded hospital projects in March 2025; 39 then published tenders that print the grant's number, the first about four months after the list, none before it. (Our 50% bar was not met.)
4. **For about one tender in four, the reason was already on a public page.** Looking back from 120 random tenders, 31 had a public page, found by a machine and checked word for word, that showed the cause at least 90 days earlier: 11 grants, 10 buildings or projects, 10 earlier rounds of the same contract. Without the earlier rounds, which a tender feed already holds, 21 of 120 were visible from sources outside the feed.
5. **It runs on its own, and is not yet scored.** From construction notices alone the pipeline wrote 86 Finnish furniture forecasts with no person in the loop, and the same recipe was adapted to Sweden and Norway. All 251 forecasts sit in one ledger; a script marks each right or wrong as the tenders appear. None is scored yet. The replay in item 6 says most furniture forecasts will end with no public call to check them against; grant forecasts can be checked, because the tender prints the grant.
6. **What did not hold, shown:** our first furniture window was too early (11 of 50); an international hospital test could not run; two grant-number tests had too few cases; for 21 of 25 test buildings no public record shows how the furniture was bought; and a replay of the system as it could have run a year ago (notice dates only) was confirmed right once, early twice and missed 17 times, mostly because those buildings never published a named furniture call ([`forecasts/REPLAY.md`](forecasts/REPLAY.md)).

## Where to look

| File | What |
|---|---|
| [`WRITEUP.md`](WRITEUP.md) | the short write-up: the idea, three dated cases, what is new, what failed |
| [`NIGHT_RESULTS.md`](NIGHT_RESULTS.md) | every result in one plain sentence, with its count, whether the rule was fixed before the test, and where the data lives |
| [`forecasts/FORECASTS.md`](forecasts/FORECASTS.md) | forecast cards: what we saw, what we say, the rule and its arithmetic, and the same-day check that nothing is published yet |
| [`forecasts/ledger.json`](forecasts/ledger.json) | all open forecasts; `python -m forecasts.ledger score` scores them |
| [`sources/README.md`](sources/README.md) | the four reasons a buyer buys, checked on data; how a new source gets defined; the grant tests |
| [`demos/results/`](demos/results/) | eight one-page result sheets with a traffic light each: how it works, the worked case, the tested window, grants, Poland, how much of the market is visible, the forecast ledger, what failed |
| [`demos/pitch/`](demos/pitch/), [`demos/dots/`](demos/dots/) | the click-through pitch (with a saved run of the live page) and the results as dots: one sentence and one picture each |
| [`demos/proof_wall/`](demos/proof_wall/) | 90 dated cases in 20 countries on one page: the day the signal was public, the day the tender came, the quote and both links |
| [`demos/rulebook/`](demos/rulebook/) | every rule as one card: when we see, we say, because, how it tested, the knob to tune, the file it lives in |
| [`demos/supplier/`](demos/supplier/), [`demos/explainer_grant/`](demos/explainer_grant/) | what a supplier does when a light turns green (two worked examples); one grant traced step by step |
| [`PIPELINE.md`](PIPELINE.md) | one row per step: who does it (model or code), sources, schema, check, cost, what changes for a new industry or country |
| [`HANDOFF.md`](HANDOFF.md), [`SIGNAL_LAB.md`](SIGNAL_LAB.md), [`VERIFY.md`](VERIFY.md) | decisions and verified numbers; how a signal idea is backtested; the 21 checks |

**How we test a signal:** rules frozen in git before outcomes, held-out cases, placebo baselines, every quote matched word for word against its page, misses shown. A read-only check of every headline number is in [`demos/redteam_report.md`](demos/redteam_report.md).

**What "hand check" means here:** "Hand check", "read by hand" and "second reading" in this repository mean a second, row-by-row reading by an AI session, separate from the automated run, from each row's quote, event and link. No team member re-opened the pages.

```bash
pip install -r requirements.txt fastapi uvicorn
python -m pytest -q tests live/tests eval_v3/tests eval_intl/tests forecasts/tests sources/tests
python verify.py
python signal_lab.py signals/st01_furniture.yaml --dataset <path>/data/notices.parquet
```
