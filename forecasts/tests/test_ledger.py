"""forecasts/ledger.py verdicts with a fake matcher (no network)."""
import datetime as dt
import json

import forecasts.ledger as LG


def run(tmp_path, monkeypatch, rows, hits, today="2026-12-15"):
    p = tmp_path / "ledger.json"
    p.write_text(json.dumps(rows))
    monkeypatch.setattr(LG, "LEDGER", str(p))
    monkeypatch.setattr(LG, "HERE", str(tmp_path))
    monkeypatch.setattr(LG, "find", lambda r: hits.get(r["id"]))

    class D(dt.date):
        @classmethod
        def today(cls):
            return dt.date.fromisoformat(today)
    monkeypatch.setattr(LG.dt, "date", D)
    LG.score()
    return {r["id"]: r["verdict"] for r in json.loads((tmp_path / f"ledger_score_{today}.json").read_text())["rows"]}


def row(i, door="OPEN", w=("2026-12-01", "2027-06-01"), tokens=("koulu",)):
    return {"id": i, "door": door, "window_from": w[0], "window_to": w[1], "made_on": "2026-11-29",
            "match": {"kind": "hilma_building", "ids": ["1"], "tokens": list(tokens)}}


def test_right_early_late_open(tmp_path, monkeypatch):
    rows = [row("a"), row("b"), row("c"), row("d"), row("e", tokens=())]
    hits = {"a": {"date": "2027-01-10"}, "b": {"date": "2026-11-30"}, "c": {"date": "2027-07-01"}}
    v = run(tmp_path, monkeypatch, rows, hits)
    assert v == {"a": "right", "b": "early", "c": "late", "d": "open", "e": "open (read by hand)"}


def test_after_window_club_is_unscorable_not_miss(tmp_path, monkeypatch):
    rows = [row("club", door="FRAMEWORK_CALL_OFF", w=("2026-01-01", "2026-06-01")), row("own", w=("2026-01-01", "2026-06-01"))]
    v = run(tmp_path, monkeypatch, rows, {})
    assert v == {"club": "unscorable from notices", "own": "miss"}
