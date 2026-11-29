"""The industry parameter of the live page: furniture stays byte-for-byte what it was, other industries read their yaml."""
import base64
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

import pytest
import yaml

import app as live_app
import build_cache
import industry as ind
import io_live
import pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUTH = {"Authorization": "Basic " + base64.b64encode(b"judge:secret").decode()}
sys.path.insert(0, ROOT)
import buying_route as br  # noqa: E402

# the cases that carry hindsight were built with --case/--prediction; older caches did not record which
OLD_HINDSIGHT = {"noodi": ("cases/noodi_research_hub.json", "pre_noo_furniture_st02"),
                 "ikaalinen": ("cases/ikaalinen_school.json", "pre_ika_furniture")}


def client():
    from fastapi.testclient import TestClient
    return TestClient(live_app.create_app())


def events(text):
    out = []
    for block in text.strip().split("\n\n"):
        ev, data = block.split("\n", 1)
        out.append((ev[7:], json.loads(data[6:])))
    return out


def result_of(project, industry=None):
    params = {"project": project, "mode": "replay", **({"industry": industry} if industry else {})}
    return events(client().get("/api/run", params=params, headers=AUTH).text)[-1][1]


def cache_files():
    return sorted(glob.glob(os.path.join(live_app.CACHE_DIR, "*.json")))


def rebuild(run):
    m = run["meta"]
    case_file, pred = (m.get("case_file"), m.get("prediction")) if m.get("case_file") else OLD_HINDSIGHT.get(m["id"], (None, None))
    return build_cache.build(m["id"], m["title"], m["project"], m["buyer"], dt.date.fromisoformat(m["made_as_of"]),
                             [os.path.join(ROOT, p) for p in m["evidence_files"]], os.path.join(ROOT, m["route_file"]),
                             os.path.join(ROOT, case_file) if case_file else None, pred, m.get("industry", "furniture"))


def canon(events_):
    return sorted(json.dumps(e, sort_keys=True, ensure_ascii=False) for e in events_)   # read steps finish in thread order


# ---------- furniture is unchanged ----------

@pytest.mark.parametrize("path", [p for p in cache_files() if json.load(open(p))["meta"].get("industry", "furniture") == "furniture"],
                         ids=lambda p: os.path.basename(p))
def test_furniture_cache_rebuilds_to_the_committed_numbers(path):
    """Rebuild every committed furniture run with the industry-aware pipeline: the same events and the same result, field for field.
    The only difference allowed is the new `result.industry` block that says which playbook ran."""
    run = json.load(open(path))
    again = rebuild(run)
    new = dict(again["result"])
    info = new.pop("industry")
    assert info["id"] == "furniture" and info["status"] == "reviewed" and "notice" not in info
    assert new == {k: v for k, v in run["result"].items() if k != "industry"}
    assert canon(again["events"]) == canon(run["events"])
    for k in ("light", "window", "quote_check"):
        assert again["result"][k] == run["result"][k]
    assert len(again["result"]["quotes"]) == len(run["result"]["quotes"])


def test_furniture_replay_numbers_are_the_recorded_ones():
    """The numbers the page shows for the five furniture runs: window, light, quotes verified / total, quotes shown, route.
    Windows re-pinned on 29 Nov 2026 when window v2 (completion - 12..0 months) became the registry's FI furniture window; the earlier
    pins (8..17: ikaalinen 2025-06-30..2026-03-30, kokkola 2026-11-30..2027-08-30, mankala 2026-08-31..2027-05-31, noodi 2025-03-31..
    2025-12-31, pirha 2026-10-31..2027-07-31) are retired. Lights, quotes and routes did not move."""
    pinned = {"ikaalinen": ("2025-11-30", "2026-11-30", "green", 23, 23, 4, "UNCLEAR"), "kokkola": ("2027-04-30", "2028-04-30", "green", 15, 17, 5, "DPS"),
              "mankala": ("2027-01-31", "2028-01-31", "green", 24, 24, 3, "UNCLEAR"), "noodi": ("2025-08-31", "2026-08-31", "yellow", 20, 20, 3, "FRAMEWORK"),
              "pirha": ("2027-03-31", "2028-03-31", "green", 9, 9, 2, "OPEN")}
    for cid, want in pinned.items():
        res = result_of(cid)
        got = (res["window"]["earliest"], res["window"]["latest"], res["light"], res["quote_check"]["verified"], res["quote_check"]["total"],
               len(res["quotes"]), res["buying_route"]["route"])
        assert got == want, cid
        assert res["industry"]["id"] == "furniture" and "notice" not in res["industry"]


def test_default_industry_is_furniture_and_unknown_is_refused():
    c = client()
    assert result_of("noodi")["industry"]["id"] == "furniture"
    r = c.get("/api/run", params={"project": "noodi", "mode": "replay", "industry": "nope"}, headers=AUTH)
    assert r.status_code == 400
    r = c.get("/api/run", params={"project": "noodi", "mode": "replay", "industry": "../../etc/passwd"}, headers=AUTH)
    assert r.status_code == 400
    r = c.get("/api/run", params={"project": "noodi", "mode": "replay", "industry": "positions"}, headers=AUTH)   # a yaml in industries/ that is not a playbook
    assert r.status_code == 400


# ---------- the second industry: Noodi lab equipment ----------

def test_noodi_lab_replay_matches_the_case_file_prediction():
    case = json.load(open(os.path.join(ROOT, "cases", "noodi_research_hub.json")))
    p = next(p for p in case["predictions"] if p["id"] == "pre_noo_labequip_st02")
    res = result_of("noodi", "lab_equipment")
    assert res["project"] == "Noodi Research Hub" and res["made_as_of"] == "2024-05-07"
    assert (res["window"]["earliest"], res["window"]["latest"]) == (p["window"]["earliest"], p["window"]["latest"]) == ("2025-11-30", "2026-08-31")
    assert "0..9 months" in res["window"]["basis"] and "(FI window)" not in res["window"]["basis"]
    assert res["light"] == "yellow" and "too early" in res["light_reason"]
    assert res["quote_check"]["verified"] == res["quote_check"]["total"] > 0
    assert res["industry"]["id"] == "lab_equipment" and res["industry"]["status"] == "draft"
    assert res["industry"]["notice"].startswith("Draft playbook: hypothesis clocks")
    assert "lab equipment" in " ".join(res["caveats"]) and "does not apply" in " ".join(res["caveats"])
    assert res["profile"] == "sup_demo_lab_equipment_fi"
    # the route was fetched for CPV 38 as of the prediction date, not later
    assert res["buying_route"]["as_of"] == "2024-05-07" and res["buying_route"]["route"] == "OPEN"


def test_noodi_lab_hindsight_is_the_nine_tenders():
    res = result_of("noodi", "lab_equipment")
    hs = res["hindsight"]
    refs = hs["matched_notice_refs"]
    dates = [re.search(r"_(\d{4})(\d{2})(\d{2})$", r).groups() for r in refs]
    dates = ["-".join(d) for d in dates]
    assert len(refs) == 9 and hs["first_published_at"] == "2026-03-17" == min(dates) and hs["lead_days"] == 679
    inside = [d for d in dates if res["window"]["earliest"] <= d <= res["window"]["latest"]]
    after = [d for d in dates if d > res["window"]["latest"]]
    assert (len(inside), len(after)) == (7, 2)
    assert hs["status"] == "hit"


def test_lab_run_does_not_leak_into_furniture_and_back():
    fur, lab = result_of("noodi"), result_of("noodi", "lab_equipment")
    assert fur["window"] != lab["window"] and fur["light"] == lab["light"] == "yellow"
    assert fur["industry"]["id"] == "furniture" and "notice" not in fur["industry"]
    # asking for lab equipment never serves a furniture run, and the other way round
    assert events(client().get("/api/run", params={"project": "ikaalinen", "mode": "replay", "industry": "lab_equipment"}, headers=AUTH).text)[0][0] == "error"
    assert events(client().get("/api/run", params={"project": "noodi_lab", "mode": "replay"}, headers=AUTH).text)[0][0] == "error"


def test_status_lists_industries_and_tags_cases():
    st = client().get("/api/status", headers=AUTH).json()
    by_id = {i["id"]: i for i in st["industries"]}
    assert st["default_industry"] == "furniture" and st["industries"][0]["id"] == "furniture"
    assert by_id["furniture"]["status"] == "reviewed" and "notice" not in by_id["furniture"]
    assert by_id["lab_equipment"]["status"] == "draft" and by_id["medical_equipment"]["status"] == "draft"
    assert "modular_buildings" not in by_id and "positions" not in by_id      # no `live` block, so the page cannot run them
    tags = {c["id"]: c["industry"] for c in st["cases"]}
    assert tags["noodi_lab"] == "lab_equipment" and tags["noodi"] == tags["ikaalinen"] == "furniture"


# ---------- the yaml is what the pipeline reads ----------

def rec(pub="2025-01-01", date="2026-06-30"):
    return {"evidence": {"id": "e", "published_at": pub, "date_basis": "in_document", "url": "u", "title": "t"},
            "milestones": [{"stage": "expected_completion", "date": date, "quote": "q"}]}


def test_window_rule_follows_the_industry_yaml():
    reg = pipeline.load_registry()
    for iid, lag in (("furniture", (0, 12)), ("lab_equipment", (0, 9)), ("medical_equipment", (0, 9))):
        cfg = ind.live_config(iid)
        w = pipeline.predict_window([rec()], dt.date(2025, 6, 1), reg, cfg["buyer_country"], cfg["predicted_cpv_division"],
                                    cfg["completion_signal"], cfg["construction_signal"])
        assert w["lag"] == lag, iid


def run_synthetic(industry, route=None, as_of=dt.date(2025, 9, 1), tmp=None):
    page = "Koulu valmistuu syksyllä 2026."
    snap = os.path.join(tmp, "s.txt")
    open(snap, "w").write(page)
    ev = {"id": "ev1", "url": "https://x.example/p", "title": "Page", "published_at": "2025-06-16", "date_basis": "in_document", "snapshot": snap,
          "excerpt": page, "excerpt_en": "", "facts": []}
    r = {"evidence": ev, "about_project": True,
         "milestones": [{"stage": "expected_completion", "date": "2026-11-30", "date_is_forecast": True, "quote": page}]}
    route = route or {"verdict": "OPEN", "action": "Expect an open call.", "as_of": "2025-09-01", "own_frameworks_or_dps": [],
                      "joint_frameworks_naming_buyer": [], "procurement_plans": [], "past_open_calls": [], "central_routes_available": []}
    out = list(pipeline.run_pipeline("P", "Buyer", None, as_of, finder=lambda p, b, u: (b, [{"url": ev["url"], "title": "Page", "published_at": None}]),
                                     reader=lambda s, p, b: r, router=lambda b, a: route, industry=industry))
    return out[-1]["result"]


def test_industry_changes_window_text_and_profile_only(tmp_path):
    fur, lab = run_synthetic("furniture", tmp=str(tmp_path)), run_synthetic("lab_equipment", tmp=str(tmp_path))
    assert fur["window"]["basis"].endswith("minus 0..12 months (FI window)")
    assert lab["window"]["basis"].endswith("minus 0..9 months")
    assert "furniture" in fur["supplier_action"] or fur["light"] != "green"
    assert fur["profile"] == "sup_demo_furniture_fi" and lab["profile"] == "sup_demo_lab_equipment_fi"
    with pytest.raises(ind.UnknownIndustry):
        run_synthetic("modular_buildings", tmp=str(tmp_path))


def test_supplier_action_and_st09_use_the_industry_label(tmp_path):
    fw = {"verdict": "FRAMEWORK", "action": "A framework covers this.", "as_of": "2025-09-01", "own_frameworks_or_dps": [{"date": "2024-01-01", "kind": "framework", "title": "x"}],
          "joint_frameworks_naming_buyer": [], "procurement_plans": [], "past_open_calls": [], "central_routes_available": []}
    # a date that makes the light green, so ST09 has something to cap
    res = run_synthetic("lab_equipment", fw, as_of=dt.date(2026, 5, 1), tmp=str(tmp_path))
    assert res["light"] == "yellow" and "for lab equipment (ST09)" in res["light_reason"]
    res_f = run_synthetic("furniture", fw, as_of=dt.date(2026, 1, 1), tmp=str(tmp_path))
    assert "for furniture (ST09)" in res_f["light_reason"]
    assert pipeline.supplier_action("green", "B", (dt.date(2026, 1, 1), dt.date(2026, 2, 1)), None, "lab equipment").startswith("Act now: contact B about lab equipment")
    assert pipeline.supplier_action("green", "B", (dt.date(2026, 1, 1), dt.date(2026, 2, 1)), None).startswith("Act now: contact B about furniture")


def test_product_match_furniture_is_buying_routes_is_product():
    notices = [{"titleFi": t, "cpvCodes": c} for t, c in [
        ("Koulun kalusteet", "39100000"), ("Siivousvälineet", "39800000 39830000"), ("Siivousvälineet ja huonekalut", "39800000"),
        ("Möbler till skolan", ""), ("Lab furniture", "39151000 38000000"), ("Office FURNITURE", None), ("Sisustuspalvelut", "79000000"),
        ("Kitchen", "39711000"), ("", "39131100"), (None, "39000000"), ("Irtokalusteet", "45000000"), ("Tietokoneet", "30200000")]]
    for n in notices:
        assert ind.product_match(n, "furniture") == br.is_product(n, "39"), n
    assert ind.product_match({"titleFi": "x", "cpvCodes": "38000000 38500000"}, "lab_equipment") == br.is_product({"titleFi": "x", "cpvCodes": "38000000"}, "38")
    # medical: devices yes, consumables (3314) excluded
    assert ind.product_match({"titleFi": "x", "cpvCodes": "33111000"}, "medical_equipment")
    assert not ind.product_match({"titleFi": "x", "cpvCodes": "33141000"}, "medical_equipment")


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(ROOT, "industries", "*.yaml"))), ids=os.path.basename)
def test_every_playbook_still_validates(path):
    if path.endswith("positions.yaml"):
        pytest.skip("catalogue")
    import verify
    schema = json.load(open(os.path.join(ROOT, "schema", "industry.schema.json")))
    reg = yaml.safe_load(open(os.path.join(ROOT, "schema", "signal_types.yaml")))
    positions = yaml.safe_load(open(os.path.join(ROOT, "industries", "positions.yaml")))
    doc = yaml.safe_load(open(path))
    assert not [f for f in verify.check_industry(doc, reg, positions, schema) if f.level == "FAIL"]


def test_furniture_yaml_status_and_fields():
    f = yaml.safe_load(open(os.path.join(ROOT, "industries", "furniture.yaml")))
    assert f["status"] == "reviewed" and ind.missing_live_fields(f) == []
    assert ind.public_info("furniture")["status"] == "reviewed"
    lab = ind.live_config("lab_equipment")
    assert lab["status"] == "draft" and yaml.safe_load(open(os.path.join(ROOT, "industries", "lab_equipment.yaml")))["status"] == "reviewed"


def test_live_run_passes_the_industry_to_the_pipeline(monkeypatch):
    seen = {}

    def fake_run(project, buyer, url, today, **kw):
        seen.update(kw)
        yield {"step": "find", "status": "error", "title": "stop", "detail": "", "data": {}, "sources": []}
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("HILMA_API_KEY", "x")
    monkeypatch.setattr(live_app.pipeline, "run_pipeline", fake_run)
    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", lambda: object())
    ev = list(live_app.live_stream("P", "B", "", "lab_equipment"))
    assert seen["industry"] == "lab_equipment" and callable(seen["router"]) and ev
    seen.clear()
    list(live_app.live_stream("P", "B", ""))
    assert seen["industry"] == "furniture"


def test_router_uses_the_industries_cpv(monkeypatch):
    calls = []
    monkeypatch.setattr(br, "check", lambda buyer, cpv, as_of: calls.append((buyer, cpv, as_of)) or {})
    io_live.make_router("38")("Buyer", dt.date(2024, 5, 7))
    io_live.hilma_router("Buyer", dt.date(2024, 5, 7))
    assert [c[1] for c in calls] == ["38", "39"]


def test_find_prompt_names_the_product():
    import types
    seen = []

    class C:
        def __init__(self):
            self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **kw: seen.append(kw) or types.SimpleNamespace(content=[], stop_reason="end_turn")))
    io_live.claude_find(C(), "P", "B", dt.date(2026, 1, 1))
    io_live.claude_find(C(), "P", "B", dt.date(2026, 1, 1), product="lab equipment")
    assert "its furniture will be tendered" in seen[0]["messages"][0]["content"]
    assert "its lab equipment will be tendered" in seen[1]["messages"][0]["content"]


# ---------- the page ----------

def test_page_has_the_selector_and_renders_optional_route_fields_quietly():
    html = open(os.path.join(ROOT, "live", "static", "index.html"), encoding="utf-8").read()
    for needle in ('id="industry"', 'id="indnote"', "Draft playbook: hypothesis clocks", "industry });", "function extraBlock", '["coverage", "Coverage"]', '["retender", "Re-tender"]'):
        assert needle in html, needle
