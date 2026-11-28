"""Unit tests for eval_v3/rules.py (v3 rule order and silent-reason rules), eval_v3/coverage.py and eval_v3/retender_rules.py,
on synthetic data. No network: buying_route.search raises, and the network-facing pieces (coverage_check, history,
construction_texts) are replaced per test."""
from __future__ import annotations

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "route_test"))

from eval_v3 import coverage as C  # noqa: E402
from eval_v3 import pipeline as P  # noqa: E402
from eval_v3 import retender_rules as RR  # noqa: E402
from eval_v3 import rules as R  # noqa: E402
import buying_route as br  # noqa: E402

AS_OF = "2024-10-31"
UNIT = {"unit_id": "u1", "name": "Testikoulu", "owner_ids": ["1111111-1"], "user_ids": ["2222222-2"], "primary_buyer_id": "1111111-1",
        "buyer_names": ["Testilän kunta"], "prediction_date": AS_OF, "construction_notices": [{"id": "EF-1", "date": "2023-05-01"}]}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(body):
        raise AssertionError(f"network search in a unit test: {body}")
    monkeypatch.setattr(br, "search", boom)
    monkeypatch.setattr(P, "fetch_notice_json", lambda nid: None)


def notice(i, date, title, main="ContractNotices", buyer="1111111-1", dps=False, fw=False, **kw):
    return dict({"id": f"EF-{i}", "noticeId": i, "procedureId": 1000 + i, "datePublished": date + "T08:00:00Z", "titleFi": title,
                 "cpvCodes": "39160000", "organisationNameFi": "Testilän kunta", "organisationNationalRegistrationNumber": buyer,
                 "mainType": main, "includesDynamicPurcharingSystem": dps, "includesFrameworkAgreement": fw, "isPlan": False,
                 "isCancelled": False, "linkedNotices": "", "tedPublicationId": f"{i}-2024"}, **kw)


def system(scope, kind="FRAMEWORK", evidence=(), title="Irtokalusteet", end="2027-12-31"):
    return {"scope": scope, "owner": "X", "owner_id": "9", "kind": kind, "title": title, "start": "2022-01-01", "end": end,
            "holders": ["Lekolar-Printel Oy"], "url": "u", "notice_ids": ["EF-9"], "evidence_of_use": [{"type": t, "quote": t} for t in evidence]}


def setup(monkeypatch, notes=(), systems=(), texts=()):
    monkeypatch.setattr(R, "history", lambda *a, **k: sorted(notes, key=lambda n: n["datePublished"], reverse=True))
    monkeypatch.setattr(R.C, "coverage_check", lambda *a, **k: {"covered": "yes" if any(s["evidence_of_use"] for s in systems) else ("possible" if systems else "no"),
                                                                   "why": "test", "systems": list(systems)})
    monkeypatch.setattr(R, "construction_texts", lambda *a, **k: [dict({"id": "EF-1", "date": "2023-05-01", "url": "u", "xml": False}, text=t) for t in texts])


def predict(**kw):
    return R.predict_v3(UNIT, AS_OF, with_v2=False, **kw)


KALUSTEINEEN = "Lamminpään koulu 2.rakennus || Hanke käsittää uudisrakennuksen rakentamisen kalusteineen ja varusteineen täysin käyttökuntoon."
ELINKAARI = "Ahmon koulukeskuksen elinkaarihanke || Hankinta koskee koulukeskuksen toteuttamista elinkaarimallilla, 20 vuoden elinkaarivastuu."


# ---------- silent-reason word rules ----------
def test_inside_rule_kalusteineen():
    h = R.inside_hit([{"id": "EF-1", "date": "2023-05-01", "url": "u", "text": KALUSTEINEEN}])
    assert h and "kalusteineen" in h["quote"]


@pytest.mark.parametrize("text", [
    "Urakka sisältää kiintokalusteineen kaikki rakennustyöt.",                         # fixed furniture is not loose furniture
    "Rakennus toteutetaan kalusteineen, lukuun ottamatta irtokalusteita.",             # negated in the same sentence
    "Irtokalusteet hankitaan erillisenä hankintana. Urakka sisältää LVIS-työt.",       # furniture bought separately
    "Hankkeen toteutuksessa huomioidaan elinkaaritaloudelliset ratkaisut.",            # not a furniture or lease phrase
])
def test_inside_rule_negatives(text):
    assert R.inside_hit([{"id": "EF-1", "date": "2023-05-01", "url": "u", "text": text}]) is None


def test_inside_rule_contract_phrase():
    assert R.inside_hit([{"id": "EF-1", "date": "d", "url": "u", "text": "Urakkaan sisältyy myös irtokalusteet."}])
    assert R.inside_hit([{"id": "EF-1", "date": "d", "url": "u", "text": "Irtokalusteet sisältyvät urakkaan."}])


@pytest.mark.parametrize("text,hit", [
    (ELINKAARI, True),
    ("Rakennukset jäävät kiinteistöleasingrahoittajan omistukseen leasingvuokranantajana.", True),
    ("KVR-urakkana seitsemän vuoden vuokrahankintana.", True),
    ("Hankkeen toteutuksessa tulee huomioida elinkaaritaloudelliset ja kustannustehokkaat ratkaisut.", False),  # Pori: not a lease
    ("Väinölän päiväkodin rakennukset ovat teknisen elinkaarensa loppuvaiheilla.", False),
    ("Koulun päävuokralaisina toimivat lukio ja ammattiopisto.", False),
])
def test_lease_rule(text, hit):
    assert bool(R.lease_hit([{"id": "EF-1", "date": "d", "url": "u", "text": text}])) is hit


# ---------- rule order ----------
def test_nothing_is_unknown(monkeypatch):
    setup(monkeypatch)
    p = predict()
    assert p["route"] == "UNKNOWN" and p["rule"] == "none"


def test_own_calls_open(monkeypatch):
    setup(monkeypatch, notes=[notice(1, "2023-03-01", "Koulun irtokalusteiden hankinta")])
    assert predict()["route"] == "OPEN"


def test_inside_beats_everything(monkeypatch):
    setup(monkeypatch, notes=[notice(1, "2023-03-01", "Koulun irtokalusteiden hankinta"),
                              notice(2, "2023-06-01", "Testilä - Päiväkoti- ja koulukalusteet 2021–2025 (DPS) - X", main="ContractAwardNotices", dps=True)],
          systems=[system("own", "DPS", ["own"])], texts=[KALUSTEINEEN])
    p = predict()
    assert p["route"] == "INSIDE_CONSTRUCTION_CONTRACT" and p["rule"] == "inside"


def test_own_system_beats_past_calloff_and_calls(monkeypatch):
    setup(monkeypatch, notes=[notice(1, "2023-03-01", "Koulun irtokalusteiden hankinta"),
                              notice(2, "2023-06-01", "Kalusteet (DPS) - X", main="ContractAwardNotices", dps=True)],
          systems=[system("own", "FRAMEWORK", ["own"])])
    p = predict()
    assert p["route"] == "FRAMEWORK_CALL_OFF" and p["rule"] == "own_system"


def test_own_dps_system(monkeypatch):
    setup(monkeypatch, systems=[system("own", "DPS", ["own"])])
    assert predict()["route"] == "DPS"


def test_past_dps_calloff_beats_own_calls(monkeypatch):
    setup(monkeypatch, notes=[notice(1, "2024-03-01", "Koulun irtokalusteiden hankinta"),
                              notice(2, "2023-06-01", "Testilä - Päiväkoti- ja koulukalusteet 2021–2025 (DPS) - Koulu", main="ContractAwardNotices", dps=True)])
    p = predict()
    assert p["route"] == "DPS" and p["rule"] == "past_calloff"


def test_past_mode_last_vs_any(monkeypatch):
    # newest award is the buyer's own open purchase, an older one a DPS call-off
    notes = [notice(1, "2024-05-01", "Kirjaston irtokalusteet", main="ContractAwardNotices"),
             notice(2, "2023-06-01", "Kalusteet 2021–2025 (DPS) - Koulu", main="ContractAwardNotices", dps=True)]
    setup(monkeypatch, notes=notes)
    assert predict(past_mode="any")["route"] == "DPS"
    assert predict(past_mode="last")["route"] == "OPEN"   # falls through to own calls / own awards


def test_old_calloff_outside_4_years_ignored(monkeypatch):
    setup(monkeypatch, notes=[notice(2, "2019-06-01", "Kalusteet (DPS) - Koulu", main="ContractAwardNotices", dps=True)])
    assert predict()["route"] == "UNKNOWN"   # awards older than 4 years are neither call-off nor own-purchase evidence (as v2)


def test_central_with_evidence_counts(monkeypatch):
    setup(monkeypatch, systems=[system("central", "FRAMEWORK", ["named"])])
    p = predict()
    assert p["route"] == "FRAMEWORK_CALL_OFF" and p["rule"] == "joint_central_named"


def test_central_dps_with_past_calloff(monkeypatch):
    setup(monkeypatch, systems=[system("central", "DPS", ["past_calloff"], title="Päiväkoti- ja koulukalusteet 2021–2025 (DPS)")])
    assert predict()["route"] == "DPS"


def test_central_without_evidence_does_not_count(monkeypatch):
    setup(monkeypatch, systems=[system("central", "DPS", [])])
    p = predict()
    assert p["route"] == "UNKNOWN" and p["coverage"]["covered"] == "possible"


def test_central_framework_beats_own_calls(monkeypatch):
    setup(monkeypatch, notes=[notice(1, "2023-03-01", "Koulun irtokalusteiden hankinta")], systems=[system("central", "FRAMEWORK", ["named"])])
    assert predict()["route"] == ("FRAMEWORK_CALL_OFF" if R.ORDER.index("joint_central_named") < R.ORDER.index("own_calls") else "OPEN")


def test_lease_position(monkeypatch):
    # lease vs a used central framework (Siilinjärvi on train: life-cycle contract, furniture bought via Sansia's framework)
    setup(monkeypatch, systems=[system("central", "FRAMEWORK", ["named"])], texts=[ELINKAARI])
    assert predict()["route"] == "FRAMEWORK_CALL_OFF"
    # lease alone
    setup(monkeypatch, texts=[ELINKAARI])
    p = predict()
    assert p["route"] == "LEASE_OR_LIFECYCLE" and p["rule"] == "lease"
    # lease vs own past calls: the order decides
    setup(monkeypatch, notes=[notice(1, "2023-03-01", "Koulun irtokalusteiden hankinta")], texts=[ELINKAARI])
    want = "OPEN" if R.ORDER.index("own_calls") < R.ORDER.index("lease") else "LEASE_OR_LIFECYCLE"
    assert predict()["route"] == want


def test_order_is_the_frozen_one():
    assert set(R.ORDER) == {"inside", "own_system", "past_calloff", "joint_central_used", "own_calls", "joint_central_named", "lease"}
    assert R.ORDER[0] == "inside"
    assert R.ORDER.index("own_system") < R.ORDER.index("past_calloff")


def test_routes_vocabulary(monkeypatch):
    setup(monkeypatch, texts=[ELINKAARI])
    assert predict()["route"] in R.ROUTES


# ---------- coverage helpers ----------
XML = """<root><cac:ContractingParty><cac:Party><cac:PartyIdentification><cbc:ID schemeName="organization">ORG-0002</cbc:ID>
</cac:PartyIdentification></cac:Party></cac:ContractingParty>
<efac:Organization><efac:Company><cac:PartyIdentification><cbc:ID schemeName="organization">ORG-0002</cbc:ID></cac:PartyIdentification>
<cac:PartyLegalEntity><cbc:CompanyID>0172718-0</cbc:CompanyID></cac:PartyLegalEntity></efac:Company></efac:Organization>
<efac:Organization><efac:Company><cac:PartyIdentification><cbc:ID schemeName="organization">ORG-0040</cbc:ID></cac:PartyIdentification>
<cac:PartyLegalEntity><cbc:CompanyID>2575744-8</cbc:CompanyID></cac:PartyLegalEntity></efac:Company></efac:Organization>
<cac:PlannedPeriod><cbc:StartDate>2024-04-14+03:00</cbc:StartDate><cbc:EndDate>2028-04-14+03:00</cbc:EndDate></cac:PlannedPeriod></root>"""


def test_xml_buyers_only_contracting_parties():
    assert C.xml_buyers(XML) == {"0172718-0"}   # the winner (Tevella 2575744-8) is not a buyer


def test_xml_period():
    assert C.xml_period(XML) == ("2024-04-14", "2028-04-14", "eForms cac:PlannedPeriod")


def test_group_systems_by_procedure_and_title():
    a = notice(1, "2022-01-01", "Oppimistilojen kalusteiden hankinta", fw=True, procedureId=0, id="OLD-1")
    b = notice(2, "2022-03-01", "Oppimistilojen kalusteiden hankinta", fw=True, procedureId=0, id="OLD-2")
    c = notice(3, "2024-09-01", "Oppimistilojen kalusteet", fw=True)
    d = notice(4, "2024-12-01", "Oppimistilojen kalusteet", fw=True, main="ContractAwardNotices", procedureId=1003)
    gs = C.group_systems([a, b, c, d])
    assert sorted(len(g) for g in gs) == [2, 2]


def test_active_window():
    s = {"cancelled": False, "start": "2022-01-01", "end": "2024-12-31"}
    assert C.is_active(s, "2024-10-31") and not C.is_active(s, "2025-01-31")
    assert not C.is_active(dict(s, cancelled=True), "2024-10-31")
    assert not C.is_active(dict(s, start="2026-01-01", end="2030-01-01"), "2024-10-31")


def test_evidence_of_use_title_and_parent():
    s = {"scope": "central", "kind": "DPS", "title": "Päiväkoti- ja koulukalusteet 2021–2025 (DPS)", "ted_ids": ["581697-2021"],
         "notice_ids": ["OLD-124082"], "named_buyer_ids": [], "url": "u", "description": ""}
    by_title = notice(5, "2023-02-10", "Nurmijärven kunta - Päiväkoti- ja koulukalusteet 2021–2025 (DPS) - Koulu", main="ContractAwardNotices")
    by_parent = notice(6, "2024-05-14", "Vaaranlammen monitoimitalon ensikertaiskalustus", main="ContractAwardNotices", refOldNoticeTedPublicationId="581697-2021")
    ev = C.evidence_of_use(s, ["1111111-1"], [], [by_title, by_parent], "2024-10-31")
    assert [e["type"] for e in ev] == ["past_calloff", "past_calloff"]
    s2 = dict(s, named_buyer_ids=["1111111-1"])
    assert C.evidence_of_use(s2, ["1111111-1"], [], [], "2024-10-31")[0]["type"] == "named"


# ---------- re-tender window ----------
def test_retender_window_and_classes(monkeypatch):
    monkeypatch.setattr(RR, "LAG_P10", -30); monkeypatch.setattr(RR, "LAG_P50", 90); monkeypatch.setattr(RR, "LAG_P90", 300)
    rt = {"retender_id": "x", "title": "Irtokalusteiden hankinta", "end": "2025-12-31", "end_is_assumed": False, "buyer_name": "Testilän kunta", "buyer_id": "1"}
    w = RR.retender_window(rt, lookup=False)
    assert (w["window_start"], w["window_end"], w["predicted_class"]) == ("2025-03-06", "2026-01-30", "RETENDER_IN_WINDOW")
    assert RR.retender_window(dict(rt, end_is_assumed=True), lookup=False)["predicted_class"] == "RETENDER_IN_WINDOW_ASSUMED_END"
    assert RR.retender_window(dict(rt, end=None), lookup=False)["predicted_class"] == "NO_PREDICTION"


@pytest.mark.parametrize("title,ok", [
    ("Irtokalusteiden hankinta 2021", True),
    ("Rautakauppatuotteet ja LVI-tarvikkeet", False),
    ("KESKEYTYSILMOITUS Irtokalusteiden hankinta", False),
    ("Tulli - Luokka 1: Toimitilakalusteet 2021–2025 (DPS) - Toimisto", False),
    ("Salon kaupunki - Päiväkoti- ja koulutilakalusteet 2021–2025 (DPS) - Koulu", False),
    ("Valteri-koulu, Ruskis - Kalusteet 2019-2025 (DPS) - Toimistokalustehankinta", False),
    ("Leikkikenttien sekä puistojen kalusteet ja välineet", False),
])
def test_retender_eligible(title, ok):
    assert RR.eligible({"title": title, "buyer_name": "Testilän kunta", "buyer_id": "1"}, lookup=False)[0] is ok


def test_not_eligible_class(monkeypatch):
    monkeypatch.setattr(RR, "LAG_P10", -30); monkeypatch.setattr(RR, "LAG_P50", 90); monkeypatch.setattr(RR, "LAG_P90", 300)
    w = RR.retender_window({"retender_id": "x", "title": "KESKEYTYSILMOITUS Kalusteet", "end": "2025-01-01", "buyer_name": "K", "buyer_id": "1"}, lookup=False)
    assert w["predicted_class"] == "NOT_ELIGIBLE"
