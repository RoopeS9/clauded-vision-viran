"""onboard_industry.py: a new playbook must carry every field the live page reads (dry run, no API call)."""
import copy
import json
import os
import subprocess
import sys

import yaml

import industry as ind

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import onboard_industry as oi  # noqa: E402


def dry(*extra):
    return subprocess.run([sys.executable, os.path.join(ROOT, "onboard_industry.py"), "--dry-run", "--id", "modular_buildings", "--name",
                           "Modular and temporary buildings", "--positions", "module_seller", *extra], capture_output=True, text=True, env={**os.environ, "ANTHROPIC_API_KEY": ""})


def test_dry_run_needs_no_key_and_validates_a_stub(tmp_path):
    r = dry()
    assert r.returncode == 0, r.stdout + r.stderr
    assert "no API call" in r.stdout and "validation of the stub: PASS" in r.stdout and "live-page fields missing: none" in r.stdout
    assert "I11" in r.stdout                         # the broken copy is refused for missing live fields


def test_dry_run_never_writes_into_industries():
    before = sorted(os.listdir(os.path.join(ROOT, "industries")))
    dry()
    assert sorted(os.listdir(os.path.join(ROOT, "industries"))) == before


def stub():
    class A:
        id, name, positions, notes, cpv = "modular_buildings", "Modular and temporary buildings", "module_seller", "", ""
    positions = yaml.safe_load(open(os.path.join(ROOT, "industries", "positions.yaml")))
    return oi.stub_draft(A, positions)


def test_stub_is_ready_for_the_live_page_and_a_page_run_accepts_it():
    d = stub()
    schema = json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))
    assert [f for f in oi.validate_draft(d, schema) if f.level == "FAIL"] == []
    assert d["status"] == "draft" and all(c["status"] == "hypothesis" for p in d["positions"] for f in p["families"] for c in f["clocks"])
    cfg = ind.live_config(d)                          # the pipeline accepts an unsaved draft dict
    assert cfg["status"] == "draft" and ind.load_profile(d)["cpv_divisions"] == [d["cpv_divisions"][0]]
    assert ind.public_info(d)["notice"].startswith("Draft playbook: hypothesis clocks")


def test_every_field_the_page_reads_is_checked():
    schema = json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))
    for path in [["live"], ["product_match"], ["live", "title"], ["live", "label"], ["live", "predicted_cpv_division"], ["live", "route_cpv"],
                 ["live", "buyer_country"], ["live", "completion_signal"], ["live", "construction_signal"], ["live", "profile"],
                 ["live", "profile", "runway_months"], ["live", "profile", "min_stage_for_green"]]:
        d = stub()
        node = d
        for k in path[:-1]:
            node = node[k]
        del node[path[-1]]
        fails = [f for f in oi.validate_draft(d, schema) if f.level == "FAIL"]
        assert fails, f"deleting {'.'.join(path)} was not caught"
    d = stub()
    d["product_match"] = {"cpv_prefixes": [], "title_words": []}
    assert oi.check_live_fields(d)
    d = stub()
    d["product_match"]["cpv_prefix"] = ["44"]        # a typo is refused, not ignored
    assert any(f.level == "FAIL" for f in oi.validate_draft(d, json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))))


def test_prompt_and_schema_tell_the_model_about_the_page_fields():
    assert "product_match" in oi.SYSTEM and "live.profile" in oi.SYSTEM and "live.route_cpv" in oi.SYSTEM
    schema = json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))
    req = oi.onboarding_schema(schema)["required"]
    assert "live" in req and "product_match" in req
    assert "live" not in schema["required"]            # older playbooks without them still validate


def test_reviewed_example_playbooks_in_the_prompt_carry_the_fields():
    for name in ("furniture", "lab_equipment"):
        assert ind.missing_live_fields(yaml.safe_load(open(os.path.join(ROOT, "industries", f"{name}.yaml")))) == []
