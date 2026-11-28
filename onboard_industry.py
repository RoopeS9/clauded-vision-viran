#!/usr/bin/env python3
"""Draft a playbook for a new industry from our two reviewed examples (few-shot), then check it.

The draft is always status 'draft' with every clock a 'hypothesis' unless it copies a calibrated
registry lag exactly. verify.py refuses to score hypothesis clocks, and a person must review the
draft and the customer questions before it serves anyone.

Usage:
    python onboard_industry.py --id modular_buildings --name "Modular and temporary buildings" \
        --positions module_seller \
        --notes "Rental and sale of modular classrooms, daycare and office units to municipalities"
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys

import anthropic
import jsonschema
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
MODEL = "claude-opus-5-5"


def load_env() -> None:
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def output_schema(full: dict) -> dict:
    """The structured-output version of industry.schema.json: same shape, without keywords the format may not enforce."""
    s = copy.deepcopy(full)

    def strip(node):
        if isinstance(node, dict):
            for k in ("$schema", "$id", "pattern", "minItems", "maxItems", "format"):
                node.pop(k, None)
            for v in node.values():
                strip(v)
        elif isinstance(node, list):
            for v in node:
                strip(v)
    strip(s)
    return s


SYSTEM = """You design playbooks that predict public tenders before they are published, for one industry and \
one or more supply-chain positions. A playbook says, for each position, which of four signal families creates \
demand (money, change, expiry, intent), WHEN the target tender is expected relative to an anchor date (a clock), \
how to check the buyer's buying route (open call, framework, DPS), and what the supplier does at yellow and green.

Rules:
- Use only signal ids from the registry below. Use only positions from the positions catalogue.
- Every position lists all four families exactly once. A used family has at least one signal and one clock. \
An unused family has none, and its 'why' says why it doesn't create demand for this position.
- Clocks are months relative to the anchor; negative means before it. Mark every clock status "hypothesis" and \
say in 'source' what would calibrate it. The only exception: you may copy a registry lag marked calibrated \
exactly (same signal, same anchor, same window) with status "calibrated".
- If the framework route loops back to expiry, the expiry family must be used.
- Prefer few, well-argued signals over many. Be concrete about what this position actually wins.
- customer_questions: what we must ask a new customer before the playbook can run for them.
- status is "draft"."""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--positions", required=True, help="comma-separated ids from industries/positions.yaml")
    ap.add_argument("--notes", default="", help="what the customer sells, to whom, anything known")
    args = ap.parse_args(argv)
    load_env()

    read = lambda p: open(os.path.join(ROOT, p)).read()
    schema = json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))
    user = f"""<signal_registry>
{read('schema/signal_types.yaml')}
</signal_registry>

<positions_catalogue>
{read('industries/positions.yaml')}
</positions_catalogue>

<example_playbook name="furniture">
{read('industries/furniture.yaml')}
</example_playbook>

<example_playbook name="lab_equipment">
{read('industries/lab_equipment.yaml')}
</example_playbook>

Draft the playbook for this industry.
id: {args.id}
name: {args.name}
positions: {args.positions}
notes: {args.notes}"""

    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": output_schema(schema)}},
        system=SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    if resp.stop_reason in ("refusal", "max_tokens"):
        print(f"stopped: {resp.stop_reason}", file=sys.stderr)
        return 1
    draft = json.loads(next(b.text for b in resp.content if b.type == "text"))

    # Guardrails in code, not in the prompt: a machine draft is never 'reviewed'.
    draft["status"] = "draft"
    jsonschema.validate(draft, schema)

    path = os.path.join(ROOT, "industries", f"{draft['id']}.yaml")
    with open(path, "w") as f:
        f.write(f"# DRAFT written by onboard_industry.py ({MODEL}). Review every clock and question before use.\n")
        yaml.safe_dump(draft, f, sort_keys=False, allow_unicode=True, width=120)
    print(f"wrote {os.path.relpath(path, ROOT)}")

    sys.path.insert(0, ROOT)
    import verify
    reg = yaml.safe_load(open(os.path.join(ROOT, "schema", "signal_types.yaml")))
    positions = yaml.safe_load(open(os.path.join(ROOT, "industries", "positions.yaml")))
    findings = verify.check_industry(draft, reg, positions, schema)
    for f in findings:
        print(f)
    return 1 if any(f.level == "FAIL" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
