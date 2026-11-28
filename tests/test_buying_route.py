"""Tests for buying_route.py with mocked Hilma responses (no network)."""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import sys
import urllib.error

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import buying_route as br  # noqa: E402

OWNER, USER = "1503388-4", "0244688-2"


def n(num, title, cpv="39130000", org="Senaatti-kiinteistöt", bid=OWNER, main="ContractNotices", date="2024-05-01",
      fw=False, dps=False, plan=False, desc=""):
    return {"id": f"EF-{num}", "noticeNumber": num, "datePublished": date + "T08:00:00Z", "titleFi": title, "cpvCodes": cpv,
            "organisationNameFi": org, "organisationNationalRegistrationNumber": bid, "mainType": main,
            "includesFrameworkAgreement": fw, "includesDynamicPurcharingSystem": dps, "isPlan": plan, "isCancelled": False,
            "descriptionFi": desc}


def fake_search(rows):
    """search() stand-in: returns the rows whose buyer ID appears in the request filter (a crude Hilma)."""
    calls = []

    def _search(body):
        calls.append(body)
        flt = body.get("filter", "")
        own = "organisationNationalRegistrationNumber eq" in flt and "not (" not in flt   # 'not (...)' is the joint-framework query
        out = [r for r in rows if r["organisationNationalRegistrationNumber"] in flt] if own else []
        import re
        for op, pat in (("le", r"datePublished le (\d{4}-\d\d-\d\d)"), ("ge", r"datePublished ge (\d{4}-\d\d-\d\d)")):
            m = re.search(pat, flt)
            if m:
                out = [r for r in out if (r["datePublished"][:10] <= m.group(1) if op == "le" else r["datePublished"][:10] >= m.group(1))]
        if body.get("search") and "Hansel" in body["search"]:
            out = [r for r in rows if r["organisationNameFi"].startswith("Hansel")]
        return out
    _search.calls = calls
    return _search


# ---- 1. owner + user merge -------------------------------------------------------------------------------------------

def test_owner_and_user_evidence_is_merged_and_labelled(monkeypatch):
    rows = [n("1", "Toimistokalusteet 2021 (DPS)", main="ContractAwardNotices", dps=True, org="Vanhan Vaasan sairaala", bid=USER),
            n("2", "Varastohyllyjen hankinta", org="Senaatti-kiinteistöt", bid=OWNER)]
    s = fake_search(rows)
    monkeypatch.setattr(br, "search", s)
    parties = [{"name": "Senaatti-kiinteistöt", "business_id": OWNER}, {"name": "Vanhan Vaasan sairaala", "business_id": USER}]
    r = br.check(None, "39", dt.date(2025, 6, 1), parties=parties)
    # both IDs went into one query
    assert any(OWNER in c.get("filter", "") and USER in c.get("filter", "") for c in s.calls)
    assert [p["business_id"] for p in r["parties"]] == [OWNER, USER]
    assert {x["party"] for x in r["past_open_calls"]} == {"Senaatti-kiinteistöt"}
    assert {x["party"] for x in r["past_call_offs"]} == {"Vanhan Vaasan sairaala"}


def test_owner_alone_misses_the_users_call_off(monkeypatch):
    rows = [n("1", "Toimistokalusteet 2021 (DPS)", main="ContractAwardNotices", dps=True, org="Vanhan Vaasan sairaala", bid=USER, date="2024-11-01")]
    monkeypatch.setattr(br, "search", fake_search(rows))
    owner_only = br.check(None, "39", dt.date(2025, 6, 1), parties=[{"name": "Senaatti-kiinteistöt", "business_id": OWNER}])
    both = br.check(None, "39", dt.date(2025, 6, 1), parties=[{"name": "Senaatti-kiinteistöt", "business_id": OWNER},
                                                              {"name": "Vanhan Vaasan sairaala", "business_id": USER}])
    assert owner_only["verdict"] == "UNCLEAR" and not owner_only["past_call_offs"]
    assert both["verdict"] == "DPS" and len(both["past_call_offs"]) == 1


def test_cli_accepts_repeated_buyer_and_business_id(monkeypatch, capsys):
    seen = {}

    def fake_check(buyer, cpv, as_of, business_ids=None, parties=None):
        seen.update(buyer=buyer, ids=business_ids)
        return {"parties": [{"name": "A", "business_id": "1"}], "cpv": cpv, "as_of": as_of.isoformat(), "verdict": "UNCLEAR", "action": "x",
                **{k: [] for k in ("own_frameworks_or_dps", "joint_frameworks_naming_buyer", "procurement_plans", "past_open_calls",
                                   "past_call_offs", "central_routes_available")}}
    monkeypatch.setattr(br, "check", fake_check)
    monkeypatch.setattr(br, "load_env", lambda: None)
    assert br.main(["--buyer", "A", "--buyer", "B", "--business-id", "1-1", "--business-id", "2-2", "--as-of", "2025-01-01"]) == 0
    assert seen == {"buyer": ["A", "B"], "ids": ["1-1", "2-2"]}


def test_make_parties_dedupes_by_id(monkeypatch):
    monkeypatch.setattr(br, "resolve_buyer", lambda name: OWNER)
    monkeypatch.setattr(br, "resolve_name", lambda bid: "Name of " + bid)
    ps = br.make_parties(["Senaatti-kiinteistöt"], [OWNER, USER])
    assert [p["business_id"] for p in ps] == [OWNER, USER]
    assert ps[1]["name"] == "Name of " + USER


# ---- 2. CPV / title filter -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("title,cpv", [
    ("Kirjaston itsepalveluautomaatit", "39151000 30216110"),               # library machines
    ("Kirjastoaineiston palautusautomaatin hankinta", "39155100"),
    ("Linja-autojen huolto- ja varaosat", "34300000 39113000"),             # bus spare parts (seat CPV inside)
    ("Luonnontieteellisen museon Kiepin näyttelyvitriinit", "39151000"),    # museum showcases
    ("Pohjois-Pohjanmaan museon ydinnäyttelyn rakenteiden ja kalusteiden toteutus", "39100000"),
    ("Keskuskeittiön keittiölaitteet ja kalusteet", "39220000"),            # kitchen
    ("Piispanmäen koulun luonnontieteellisten oppiaineiden opetustarvikkeiden hankinta", "39162110"),   # teaching supplies
    ("Suuri tila-auto", "34100000"),                                        # not furniture at all
])
def test_cpv_title_filter_kills_false_positives(title, cpv):
    assert not br.is_furniture(n("9", title, cpv=cpv))


@pytest.mark.parametrize("title,cpv", [
    ("Päiväkoti- ja koulukalusteet 2021–2025 (DPS)", "39000000"),
    ("Inkeroisten monitoimitalon irtokalusteet ja kalustesuunnittelu", "39000000"),
    ("Oulun pääkirjaston irtaimistohankinnat 2024-2026", "39100000"),
    ("Hoivakalusteet", "39000000"),
    ("Jokelan kirjaston irtokalusteet", "39000000"),
    ("Taatilan yhtenäiskoulun ensikertainen kalustus", "39160000"),
    ("Jotain muuta", "39130000"),                                            # furniture CPV alone is enough
    ("Sisustustekstiilit ja huonekalut", "19000000"),                        # furniture word alone is enough
])
def test_filter_keeps_furniture(title, cpv):
    assert br.is_furniture(n("9", title, cpv=cpv))


def test_kitchen_only_cpv_is_excluded_even_with_furniture_word():
    assert not br.is_furniture(n("9", "Hoitotyön kalusteet", cpv="39220000 39221000"))


def test_false_positives_never_reach_the_verdict(monkeypatch):
    rows = [n("1", "Kirjaston itsepalveluautomaatit", cpv="39151000", org="Oulun kaupunki", bid="0187690-1"),
            n("2", "Linja-autojen huolto- ja varaosat", cpv="39113000", org="Oulun kaupunki", bid="0187690-1", fw=True, date="2024-01-01"),
            n("3", "Näyttelyvitriinit", cpv="39151000", org="Oulun kaupunki", bid="0187690-1")]
    monkeypatch.setattr(br, "search", fake_search(rows))
    r = br.check(None, "39", dt.date(2025, 1, 1), parties=[{"name": "Oulun kaupunki", "business_id": "0187690-1"}])
    assert r["verdict"] == "UNCLEAR"
    assert not (r["own_frameworks_or_dps"] or r["past_open_calls"] or r["past_call_offs"])


def test_central_routes_keep_only_furniture(monkeypatch):
    rows = [n("1", "Toimitilakalusteet 2021–2025 (DPS)", org="Hansel Oy", bid="0988084-0", dps=True),
            n("2", "Kirjastoautomaatit", cpv="39151000", org="Hansel Oy", bid="0988084-0", fw=True),
            n("3", "Keittiökoneet", cpv="39220000", org="Hansel Oy", bid="0988084-0", fw=True)]
    monkeypatch.setattr(br, "search", fake_search(rows))
    titles = [x["title"] for x in br.central_routes("39", dt.date(2025, 1, 1))]
    assert titles == ["Toimitilakalusteet 2021–2025 (DPS)"]


# ---- 3. purchases: call-off awards count -----------------------------------------------------------------------------

def test_call_off_award_counts_as_purchase(monkeypatch):
    rows = [n("EF-32659", "Vanhan Vaasan sairaala - Luokka 1 Toimitilakalusteet 2021–2025 (DPS) - Uudisrakennuksen ensikalustus",
              main="ContractAwardNotices", dps=True, org="Vanhan Vaasan sairaala", bid=USER, date="2025-10-25"),
            n("5", "Työterveys 2024 DPS", cpv="85147000", main="ContractAwardNotices", dps=True, org="Vanhan Vaasan sairaala", bid=USER, date="2025-11-01"),
            n("6", "Vuodeosaston irtokalusteet", cpv="60000000", main="ContractNotices", org="Vanhan Vaasan sairaala", bid=USER, date="2025-11-02"),
            n("7", "Toimistokalusteet", main="ContractNotices", org="Vanhan Vaasan sairaala", bid=USER, date="2022-01-02")]
    monkeypatch.setattr(br, "search", fake_search(rows))
    out = br.furniture_purchases([USER], dt.date(2025, 1, 1), dt.date(2026, 11, 28))
    assert [(p["notice"], p["date"], p["type"], p["kind"]) for p in out][:1] == [("EF-32659", "2025-10-25", "ContractAwardNotices", "call_off_award")]
    assert all(p["title"] for p in out)
    # the unrelated DPS (occupational health) is dropped; a furniture-word title is kept; the 2022 call is out of range
    assert {p["notice"] for p in out} == {"EF-32659", "6"}


def test_notice_kinds():
    assert br.notice_kind(n("1", "x", main="ContractAwardNotices", dps=True)) == "call_off_award"
    assert br.notice_kind(n("1", "Kalusteet (DPS)", main="ContractAwardNotices")) == "call_off_award"
    assert br.notice_kind(n("1", "Kalusteet", main="ContractAwardNotices")) == "award"
    assert br.notice_kind(n("1", "Kalusteet")) == "call"
    assert br.notice_kind(n("1", "Kalusteet", main="PriorInformationNotices")) == "pin"


def test_cancellation_notices_are_not_purchases(monkeypatch):
    rows = [n("1", "KESKEYTYSILMOITUS: Toimistokalusteet", main="ContractAwardNotices")]
    monkeypatch.setattr(br, "search", fake_search(rows))
    assert br.furniture_purchases([OWNER], dt.date(2024, 1, 1), dt.date(2025, 1, 1)) == []


def test_call_offs_flip_verdict_from_open_to_dps(monkeypatch):
    rows = [n("1", "Koulukalusteet (DPS) - Koulu A", main="ContractAwardNotices", dps=True, date="2024-03-01"),
            n("2", "Koulukalusteet (DPS) - Koulu B", main="ContractAwardNotices", dps=True, date="2024-09-01"),
            n("3", "Päiväkodin kalusteet", date="2023-03-01")]
    monkeypatch.setattr(br, "search", fake_search(rows))
    r = br.check(None, "39", dt.date(2025, 1, 1), parties=[{"name": "Senaatti-kiinteistöt", "business_id": OWNER}])
    assert r["verdict"] == "DPS" and len(r["past_call_offs"]) == 2
    only_call = br.check(None, "39", dt.date(2023, 6, 1), parties=[{"name": "Senaatti-kiinteistöt", "business_id": OWNER}])
    assert only_call["verdict"] in ("OPEN", "UNCLEAR")


# ---- 4. rate limits -------------------------------------------------------------------------------------------------

class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_err(code, retry_after=None):
    from email.message import Message
    h = Message()
    if retry_after:
        h["Retry-After"] = retry_after
    return urllib.error.HTTPError("u", code, "x", h, io.BytesIO(b"{}"))


def test_search_retries_429_and_503_with_backoff(monkeypatch):
    monkeypatch.setenv("HILMA_API_KEY", "k")
    answers = [http_err(429), http_err(503), http_err(429, "3"), FakeResp(json.dumps({"value": [{"id": 1}]}).encode())]
    sleeps = []

    def fake_urlopen(req, timeout=0):
        a = answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a
    monkeypatch.setattr(br.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(br.time, "sleep", sleeps.append)
    assert br.search({"search": "x"}) == [{"id": 1}]
    assert sleeps == [2.0, 4.0, 3.0]          # exponential, and Retry-After honoured


def test_search_gives_up_and_does_not_retry_other_errors(monkeypatch):
    monkeypatch.setenv("HILMA_API_KEY", "k")
    monkeypatch.setattr(br.time, "sleep", lambda s: None)
    n_calls = []

    def always_429(req, timeout=0):
        n_calls.append(1)
        raise http_err(429)
    monkeypatch.setattr(br.urllib.request, "urlopen", always_429)
    with pytest.raises(urllib.error.HTTPError):
        br.search({})
    assert len(n_calls) == br.MAX_ATTEMPTS

    n_calls.clear()

    def bad_request(req, timeout=0):
        n_calls.append(1)
        raise http_err(400)
    monkeypatch.setattr(br.urllib.request, "urlopen", bad_request)
    with pytest.raises(urllib.error.HTTPError):
        br.search({})
    assert len(n_calls) == 1
