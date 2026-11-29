import base64
import datetime as dt
import json
import os
import types

import pytest

import app as live_app
import build_cache
import io_live
import pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUTH = {"Authorization": "Basic " + base64.b64encode(b"judge:secret").decode()}


def client():
    from fastapi.testclient import TestClient
    return TestClient(live_app.create_app())


def events(text):
    out = []
    for block in text.strip().split("\n\n"):
        ev, data = block.split("\n", 1)
        out.append((ev[7:], json.loads(data[6:])))
    return out


def test_auth_required():
    c = client()
    assert c.get("/").status_code == 401
    assert c.get("/api/status").status_code == 401
    assert c.get("/api/status", headers={"Authorization": "Basic " + base64.b64encode(b"judge:wrong").decode()}).status_code == 401
    assert c.get("/api/status", headers=AUTH).status_code == 200


def test_refuses_to_start_without_password(monkeypatch):
    monkeypatch.delenv("LIVE_PASSWORD")
    with pytest.raises(RuntimeError):
        live_app.create_app()


@pytest.mark.parametrize("case_id,light,route", [("noodi", "yellow", "FRAMEWORK"), ("mankala", "green", "UNCLEAR"), ("ikaalinen", "green", "UNCLEAR")])
def test_replay_each_cached_run(case_id, light, route):
    r = client().get("/api/run", params={"project": case_id, "mode": "replay"}, headers=AUTH)
    ev = events(r.text)
    steps = [e for k, e in ev if k == "step"]
    assert [s["step"] for s in steps if s["status"] == "done"] == ["find", "read", "check", "predict", "decide"]
    kind, res = ev[-1]
    assert kind == "result"
    assert res["light"] == light and res["buying_route"]["route"] == route
    assert res["quote_check"]["verified"] == res["quote_check"]["total"] > 0
    assert all(q["verified"] for q in res["quotes"])
    assert res["window"]["earliest"] < res["window"]["latest"]


def test_ikaalinen_matches_case_file_window_and_hindsight():
    case = json.load(open(os.path.join(ROOT, "cases", "ikaalinen_school.json")))
    p = next(p for p in case["predictions"] if p["id"] == "pre_ika_furniture")
    res = client().get("/api/run", params={"project": "Valkean ruusun", "mode": "replay"}, headers=AUTH).text
    res = events(res)[-1][1]
    # the case file keeps the window it was made with (8..17, superseded on 29 Nov 2026); the page uses the registry's window v2
    assert (p["window"]["earliest"], p["window"]["latest"]) == ("2025-06-30", "2026-03-30")
    assert (res["window"]["earliest"], res["window"]["latest"]) == ("2025-11-30", "2026-11-30")
    assert res["light"] == p["triage"][1]["light"]
    assert res["hindsight"]["first_published_at"] == "2026-03-13"
    assert res["window"]["earliest"] <= res["hindsight"]["first_published_at"] <= res["window"]["latest"]   # still inside


def test_replay_unknown_project_is_an_error_event():
    ev = events(client().get("/api/run", params={"project": "nonexistent", "mode": "replay"}, headers=AUTH).text)
    assert ev[0][0] == "error"


def test_live_without_keys_explains(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("HILMA_API_KEY", raising=False)
    c = client()
    st = c.get("/api/status", headers=AUTH).json()
    assert st["live_available"] is False and "ANTHROPIC_API_KEY" in st["reason"] and len(st["cases"]) >= 3
    ev = events(c.get("/api/run", params={"project": "x", "mode": "live"}, headers=AUTH).text)
    assert ev[0][0] == "error" and "ANTHROPIC_API_KEY" in ev[0][1]["message"]


def test_live_rejects_private_url(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("HILMA_API_KEY", "x")
    ev = events(client().get("/api/run", params={"project": "x", "url": "http://127.0.0.1/secret", "mode": "live"}, headers=AUTH).text)
    assert ev[0][0] == "error" and "private" in ev[0][1]["message"]


# ---------- live path with a mocked Claude client ----------

def fake_response(blocks, stop="end_turn"):
    return types.SimpleNamespace(content=blocks, stop_reason=stop)


class FakeClient:
    def __init__(self, responses):
        self.calls = []
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self._create))
        self._r = list(responses)

    def _create(self, **kw):
        self.calls.append(kw)
        return self._r.pop(0)


def search_block(urls):
    res = [types.SimpleNamespace(url=u, title="T " + u, page_age="2025-06-16") for u in urls]
    return types.SimpleNamespace(type="web_search_tool_result", content=res)


def text_block(t):
    return types.SimpleNamespace(type="text", text=t)


def test_claude_find_keeps_only_real_search_results_and_handles_pause():
    fc = FakeClient([
        fake_response([search_block(["https://a.example/1", "https://b.example/2"])], stop="pause_turn"),
        fake_response([text_block('```json\n{"buyer": "Ikaalisten kaupunki", "sources": [{"url": "https://a.example/1"}, {"url": "https://made.up/3"}]}\n```')]),
    ])
    buyer, srcs = io_live.claude_find(fc, "Valkean ruusun", "", dt.date(2026, 11, 28))
    assert buyer == "Ikaalisten kaupunki"
    assert [s["url"] for s in srcs] == ["https://a.example/1"]
    tool = fc.calls[0]["tools"][0]
    assert tool["type"].startswith("web_search_") and fc.calls[0]["model"] == "claude-opus-5-5"


def test_claude_find_falls_back_to_search_results_when_json_is_bad():
    fc = FakeClient([fake_response([search_block(["https://a.example/1"]), text_block("no json here")])])
    _, srcs = io_live.claude_find(fc, "p", "B", dt.date(2026, 11, 28))
    assert [s["url"] for s in srcs] == ["https://a.example/1"]


def test_pipeline_live_shape_with_mocked_io(tmp_path):
    """Same pipeline, live-style I/O: a fake finder, a reader that writes a snapshot, a fake router."""
    page = "Koulu valmistuu syksyllä 2026. Urakkasumma on 4,8 miljoonaa euroa."
    snap = tmp_path / "s.txt"
    snap.write_text("# url: u\n\n" + page)
    ev = {"id": "ev1", "source_type": "other", "url": "https://x.example/p", "title": "Page", "publisher": "X", "language": "fi",
          "published_at": "2025-06-16", "date_basis": "in_document", "retrieved_at": "2026-11-28", "retrieved_via": "manual",
          "snapshot": str(snap), "excerpt": "Koulu valmistuu syksyllä 2026.", "excerpt_en": "The school is done in autumn 2026.",
          "facts": [{"key": "other", "value": "x", "quote": "Urakkasumma on 4,8 miljoonaa euroa."},
                    {"key": "other", "value": "bad", "quote": "This sentence is not on the page."}]}
    rec = {"evidence": ev, "about_project": True,
           "milestones": [{"stage": "expected_completion", "date": "2026-11-30", "date_is_forecast": True, "quote": "Koulu valmistuu syksyllä 2026."}]}
    route = {"verdict": "OPEN", "action": "Expect an open call.", "as_of": "2025-09-01", "own_frameworks_or_dps": [], "joint_frameworks_naming_buyer": [],
             "procurement_plans": [], "past_open_calls": [], "central_routes_available": []}
    out = list(pipeline.run_pipeline("P", "Buyer", None, dt.date(2025, 9, 1),
                                     finder=lambda p, b, u: (b, [{"url": ev["url"], "title": "Page", "published_at": None}]),
                                     reader=lambda s, p, b: rec, router=lambda b, a: route))
    res = out[-1]["result"]
    assert res["window"] == {"earliest": "2025-11-30", "latest": "2026-11-30", "basis": res["window"]["basis"]}   # window v2 (0..12), registry since 29 Nov 2026
    assert res["light"] == "green" and res["buying_route"]["route"] == "OPEN"
    assert res["quote_check"] == {"verified": 3, "total": 4}      # excerpt, good fact, milestone ok; fabricated fact flagged
    done = [e["step"] for e in out if "step" in e and e["status"] == "done"]
    assert done == ["find", "read", "check", "predict", "decide"]


def test_unverified_quote_is_flagged_not_dropped(tmp_path):
    snap = tmp_path / "s.txt"
    snap.write_text("Koulu valmistuu syksyllä 2026.")
    ev = {"id": "e", "url": "https://x.example", "title": "T", "published_at": "2025-06-16", "date_basis": "in_document", "snapshot": str(snap),
          "excerpt": "Koulu valmistuu keväällä 2026.", "excerpt_en": "", "facts": []}
    rows = pipeline.check_quotes([{"evidence": ev, "milestones": []}])
    assert rows[0]["verified"] is False


def test_future_evidence_is_excluded_c06():
    def rec(pub, date, basis="in_document"):
        return {"evidence": {"id": pub, "published_at": pub, "date_basis": basis, "url": pub, "title": pub},
                "milestones": [{"stage": "expected_completion", "date": date, "quote": "q"}]}
    reg = pipeline.load_registry()
    r = pipeline.predict_window([rec("2025-01-01", "2026-06-30"), rec("2026-05-01", "2026-01-31")], dt.date(2025, 6, 1), reg)
    assert r["anchor"] == dt.date(2026, 6, 30)  # the 2026-05 page is not knowable on 2025-06-01


def test_light_rule_is_verifys():
    prof = pipeline.load_profile()
    far = {"window": (dt.date(2030, 1, 1), dt.date(2030, 9, 1)), "stage_level": "L4"}
    assert pipeline.decide_light(far, dt.date(2026, 1, 1), prof, None)[0] == "yellow"
    soon = {"window": (dt.date(2026, 4, 1), dt.date(2026, 9, 1)), "stage_level": "L4"}
    assert pipeline.decide_light(soon, dt.date(2026, 1, 1), prof, None)[0] == "green"
    gone = {"window": (dt.date(2025, 4, 1), dt.date(2025, 9, 1)), "stage_level": "L4"}
    assert pipeline.decide_light(gone, dt.date(2026, 1, 1), prof, None)[0] == "red"


def test_cached_runs_are_reproducible_from_inputs(tmp_path):
    """Rebuilding a cached run from its recorded inputs gives the same result."""
    run = json.load(open(os.path.join(live_app.CACHE_DIR, "mankala.json")))
    m = run["meta"]
    again = build_cache.build("mankala", m["title"], m["project"], m["buyer"], dt.date.fromisoformat(m["made_as_of"]),
                              [os.path.join(ROOT, p) for p in m["evidence_files"]], os.path.join(ROOT, m["route_file"]))
    assert {k: v for k, v in again["result"].items() if k != "industry"} == {k: v for k, v in run["result"].items() if k != "industry"}   # `industry` was added after this cache was recorded


def test_st02_window_is_the_registry_override_by_country():
    reg = pipeline.load_registry()
    rec = {"evidence": {"id": "e", "published_at": "2025-01-01", "date_basis": "in_document", "url": "u", "title": "t"},
           "milestones": [{"stage": "expected_completion", "date": "2026-06-30", "quote": "q"}]}
    fi = pipeline.predict_window([rec], dt.date(2025, 6, 1), reg)
    assert fi["lag"] == (0, 12) and fi["window"] == (dt.date(2025, 6, 30), dt.date(2026, 6, 30)) and "(FI window)" in fi["basis"]
    de = pipeline.predict_window([rec], dt.date(2025, 6, 1), reg, country="DE")
    assert de["lag"] == (0, 9) and de["window"] == (dt.date(2025, 9, 30), dt.date(2026, 6, 30)) and "(DE window)" not in de["basis"]


def test_live_page_predicts_furniture_so_fi_window_only_for_cpv_39():
    reg = pipeline.load_registry()
    rec = {"evidence": {"id": "e", "published_at": "2025-01-01", "date_basis": "in_document", "url": "u", "title": "t"},
           "milestones": [{"stage": "expected_completion", "date": "2026-06-30", "quote": "q"}]}
    assert pipeline.predict_window([rec], dt.date(2025, 6, 1), reg)["lag"] == (0, 12)
    assert pipeline.predict_window([rec], dt.date(2025, 6, 1), reg, cpv_division="38")["lag"] == (0, 9)
