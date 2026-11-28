# Diagnosis pages

Held-out failures replayed with the same timeline and traffic light as the Noodi case.

| File | Artifact | What |
|---|---|---|
| `early-calls.html` | https://claude.ai/artifact/RLcJa2kWu4NYJgJxYrmVbb | The four round-1 buildings whose furniture call came before the predicted window (Inkeroinen, Vaaranlampi, OYS F, Saari). Three had the light green 4–5 months before the call; Saari is a late signal. |
| `misses.html` | https://claude.ai/artifact/NCTzj5pRDmZYXzqZ4REVRH | Two contrasting misses: Inkeroinen (timing, round 1) and Vanha Vaasa (route: bought through Hansel's DPS by the hospital, not the builder). |

Data: `cases/heldout/score.json`, `cases/heldout/r2/score.json`, the raw case files, and the Hilma eForms notices linked on each page.

Findings to act on (see the HANDOFF build list): score the light ("green with at least 1 month before the call": 9 of 11 visible calls), check both owner and user business IDs in `buying_route.py`, count DPS award notices as purchases, and monitor projects for later statements.
