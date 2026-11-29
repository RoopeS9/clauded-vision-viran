# Clauded Vision: win before the tender drops

Predict public tenders before they are published, from the public traces a project leaves, with every claim checked against its source. Built for Viran's challenge at the Prompt Strategy Hackathon (Nov 2026).

**Foresee → Collect → Match → Qualify:** we add the step before Viran's pipeline, and a trustworthy way to test any signal idea.

- **What we found:** a building's stated completion date tells you when its furniture is bought (in Finland about a year before completion: pre-registered round 2 put 3 of 4 dated calls inside the frozen window), but most buildings never publish a named furniture call, so the buying route matters as much as the date. See [`cases/heldout/RESULTS.md`](cases/heldout/RESULTS.md).
- **How we test a signal:** rules frozen in git before outcomes, held-out cases picked by announcement only, placebo baselines, misses shown. Try it: [`SIGNAL_LAB.md`](SIGNAL_LAB.md).
- **Live page:** type a project, watch it find, read, check, predict and decide: [`live/README.md`](live/README.md).
- **Start here:** [`HANDOFF.md`](HANDOFF.md) for decisions, verified numbers with sources, and how to run everything. Rules and checks: [`schema/README.md`](schema/README.md), [`VERIFY.md`](VERIFY.md).

```bash
pip install -r requirements.txt fastapi uvicorn
python -m pytest -q tests live/tests eval_v3/tests eval_intl/tests forecasts/tests sources/tests
python verify.py
python signal_lab.py signals/st01_furniture.yaml --dataset <path>/data/notices.parquet
```
