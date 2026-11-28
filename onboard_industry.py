#!/usr/bin/env python3
"""Draft a playbook for a new industry from our two reviewed examples (few-shot), then check it.

The draft is always status 'draft' with every clock a 'hypothesis' unless it copies a calibrated
registry lag exactly. verify.py refuses to score hypothesis clocks, and a person must review the
draft and the customer questions before it serves anyone.

A playbook is only useful on the live page if it carries what the page reads: a `live:` block (label, CPV division, route CPV,
country, the registry signals that time the window, a supplier profile) and a `product_match:` block (which notices count as the
product). They are in the prompt and in the output schema, and `check_live_fields` refuses a draft that lacks any of them.

Usage:
    python onboard_industry.py --id modular_buildings --name "Modular and temporary buildings" \
        --positions module_seller \
        --notes "Rental and sale of modular classrooms, daycare and office units to municipalities"

    # no API key needed: build the prompt, make a stub draft in the same shape, validate it, write it OUTSIDE industries/
    python onboard_industry.py --dry-run --id modular_buildings --name "Modular and temporary buildings" --positions module_seller
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys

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


def onboarding_schema(full: dict) -> dict:
    """industry.schema.json for a NEW playbook: `live` and `product_match` are optional for the older yamls, required here."""
    s = copy.deepcopy(full)
    s["required"] = list(s["required"]) + [k for k in ("live", "product_match") if k not in s["required"]]
    return s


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
- status is "draft".
- `live` and `product_match` are required, because the live page reads them. live.label is the noun the page uses \
("lab equipment"); live.title is the selector name; live.predicted_cpv_division is the two-digit CPV division the target \
tender sits in; live.route_cpv is the CPV prefix the buying-route check searches (may be longer, e.g. "331"); \
live.buyer_country is the ISO country; live.completion_signal and live.construction_signal name the registry signals that \
time a stated completion date and a construction notice (ST02 and ST01 unless the registry says otherwise). Never put a window \
in `live`: the window comes from the frozen registry. live.profile is a FICTIONAL demo supplier profile (id starting sup_demo_, \
name ending (fictional)): cpv_divisions, regions [country], min_value_eur, runway_months {min, max}, min_stage_for_green L3.
- product_match says which Hilma notices are this product: cpv_prefixes (as specific as the product allows), cpv_is_enough \
(true when a CPV code alone identifies it), exclude_cpv_prefixes (e.g. consumables when selling devices), title_words and \
exclude_title_words (Finnish and English word fragments). Use empty lists, never omit a key.
- Do not set live.status or live.draft_notice."""

REQUIRED_FIELDS_HELP = "live.{title,label,predicted_cpv_division,route_cpv,buyer_country,completion_signal,construction_signal,profile}, product_match.{cpv_prefixes|title_words}"


def check_live_fields(draft: dict) -> list[str]:
    """Everything the live page reads that the draft lacks (empty = ready). One definition, shared with live/industry.py."""
    sys.path.insert(0, os.path.join(ROOT, "live"))
    import industry
    return industry.missing_live_fields(draft)


def validate_draft(draft: dict, schema: dict) -> list:
    """Schema (with `live` and `product_match` required), verify.py's playbook checks I01-I10, and the live-page fields."""
    sys.path.insert(0, ROOT)
    import verify
    reg = yaml.safe_load(open(os.path.join(ROOT, "schema", "signal_types.yaml")))
    positions = yaml.safe_load(open(os.path.join(ROOT, "industries", "positions.yaml")))
    findings = list(verify.check_industry(draft, reg, positions, onboarding_schema(schema)))
    for m in check_live_fields(draft):
        findings.append(verify.Finding("FAIL", "I11", f"the live page needs {m}, which this playbook lacks"))
    return findings


def build_prompt(args, read) -> str:
    return f"""<signal_registry>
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


def stub_draft(args, positions: dict) -> dict:
    """What the model would return, as a fixed template: for the dry run, so the pipeline around the model call can be shown without a key.
    Every clock is a hypothesis at the registry's default window; the CPV division is read from the position's contract text."""
    pos = args.positions.split(",")[0].strip()
    contract = positions[pos]["contract"]
    m = re.search(r"CPV (\d{2})", contract)
    div = args.cpv or (m.group(1) if m else "00")
    label = args.name.split(" and ")[0].lower()
    fam = lambda family, used, why, signals=(), clocks=(): {"family": family, "used": used, "why": why, "signals": list(signals), "clocks": list(clocks)}
    clock = lambda sig, anchor, win, src: {"signal": sig, "anchor": anchor, "window_months": win, "status": "hypothesis", "source": src}
    return {
        "id": args.id, "name": args.name, "status": "draft", "description": args.notes or f"STUB (dry run): {args.name}",
        "cpv_divisions": [div],
        "positions": [{
            "position": pos, "sells_to": positions[pos].get("sells_to", "public_buyer") if positions[pos].get("sells_to") in
            ("public_buyer", "main_contractor", "framework_holder", "integrator") else "public_buyer",
            "target": {"what": contract, "cpv_divisions": [div]},
            "families": [
                fam("money", False, "STUB: no dated funding signal assumed."),
                fam("change", True, "STUB: a building project creates the need.", ["ST01", "ST02"],
                    [clock("ST02", "expected_completion", [-9, 0], "STUB: registry default window; to be calibrated"),
                     clock("ST01", "construction_call", [13, 29], "STUB: furniture clock copied as a placeholder; to be calibrated")]),
                fam("expiry", True, "STUB: a framework ending means a re-tender.", ["ST05"], [clock("ST05", "framework_end", [-12, -3], "STUB: to be backtested")]),
                fam("intent", True, "STUB: a plan notice confirms the call.", ["ST10"], [clock("ST10", "plan_published", [0, 12], "STUB: to be calibrated")]),
            ],
            "buying_route": {"check_with": ["Hilma includesFrameworkAgreement / includesDynamicPurcharingSystem"],
                             "none": {"action": "STUB: expect an open call.", "loop_to": "none"},
                             "framework": {"action": "STUB: partner with a holder; predict the re-tender.", "loop_to": "expiry"},
                             "dps": {"action": "STUB: join the DPS.", "loop_to": "none"}},
            "actions": {"yellow": "STUB: watch the project.", "green": "STUB: hand to Viran."},
        }],
        "customer_questions": ["STUB: which regions do you deliver to?", "STUB: which frameworks are you on?"],
        "live": {"title": args.name.split(" and ")[0], "label": label, "predicted_cpv_division": div, "route_cpv": div, "buyer_country": "FI",
                 "completion_signal": "ST02", "construction_signal": "ST01",
                 "profile": {"id": f"sup_demo_{args.id}_fi", "name": f"Demo {label} supplier, Finland (fictional)", "cpv_divisions": [div],
                             "regions": ["FI"], "min_value_eur": 30000, "runway_months": {"min": 1, "max": 6}, "min_stage_for_green": "L3"}},
        "product_match": {"cpv_prefixes": [div], "cpv_is_enough": True, "title_words": [], "exclude_cpv_prefixes": [], "exclude_title_words": []},
    }


def dry_run(args) -> int:
    """No API call. Shows the prompt that would be sent, builds a stub draft, validates it, proves the validation refuses a draft
    that lacks a field the live page reads, and writes the stub to a scratch dir (never to industries/)."""
    import tempfile
    read = lambda p: open(os.path.join(ROOT, p)).read()
    schema = json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))
    positions = yaml.safe_load(read("industries/positions.yaml"))
    if args.positions.split(",")[0].strip() not in positions:
        print(f"unknown position {args.positions!r}; known: {', '.join(positions)}", file=sys.stderr)
        return 1
    prompt = build_prompt(args, read)
    print(f"[dry run] no API call. Prompt: {len(SYSTEM) + len(prompt):,} characters, model {MODEL}; the model must return `live` and `product_match` "
          f"({REQUIRED_FIELDS_HELP}).")
    req = onboarding_schema(schema)["required"]
    print(f"[dry run] required top-level keys in the output schema: {', '.join(req)}")
    draft = stub_draft(args, positions)
    out_dir = os.path.join(tempfile.gettempdir(), "onboard_industry_dry_run")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{args.id}.yaml")
    with open(path, "w") as f:
        f.write("# DRY RUN stub, not a real draft: written by onboard_industry.py --dry-run without an API call.\n")
        yaml.safe_dump(draft, f, sort_keys=False, allow_unicode=True, width=120)
    print(f"[dry run] stub draft written to {path}")
    findings = validate_draft(draft, schema)
    for f in findings:
        print("  ", f)
    ok = not any(f.level == "FAIL" for f in findings)
    print(f"[dry run] validation of the stub: {'PASS' if ok else 'FAIL'}; live-page fields missing: {check_live_fields(draft) or 'none'}")
    broken = copy.deepcopy(draft)
    del broken["live"]["profile"]
    del broken["product_match"]
    bf = [f for f in validate_draft(broken, schema) if f.level == "FAIL"]
    print(f"[dry run] same stub without live.profile and product_match: {len(bf)} FAIL ->")
    for f in bf[:4]:
        print("  ", f)
    return 0 if ok and bf else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--positions", required=True, help="comma-separated ids from industries/positions.yaml")
    ap.add_argument("--notes", default="", help="what the customer sells, to whom, anything known")
    ap.add_argument("--cpv", default="", help="dry run only: two-digit CPV division of the target tender (default: read from the position's contract)")
    ap.add_argument("--dry-run", action="store_true", help="no API call: show the prompt size, make a stub draft, validate it, write it to a scratch dir")
    args = ap.parse_args(argv)
    if args.dry_run:
        return dry_run(args)
    load_env()
    import anthropic

    read = lambda p: open(os.path.join(ROOT, p)).read()
    schema = json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))
    user = build_prompt(args, read)
    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": output_schema(onboarding_schema(schema))}},
        system=SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    if resp.stop_reason in ("refusal", "max_tokens"):
        print(f"stopped: {resp.stop_reason}", file=sys.stderr)
        return 1
    draft = json.loads(next(b.text for b in resp.content if b.type == "text"))

    # Guardrails in code, not in the prompt: a machine draft is never 'reviewed'.
    draft["status"] = "draft"
    draft.get("live", {}).pop("status", None)
    jsonschema.validate(draft, onboarding_schema(schema))
    missing = check_live_fields(draft)
    if missing:
        print("the draft lacks what the live page reads: " + ", ".join(missing), file=sys.stderr)
        return 1

    path = os.path.join(ROOT, "industries", f"{draft['id']}.yaml")
    with open(path, "w") as f:
        f.write(f"# DRAFT written by onboard_industry.py ({MODEL}). Review every clock and question before use.\n")
        yaml.safe_dump(draft, f, sort_keys=False, allow_unicode=True, width=120)
    print(f"wrote {os.path.relpath(path, ROOT)}")

    findings = validate_draft(draft, schema)
    for f in findings:
        print(f)
    return 1 if any(f.level == "FAIL" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
