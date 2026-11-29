"""Coverage / re-tender fields on the live page (live/route_v3.py). Pure tests: no Hilma calls."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import route_v3  # noqa: E402

SYS = {"scope": "central", "owner": "Hansel Oy", "kind": "DPS", "title": "Päiväkoti- ja koulukalusteet 2021–2025 (DPS)",
       "start": "2021-03-01", "end": "2025-12-31", "holders": ["Lekolar-Printel Oy", "Isku Interior Oy", "Martela Oyj", "Input Interior Oy", "Woodi Oy"],
       "evidence_of_use": [{"type": "past_calloff"}], "notice_ids": ["EF-1"]}


def test_summary_yes_names_owner_expiry_and_holders():
    out = route_v3.summarize({"covered": "yes", "systems": [SYS]})
    assert out["covered"] == "yes"
    assert out["summary"].startswith("Covered by Hansel Oy's dynamic purchasing system")
    assert "expires 2025-12-31" in out["summary"] and "holders Lekolar-Printel Oy, Isku Interior Oy, Martela Oyj, Input Interior Oy and 1 more" in out["summary"]
    assert out["systems"][0]["used"] == ["past_calloff"] and out["systems"][0]["expires"] == "2025-12-31"


def test_summary_possible_and_no():
    s = dict(SYS, evidence_of_use=[])
    assert route_v3.summarize({"covered": "possible", "systems": [s]})["summary"].startswith("Possible: Hansel Oy's")
    assert route_v3.summarize({"covered": "no", "systems": []})["summary"].startswith("No active framework or DPS")


def test_other_industries_get_no_extra_fields():
    route = {"buyer": "X", "business_id": "0000000-0", "verdict": "OPEN"}
    assert route_v3.add_fields(route, "p", dt.date(2025, 1, 1), industry="lab_equipment") is route


def test_route_without_business_id_is_unchanged():
    route = {"buyer": "X", "verdict": "UNKNOWN"}
    assert route_v3.add_fields(route, "p", dt.date(2025, 1, 1)) is route


def test_failure_is_a_note_not_an_exception(monkeypatch):
    import eval_v3.coverage as C
    monkeypatch.setattr(C, "coverage_check", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("hilma down")))
    out = route_v3.add_fields({"buyer": "X", "business_id": "0000000-0", "verdict": "OPEN"}, "p", dt.date(2025, 1, 1))
    assert "coverage" not in out and "hilma down" in out["coverage_note"] and out["verdict"] == "OPEN"


def test_wrap_keeps_the_verdict():
    r = route_v3.wrap(lambda b, a: {"buyer": b, "verdict": "DPS"}, "p", "furniture")
    assert r("X", dt.date(2025, 1, 1))["verdict"] == "DPS"


def _summ(kind="FRAMEWORK"):
    s = dict(SYS, kind=kind, owner="Tuomi Logistiikka Oy", title="Lastenkalusteet", end="2026-12-31")
    return route_v3.summarize({"covered": "yes", "systems": [s]})


def test_terms_add_option_sentence(monkeypatch):
    import forecasts.club_terms as CT
    seen = {}

    def fake(owner, title, as_of=None):
        seen["as_of"] = as_of
        return {"status": "awarded", "checked_on": as_of, "term_quotes": [{"url": "u", "quotes": [
            "Sopimuskausi on 1.1.2025-31.12.2026.", "Sopimusta voidaan jatkaa kahdella (2) yhden vuoden (12 kk) optiokaudella.",
            "Arvo on 2 800 000 €."]}]}
    monkeypatch.setattr(CT, "club_terms", fake)
    out = route_v3.add_terms(_summ(), dt.date(2025, 6, 1))
    assert seen["as_of"] == "2025-06-01"  # a replay reads only notices public by then
    assert out["summary"].endswith("\"Sopimusta voidaan jatkaa kahdella (2) yhden vuoden (12 kk) optiokaudella.\"")
    assert out["systems"][0]["terms"]["quotes"][0].startswith("Sopimuskausi")
    assert all("€" not in q for q in out["systems"][0]["terms"]["quotes"])


def test_terms_flag_club_without_holders(monkeypatch):
    import forecasts.club_terms as CT
    monkeypatch.setattr(CT, "club_terms", lambda o, t, as_of=None: {"status": "re-tendering: no holders yet", "checked_on": as_of, "term_quotes": []})
    out = route_v3.add_terms(_summ(), dt.date(2026, 11, 29))
    assert "has no holders yet" in out["summary"] and "as of 2026-11-29" in out["summary"]


def test_terms_skip_dps(monkeypatch):
    import forecasts.club_terms as CT
    monkeypatch.setattr(CT, "club_terms", lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not be called")))
    s = _summ(kind="DPS")
    assert route_v3.add_terms(s, dt.date(2026, 11, 29)) is s
