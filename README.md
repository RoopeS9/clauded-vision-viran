# Clauded Vision: win before the tender drops

Predict public tenders before they are published, from the public traces a project leaves, with every claim checked against its source. Built for Viran's challenge at the Prompt Strategy Hackathon (Nov 2026).

**Foresee → Collect → Match → Qualify:** we add the step before Viran's pipeline.

- Start with [`HANDOFF.md`](HANDOFF.md): decisions, verified numbers, build list, how to run.
- Rules and checks: [`schema/README.md`](schema/README.md), [`VERIFY.md`](VERIFY.md).

```bash
pip install -r requirements.txt
python -m pytest -q tests
python verify.py
```
