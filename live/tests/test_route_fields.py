"""The fields the live page takes from buying_route.check(): verdict, verdict_v1, last_purchase (+ the optional coverage, retender)."""
import datetime as dt
import glob
import json
import os

import pytest

import pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V2_ROUTES = sorted(glob.glob(os.path.join(ROOT, "cases", "live", "routes", "route_v2_*.json")))


def run(route, tmp_path, as_of=dt.date(2025, 9, 1), industry="furniture"):
    page = "Koulu valmistuu syksyllä 2026."
    snap = tmp_path / "s.txt"
    snap.write_text(page)
    ev = {"id": "ev1", "url": "https://x.example/p", "title": "Page", "published_at": "2025-06-16", "date_basis": "in_document", "snapshot": str(snap),
          "excerpt": page, "excerpt_en": "", "facts": []}
    rec = {"evidence": ev, "about_project": True,
           "milestones": [{"stage": "expected_completion", "date": "2026-11-30", "date_is_forecast": True, "quote": page}]}
    out = list(pipeline.run_pipeline("P", "Buyer", None, as_of, finder=lambda p, b, u: (b, [{"url": ev["url"], "title": "Page", "published_at": None}]),
                                     reader=lambda s, p, b: rec, router=lambda b, a: route, industry=industry))
    return out[-1]["result"]


@pytest.mark.parametrize("path", V2_ROUTES, ids=os.path.basename)
def test_real_route_files_map_into_the_result(path, tmp_path):
    """Saved buying_route.check() output (route v2): verdict is the route, last_purchase is the first evidence group, and the v1 verdict
    is kept in the route file but never decides anything."""
    route = json.load(open(path))
    assert {"verdict", "verdict_v1", "last_purchase", "action", "as_of"} <= set(route)
    res = run(route, tmp_path)["buying_route"]
    assert res["route"] == route["verdict"] and res["as_of"] == route["as_of"]
    assert res["action"] == route["action"]
    if route["last_purchase"]:
        first = res["evidence"][0]
        n = route["last_purchase"][0]
        assert first["group"] == "evidence behind the verdict" and first["notice"] == n["notice"] and first["date"] == n["date"] and first["title"] == n["title"]
    assert "verdict_v1" not in res and "coverage" not in res and "retender" not in res


def base_route(**kw):
    r = {"verdict": "OPEN", "verdict_v1": "OPEN", "action": "Expect an open call.", "as_of": "2025-09-01", "last_purchase": [],
         "own_frameworks_or_dps": [], "joint_frameworks_naming_buyer": [], "procurement_plans": [], "past_open_calls": [], "central_routes_available": []}
    r.update(kw)
    return r


def test_verdict_decides_st09_not_verdict_v1(tmp_path):
    fw = [{"date": "2024-01-01", "kind": "framework", "title": "Kalustepuitesopimus", "notice": "2024-1", "buyer": "B", "period": "2024-01-01..2028-01-01"}]
    # v2 says OPEN although v1 saw a framework: no ST09 modifier, the light is what the window says
    res = run(base_route(verdict="OPEN", verdict_v1="FRAMEWORK", own_frameworks_or_dps=fw), tmp_path, as_of=dt.date(2026, 1, 1))
    assert [s["id"] for s in res["signals"]] == ["ST02"] and res["light"] == "green"
    # v2 says FRAMEWORK: ST09 caps the light at yellow, and the action carries the route's own text
    res = run(base_route(verdict="FRAMEWORK", verdict_v1="OPEN", own_frameworks_or_dps=fw, action="A framework covers this."), tmp_path, as_of=dt.date(2026, 1, 1))
    assert [s["id"] for s in res["signals"]] == ["ST02", "ST09"] and res["light"] == "yellow"
    assert res["supplier_action"].endswith("A framework covers this.")


def test_last_purchase_comes_first_then_the_other_groups(tmp_path):
    lp = [{"date": "2025-03-03", "kind": "DPS", "title": "Last purchase", "notice": "n1", "buyer": "B"}]
    po = [{"date": "2022-01-01", "kind": "call", "title": "Old call", "notice": "n2", "buyer": "B"}]
    ev = run(base_route(last_purchase=lp, past_open_calls=po), tmp_path)["buying_route"]["evidence"]
    assert [(e["group"], e["notice"]) for e in ev] == [("evidence behind the verdict", "n1"), ("past open call", "n2")]


def test_coverage_and_retender_pass_through_when_present_and_stay_out_when_absent(tmp_path):
    cov = {"holders": ["A Oy"], "ends": "2027-01-01"}
    ret = {"expected": "2026-06", "basis": "framework end minus 6 months"}
    res = run(base_route(coverage=cov, retender=ret), tmp_path)["buying_route"]
    assert res["coverage"] == cov and res["retender"] == ret
    res = run(base_route(coverage=None), tmp_path)["buying_route"]
    assert "coverage" not in res and "retender" not in res
    assert set(res) == {"route", "evidence", "action", "as_of"}


def test_no_buyer_or_no_route_gives_unknown_and_nothing_extra(tmp_path):
    res = run(None, tmp_path)["buying_route"]
    assert res["route"] == "UNKNOWN" and res["evidence"] == [] and "coverage" not in res


def test_a_route_check_that_raises_is_reported_not_fatal(tmp_path):
    def boom(b, a):
        raise SystemExit("No Hilma notices with buyer name exactly 'X'")
    page = tmp_path / "s.txt"
    page.write_text("Koulu valmistuu syksyllä 2026.")
    ev = {"id": "e", "url": "https://x.example/p", "title": "P", "published_at": "2025-06-16", "date_basis": "in_document", "snapshot": str(page),
          "excerpt": "Koulu valmistuu syksyllä 2026.", "excerpt_en": "", "facts": []}
    rec = {"evidence": ev, "about_project": True, "milestones": [{"stage": "expected_completion", "date": "2026-11-30", "quote": "Koulu valmistuu syksyllä 2026."}]}
    out = list(pipeline.run_pipeline("P", "B", None, dt.date(2025, 9, 1), finder=lambda p, b, u: (b, [{"url": ev["url"], "title": "P", "published_at": None}]),
                                     reader=lambda s, p, b: rec, router=boom))
    res = out[-1]["result"]["buying_route"]
    assert res["route"] == "UNKNOWN" and "Hilma lookup failed" in res["action"]
