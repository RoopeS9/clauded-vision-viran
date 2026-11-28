"""Unit tests for eval_v3/pipeline.py on synthetic notices. No network: buying_route.search is replaced by a fake index
(FakeHilma) that ignores date filters on purpose, so the pipeline's own as_of guards are what is tested."""
from __future__ import annotations

import base64
import datetime as dt
import glob
import json
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "route_test"))

from eval_v3 import pipeline as P  # noqa: E402
import buying_route as br  # noqa: E402
import label_route  # noqa: E402
import route_predict  # noqa: E402

KINDS = {"building_purchase", "framework_setup", "call_off", "other"}


# ---------- fake Hilma ----------
class FakeHilma:
    """Answers the two query shapes the pipeline (and route_test v2) sends: a buyer's notices
    (organisationNationalRegistrationNumber eq 'X') and a parent family (refOldNoticeTedPublicationId/tedPublicationId eq 'P').
    Date filters are ignored on purpose."""

    def __init__(self, notices, honor_dates=False):
        self.notices = [dict(n) for n in notices]
        self.honor_dates = honor_dates
        self.calls = []

    def __call__(self, body):
        self.calls.append(body)
        if body.get("skip"):
            return []
        f = body.get("filter", "")
        until = re.search(r"datePublished le (\d{4}-\d{2}-\d{2})", f) if self.honor_dates else None
        pool = [n for n in self.notices if not until or n["datePublished"][:10] <= until.group(1)]
        m = re.search(r"refOldNoticeTedPublicationId eq '([^']+)'", f)
        if m:
            p = m.group(1)
            return [n for n in pool if n.get("refOldNoticeTedPublicationId") == p or n.get("tedPublicationId") == p]
        m = re.search(r"organisationNationalRegistrationNumber eq '([^']+)'", f)
        if m:
            out = [n for n in pool if n.get("organisationNationalRegistrationNumber") == m.group(1)]
            return sorted(out, key=lambda n: n["datePublished"], reverse=True)
        raise AssertionError(f"unexpected query {body}")


@pytest.fixture(autouse=True)
def no_network(monkeypatch, tmp_path):
    def boom(body):
        raise AssertionError(f"network search in a unit test: {body}")
    monkeypatch.setattr(br, "search", boom)
    monkeypatch.setattr(P, "CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(P, "fetch_notice_json", lambda nid: None)
    route_predict.buyer_notices.cache_clear()
    label_route.parent_family.cache_clear()
    yield
    route_predict.buyer_notices.cache_clear()
    label_route.parent_family.cache_clear()


def hilma(monkeypatch, notices, honor_dates=False):
    fake = FakeHilma(notices, honor_dates)
    monkeypatch.setattr(br, "search", fake)
    return fake


_n = 0


def N(title, date="2024-05-14", buyer="1111111-1", main="ContractAwardNotices", proc=None, dps=False, fw=False, linked=None,
      ted=None, ref=None, nid=None, cpv="39160000", **kw):
    global _n
    _n += 1
    nid = nid or f"EF-{9000 + _n}"
    n = {"id": nid, "noticeId": int(nid.split("-")[-1]), "procedureId": 7000 + _n if proc is None else proc,
         "datePublished": f"{date}T07:30:00Z", "titleFi": title, "cpvCodes": cpv, "organisationNameFi": f"Buyer {buyer}",
         "organisationNationalRegistrationNumber": buyer, "mainType": main, "procedureType": "open",
         "includesDynamicPurcharingSystem": dps, "includesFrameworkAgreement": fw, "isPlan": False, "isCancelled": False,
         "linkedNotices": linked, "tedPublicationId": ted, "refOldNoticeTedPublicationId": ref, "noticeNumber": f"{date[:4]}-{nid.split('-')[-1]}"}
    n.update(kw)
    return n


def dps_family(parent="581697-2021", k=32, date="2022-01-15"):
    """A Hansel-like school-furniture DPS: the parent notice and k other buyers' DPS notices pointing to it."""
    fam = [N("Koulukalusteet (DPS)", date="2021-11-10", buyer="0245458-3", main="ContractNotices", dps=True, ted=parent)]
    fam += [N(f"Koulukalusteet {i} (DPS)", date=date, buyer=f"{2000000 + i}-1", dps=True, ref=parent) for i in range(k)]
    return fam


# ---------- 1. notice classification ----------
def test_classify_building_by_alias():
    n = N("Vaaranlammen monitoimitalon irtokalusteet", main="ContractNotices")
    r = P.classify_notice(n, aliases=["Vaaranlammen monitoimitalo"])
    assert r["kind"] == "building_purchase" and "vaaranlammen" in r["why"]


def test_classify_building_by_first_furnishing_words():
    assert P.classify_notice(N("Kirkonkylän koulun ensikertaiskalustus"))["kind"] == "building_purchase"
    assert P.classify_notice(N("Uuden päiväkodin ensikalustus"))["kind"] == "building_purchase"


def test_classify_framework_setup_by_flag_and_retender():
    r = P.classify_notice(N("Irtokalusteiden hankinta 2026", main="ContractNotices", fw=True))
    assert r["kind"] == "framework_setup"
    assert P.classify_notice(N("Toimitilakalusteiden dynaaminen hankintajärjestelmä", main="ContractNotices", dps=True))["kind"] == "framework_setup"


def test_classify_framework_setup_by_title_words():
    assert P.classify_notice(N("Kalusteiden puitejärjestely 2025-2028", main="ContractNotices"))["kind"] == "framework_setup"
    assert P.classify_notice(N("Toimistokalusteet, puitesopimus"))["kind"] == "framework_setup"


@pytest.mark.parametrize("title,fw", [("Minikilpailutus: koulun kalusteet", False),
                                      ("Kalusteet, puitejärjestelyn sisäinen kevennetty kilpailutus", True),
                                      ("Kalusteiden hankinta puitejärjestelyn perusteella, Kirkonkylän koulu", True),
                                      ("Luokkakalusteet DPS:n kautta", False)])
def test_classify_call_off_by_title(title, fw):
    assert P.classify_notice(N(title, fw=fw), aliases=["Kirkonkylän koulu"])["kind"] == "call_off"


def test_classify_call_off_by_dps_flag_on_award():
    assert P.classify_notice(N("Luokka 1 Toimitilakalusteet", dps=True))["kind"] == "call_off"


def test_classify_vaaranlampi_dps_parent_beats_alias(monkeypatch):
    hilma(monkeypatch, dps_family())
    n = N("Vaaranlammen monitoimitalon ensikertaiskalustus", buyer="1978283-1", linked="581697-2021", ref="581697-2021")
    r = P.classify_notice(n, aliases=["Vaaranlammen monitoimitalo"])
    assert r["kind"] == "call_off" and "581697-2021" in r["why"]


def test_classify_call_off_by_parent_shared_with_other_buyers(monkeypatch):
    fam = [N("Kalusteet yhteishankinta", date="2022-01-01", buyer="9999999-9", main="ContractNotices", ted="123-2022", fw=True),
           N("Kalusteet yhteishankinta", date="2022-06-01", buyer="8888888-8", ref="123-2022")]
    hilma(monkeypatch, fam)
    assert P.classify_notice(N("Koulun kalusteet", linked="123-2022"))["kind"] == "call_off"


@pytest.mark.parametrize("title,cpv", [("Teknisen työn työkalut kouluille", "39160000"), ("Päiväkodin ulkokalusteet", "39100000"),
                                       ("Muuttopalvelut ja kalusteiden siirto, kirjasto", "60000000"), ("Kiintokalusteet, koulu", "39100000"),
                                       ("Koulutarvikkeet", "39162000"), ("Siivousaineet", "39830000"),
                                       ("Kierrätyskalusteet", "39100000"), ("Toimistokalusteet", "39130000")])
def test_classify_other(title, cpv):
    assert P.classify_notice(N(title, cpv=cpv))["kind"] == "other"


@pytest.mark.parametrize("title,cpv,kind", [("Irtokalusteet", "39100000", "other"), ("Irtokalusteiden hankinta", "39100000", "other"),
                                            ("Lappeenrannan pääkirjaston kirjahyllyjen hankinta", "39151000", "building_purchase"),
                                            ("Lappeenrannan pääkirjaston kirjahyllyjen hankinta", "30000000", "other"),
                                            ("Tampereen kaupungintalon kalusteet", "39100000", "building_purchase"),
                                            ("Laihian kunta, irtokalusteet uuteen kunnantaloon", "39100000", "building_purchase"),
                                            ("Koulujen kalusteet 2025", "39160000", "other")])
def test_classify_building_needs_a_building(title, cpv, kind):
    assert P.classify_notice(N(title, main="ContractNotices", cpv=cpv))["kind"] == kind


@pytest.mark.parametrize("title", ["Kalusteet", "Koulukalusteet (DPS)", "Kirjaston kalusteet", "Puitejärjestely: kalusteet",
                                   "Minikilpailutus kalusteet", "Laboratoriokalusteet", "Päiväkotien kalusteet", "Sairaalan ensikalustus"])
def test_classify_kind_is_always_one_of_four(title):
    for main in ("ContractNotices", "ContractAwardNotices"):
        for flags in ((False, False), (True, False), (False, True)):
            r = P.classify_notice(N(title, main=main, dps=flags[0], fw=flags[1]), resolve=False)
            assert r["kind"] in KINDS and r["why"]


# ---------- 2. labeller ----------
def test_label_vaaranlampi_is_dps_through_parent(monkeypatch):
    hilma(monkeypatch, dps_family())
    n = N("Vaaranlammen monitoimitalon ensikertaiskalustus", buyer="1978283-1", linked="581697-2021", ref="581697-2021")
    lab = P.label_purchase(n, fetch_xml=False)
    assert lab["label"] == "DPS" and lab["parent"] == "581697-2021" and lab["family_size"] == 33
    assert lab["other_buyers"] == 33 and not lab["own_framework_setup"] and lab["kind"] == "call_off"


def test_label_dps_flag():
    assert P.label_purchase(N("Luokka 1 Toimitilakalusteet", dps=True), fetch_xml=False)["label"] == "DPS"


def test_label_framework_call_off_with_framework_flag_set():
    """v2 called this OPEN (own_framework) because the framework flag is set; it is a call-off."""
    n = N("Koulun kalusteet, puitejärjestelyn sisäinen kevennetty kilpailutus", fw=True)
    assert label_route.label(n)["route"] == "OPEN"
    lab = P.label_purchase(n, fetch_xml=False)
    assert lab["label"] == "FRAMEWORK_CALL_OFF" and not lab["own_framework_setup"]


def test_label_joint_framework_parent(monkeypatch):
    fam = [N("Kalusteiden puitejärjestely", date="2022-01-01", buyer="9999999-9", main="ContractNotices", ted="123-2022", fw=True)]
    hilma(monkeypatch, fam)
    lab = P.label_purchase(N("Koulun kalusteet", linked="123-2022", fw=True), fetch_xml=False)
    assert lab["label"] == "FRAMEWORK_CALL_OFF" and lab["other_buyers"] == 1


def test_label_own_framework_in_another_procedure(monkeypatch):
    fam = [N("Irtokalusteiden hankinta 2021-2025", date="2021-03-01", main="ContractNotices", proc=100, ted="555-2021", fw=True)]
    hilma(monkeypatch, fam)
    lab = P.label_purchase(N("Kirkonkylän koulun kalusteet", proc=200, linked="555-2021"), fetch_xml=False)
    assert lab["label"] == "FRAMEWORK_CALL_OFF" and "own framework" in lab["basis"]


def test_label_own_framework_setup_award(monkeypatch):
    fam = [N("Irtokalusteiden hankinta 2026", date="2025-09-01", main="ContractNotices", proc=300, ted="777-2025", fw=True)]
    hilma(monkeypatch, fam)
    lab = P.label_purchase(N("Irtokalusteiden hankinta 2026", date="2026-01-10", proc=300, linked="777-2025", fw=True), fetch_xml=False)
    assert lab["label"] == "OPEN" and lab["own_framework_setup"] and lab["kind"] == "framework_setup"


def test_label_pre_eforms_framework_call_awarded_in_eforms_is_setup(monkeypatch):
    fam = [N("Irtokalusteiden hankinta 2024", date="2023-05-01", main="ContractNotices", proc=0, nid="OLD-120000", ted="888-2023", fw=True)]
    hilma(monkeypatch, fam)
    lab = P.label_purchase(N("Irtokalusteiden hankinta 2024", date="2024-01-10", proc=400, linked="888-2023", fw=True), fetch_xml=False)
    assert lab["label"] == "OPEN" and lab["own_framework_setup"]


def test_label_puitejarjestely_title_without_call_off_words_is_setup():
    """v2 called this FRAMEWORK (call-off); it creates the buyer's framework, so suppliers can bid: OPEN + own_framework_setup."""
    n = N("Kalusteiden puitejärjestely 2025-2028")
    assert label_route.label(n)["route"] == "FRAMEWORK"
    lab = P.label_purchase(n, fetch_xml=False)
    assert lab["label"] == "OPEN" and lab["own_framework_setup"]


def test_label_own_competition_is_open():
    lab = P.label_purchase(N("Kirkonkylän koulun irtokalusteet"), fetch_xml=False)
    assert lab["label"] == "OPEN" and not lab["own_framework_setup"]


def test_label_family_published_after_as_of_is_ignored(monkeypatch):
    fam = [N("Kalusteet", date="2021-01-01", buyer="9999999-9", main="ContractNotices", ted="321-2021"),
           N("Kalusteet (DPS)", date="2025-06-01", buyer="8888888-8", dps=True, ref="321-2021")]
    hilma(monkeypatch, fam)
    n = N("Koulun kalusteet", date="2024-02-01", linked="321-2021")
    assert P.label_purchase(n, as_of="2025-03-20", fetch_xml=False)["label"] == "FRAMEWORK_CALL_OFF"
    assert P.label_purchase(n, as_of=None, fetch_xml=False)["label"] == "DPS"


XML = """<?xml version="1.0" encoding="UTF-8"?>
<ContractAwardNotice xmlns="urn:oasis:names:specification:ubl:schema:xsd:ContractAwardNotice-2"
  xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
  xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
  xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"
  xmlns:efac="http://data.europa.eu/p27/eforms-ubl-extension-aggregate-components/1"
  xmlns:efext="http://data.europa.eu/p27/eforms-ubl-extensions/1">
 <ext:UBLExtensions><ext:UBLExtension><ext:ExtensionContent><efext:EformsExtension><efac:NoticeResult>
  {contracts}
 </efac:NoticeResult></efext:EformsExtension></ext:ExtensionContent></ext:UBLExtension></ext:UBLExtensions>
 <cbc:IssueDate>2024-05-13+03:00</cbc:IssueDate>
 <cac:TenderResult><cbc:AwardDate>2000-01-01Z</cbc:AwardDate></cac:TenderResult>
</ContractAwardNotice>"""


def sc(award=None, issue=None):
    a = f"<cbc:AwardDate>{award}</cbc:AwardDate>" if award else ""
    i = f"<cbc:IssueDate>{issue}</cbc:IssueDate>" if issue else ""
    return f"<efac:SettledContract><cbc:ID>CON-1</cbc:ID>{a}{i}</efac:SettledContract>"


def test_decision_date_prefers_bt1451_and_ignores_placeholders():
    x = XML.format(contracts=sc("2024-03-21+00:00", "2024-04-16+00:00") + sc("2024-03-25Z"))
    d, basis = P.decision_date(x)
    assert d == "2024-03-21" and "BT-1451" in basis


def test_decision_date_falls_back_to_contract_issue_date():
    d, basis = P.decision_date(XML.format(contracts=sc(issue="2024-04-16+00:00")))
    assert d == "2024-04-16" and "BT-145 " in basis
    assert P.decision_date(XML.format(contracts="")) == (None, None)
    assert P.decision_date("not xml") == (None, None)


def test_label_decided_on_from_cached_xml(monkeypatch, tmp_path):
    monkeypatch.undo()  # restore the real fetch_notice_json, keep the network off below
    monkeypatch.setattr(br, "search", lambda body: (_ for _ in ()).throw(AssertionError("network")))
    monkeypatch.setattr(P, "CACHE", str(tmp_path))
    n = N("Kirkonkylän koulun kalusteet", date="2024-05-14", nid="EF-9397")
    x = XML.format(contracts=sc("2024-03-21+00:00", "2024-04-16+00:00"))
    json.dump({"id": 9397, "eForm": base64.b64encode(x.encode()).decode()}, open(tmp_path / "notice_9397.json", "w"))
    monkeypatch.setattr(P.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network")))
    lab = P.label_purchase(n)
    assert lab["decided_on"] == "2024-03-21" and lab["published_on"] == "2024-05-14" and "BT-1451" in lab["decided_basis"]


def test_label_old_notice_has_no_decided_on_and_no_fetch(monkeypatch):
    called = []
    monkeypatch.setattr(P, "fetch_notice_xml", lambda nid: called.append(nid))
    lab = P.label_purchase(N("Kirjaston kalusteet", nid="OLD-150584", proc=0))
    assert lab["decided_on"] is None and not called and lab["url"] == "hilma:2024-150584"


# ---------- v2 labeller reproduction ----------
@pytest.mark.parametrize("make", [
    lambda: N("Luokka 1 Toimitilakalusteet (DPS)"),
    lambda: N("Kalusteiden puitejärjestely 2025-2028"),
    lambda: N("Irtokalusteet", fw=True),
    lambda: N("Vaaranlammen ensikertaiskalustus", linked="581697-2021"),
    lambda: N("Koulun kalusteet", linked="123-2022"),
    lambda: N("Koulun kalusteet"),
])
def test_label_v2_reproduces_label_route(monkeypatch, make):
    fam = dps_family(k=3) + [N("Kalusteet", date="2022-01-01", buyer="9999999-9", main="ContractNotices", ted="123-2022")]
    hilma(monkeypatch, fam)
    n = make()
    label_route.parent_family.cache_clear()
    assert P.label_v2(n) == label_route.label(n)


# ---------- 3. buyer identity ----------
def test_buyer_ids_unit_owner_then_user_dedup():
    unit = {"owner_ids": ["0245458-3", " 0245458-3"], "primary_buyer_id": "0245458-3", "user_ids": ["0244688-2", "0245458-3", ""]}
    assert P.buyer_ids(unit) == ["0245458-3", "0244688-2"]


def test_buyer_ids_case_file():
    case = {"project": {"owner_ids": ["1111111-1"], "buyer": {"name": "x", "country": "FI", "buyer_id": "2222222-2", "user_ids": ["3333333-3", "1111111-1"]}}}
    assert P.buyer_ids(case) == ["1111111-1", "2222222-2", "3333333-3"]
    assert P.buyer_ids(case["project"]) == ["1111111-1", "2222222-2", "3333333-3"]
    assert P.buyer_ids({}) == []


# ---------- 4. product filter ----------
def furniture_examples():
    titles = []
    for f in ("results_dev.json", "results_test.json"):
        rows = json.load(open(os.path.join(ROOT, "route_test", f)))["rows"]
        titles += [r["title"] for r in rows] + [r["why_v2"].split(": ", 1)[-1] for r in rows if ": " in r["why_v2"]]
    words = route_predict.LOOSE.pattern.split("|") + route_predict.NOT_LOOSE.pattern.split("|")
    titles += [w for w in words] + [w.upper() for w in words] + [f"Koulun {w}t" for w in words]
    titles += ["Päiväkodin ulkokalusteet", "Kiintokalusteet ja irtokalusteet", "Koulutarvikkeet ja kalusteet", "Toimistotuolit",
               "Huonekalut", "MÖBLER till skolan", "Laboratoriokalusteet", "Kalustesuunnittelu", "Leikkivälineet", "", None,
               "Aidat ja kalusteet", "Virikekalusteet", "Kierrätetyt kalusteet", "Teknisen työn työkalut"]
    for p in glob.glob(os.path.join(ROOT, "cases", "heldout", "raw", "*.json")) + glob.glob(os.path.join(ROOT, "cases", "heldout", "r2", "raw", "*.json")):
        try:
            raw = json.load(open(p))
        except (OSError, ValueError):
            continue
        for v in raw.values() if isinstance(raw, dict) else []:
            for x in v if isinstance(v, list) else []:
                if isinstance(x, dict) and isinstance(x.get("titleFi"), str):
                    titles.append(x["titleFi"])
    return titles


def test_furniture_match_reproduces_loose_furniture_exactly():
    titles = furniture_examples()
    assert len(titles) > 150
    for t in titles:
        for cpv in ("39160000", "39100000 39830000", "45000000", ""):
            n = {"titleFi": t, "cpvCodes": cpv}
            assert P.product_match(n) == route_predict.loose_furniture(n), t
            assert P.product_match(n, "furniture") == route_predict.loose_furniture(n), t


def test_furniture_yaml_words_equal_route_predict_regexes():
    m = P.industry_match("furniture")
    assert m["title"].pattern == route_predict.LOOSE.pattern and m["exclude"].pattern == route_predict.NOT_LOOSE.pattern
    assert m["cpv_prefixes"] == ("39",) and m["cpv_is_enough"] is False


def test_other_industries_match():
    assert P.product_match({"titleFi": "Ultraäänilaitteet", "cpvCodes": "33112000"}, "medical_equipment")
    assert P.product_match({"titleFi": "Hankinta", "cpvCodes": "33100000"}, "medical_equipment")
    assert not P.product_match({"titleFi": "Hankinta", "cpvCodes": "33141000"}, "medical_equipment")
    assert not P.product_match({"titleFi": "Hoitotarvikkeet", "cpvCodes": "33100000"}, "medical_equipment")
    assert P.product_match({"titleFi": "Massaspektrometri", "cpvCodes": "38000000"}, "lab_equipment")
    assert P.product_match({"titleFi": "Hankinta", "cpvCodes": "38430000"}, "lab_equipment")
    assert not P.product_match({"titleFi": "Vesimittarit", "cpvCodes": "38420000"}, "lab_equipment")
    assert not P.product_match({"titleFi": "Koulun kalusteet", "cpvCodes": "39160000"}, "medical_equipment")


# ---------- 5. leakage guards ----------
OULU = "0187690-1"


def saari_like():
    """Oulu central library Saari: prediction date 20.3.2025 is after its own award (20.10.2024, procedure 8386)."""
    return [N("Oulun pääkirjaston irtaimistohankinnat 2024-2026; kirjahylly- ja lehtikalusteet", date="2024-10-20", buyer=OULU, proc=8386,
              linked="363560-2024"),
            N("Oulun pääkirjaston irtaimistohankinnat 2024-2026; kirjahylly- ja lehtikalusteet", date="2024-06-19", buyer=OULU, proc=8386,
              main="ContractNotices", ted="363560-2024"),
            N("Luokka 1 Toimitilakalusteet (DPS)", date="2023-05-01", buyer=OULU, proc=100, dps=True)]


def test_saari_regression_own_award_excluded(monkeypatch):
    hilma(monkeypatch, saari_like())
    leak = P.predict_route([OULU], dt.date(2025, 3, 20), None)
    assert leak["v2"] == "OPEN" and leak["basis_notice"]["procedure"] == 8386  # what happened in route_test/buildings.md
    for excl in (8386, "8386", [8386], ["8386", None]):
        p = P.predict_route([OULU], dt.date(2025, 3, 20), excl)
        assert p["v2"] == "DPS" and p["route"] == "DPS", excl
        assert p["basis_notice"]["procedure"] == 100 and p["excluded"]["procedures"] == [8386]


def test_parent_family_after_as_of_not_used(monkeypatch):
    fam = [N("Kalusteet", date="2021-01-01", buyer="9999999-9", main="ContractNotices", ted="111-2021"),
           N("Kalusteet (DPS)", date="2025-06-01", buyer="8888888-8", dps=True, ref="111-2021")]
    past = N("Koulun kalusteet", date="2024-01-10", buyer=OULU, proc=500, linked="111-2021")
    hilma(monkeypatch, fam + [past])
    p = P.predict_route([OULU], dt.date(2025, 3, 20), None)
    assert p["v2"] == "FRAMEWORK" and p["route"] == "FRAMEWORK_CALL_OFF"
    later = P.predict_route([OULU], dt.date(2025, 7, 1), None)
    assert later["v2"] == "DPS"


def test_v2_leaks_when_search_ignores_the_date(monkeypatch):
    """route_test v2 trusts the index's date filter; predict_route filters the result again."""
    hilma(monkeypatch, [N("Koulun kalusteet (DPS)", date="2025-04-01", buyer=OULU, dps=True),
                        N("Koulun kalusteet", date="2024-04-01", buyer=OULU, main="ContractNotices")])
    assert route_predict.predict([OULU], dt.date(2025, 3, 20), exclude_procedure=-1)["v2"] == "DPS"
    assert P.predict_route([OULU], dt.date(2025, 3, 20), None)["v2"] == "OPEN"


def test_notices_after_as_of_ignored_even_if_search_returns_them(monkeypatch):
    hilma(monkeypatch, [N("Koulun kalusteet (DPS)", date="2025-04-01", buyer=OULU, dps=True),
                        N("Koulun kalusteet", date="2024-04-01", buyer=OULU, main="ContractNotices")])
    p = P.predict_route([OULU], dt.date(2025, 3, 20), None)
    assert p["v2"] == "OPEN" and p["evidence"]["past_awards"] == 0


def test_old_notices_not_dropped_by_procedure_zero(monkeypatch):
    old = N("Kalusteet (DPS)", date="2023-01-10", buyer=OULU, proc=0, nid="OLD-100001", dps=True)
    other_old = N("Kirjaston kalusteet", date="2024-02-10", buyer=OULU, proc=0, nid="OLD-100002")
    hilma(monkeypatch, [old, other_old])
    for excl in (None, 0, "0"):
        p = P.predict_route([OULU], dt.date(2025, 3, 20), excl)
        assert p["evidence"]["past_awards"] == 2 and p["basis_notice"]["notice"] == "OLD-100002", excl
    p = P.predict_route([OULU], dt.date(2025, 3, 20), 0, exclude_notices=["OLD-100002"])
    assert p["v2"] == "DPS" and p["basis_notice"]["notice"] == "OLD-100001"


def test_owner_and_user_ids(monkeypatch):
    senaatti, hospital = "1234567-8", "0244688-2"
    hilma(monkeypatch, [N("Luokka 1 Toimitilakalusteet (DPS)", date="2022-12-30", buyer=hospital, dps=True),
                        N("Toimitilakalusteet", date="2021-01-01", buyer=senaatti, main="ContractNotices")])
    assert P.predict_route([senaatti], dt.date(2023, 8, 29), None)["v2"] == "OPEN"
    unit = {"owner_ids": [senaatti], "user_ids": [hospital, senaatti]}
    assert P.predict_route(P.buyer_ids(unit), dt.date(2023, 8, 29), None)["v2"] == "DPS"


def test_unknown_when_no_history(monkeypatch):
    hilma(monkeypatch, [])
    p = P.predict_route(["7777777-7"], "2025-01-01", None)
    assert p["v2"] == "UNCLEAR" and p["route"] == "UNKNOWN" and p["basis_notice"] is None


def test_predict_route_reproduces_v2_when_nothing_leaks(monkeypatch):
    hist = saari_like()[2:] + [N("Koulun kalusteet", date="2022-04-01", buyer=OULU, main="ContractNotices"),
                               N("Kalusteet", date="2022-09-01", buyer=OULU, linked="111-2021"),
                               N("Ulkokalusteet", date="2023-09-01", buyer=OULU),
                               N("Kalusteet", date="2021-01-01", buyer="9999999-9", main="ContractNotices", ted="111-2021")]
    hilma(monkeypatch, hist, honor_dates=True)  # an index that honours the date filter: then v2 and predict_route agree
    for as_of in (dt.date(2022, 6, 1), dt.date(2023, 1, 1), dt.date(2025, 3, 20)):
        route_predict.buyer_notices.cache_clear(); label_route.parent_family.cache_clear()
        old = route_predict.predict([OULU], as_of, exclude_procedure=-1)
        new = P.predict_route([OULU], as_of, None)
        assert (new["v1"], new["v2"], new["evidence"]) == (old["v1"], old["v2"], old["evidence"]), as_of
        assert new["basis_notice"]["notice"] == old["basis_notice"]["notice"]


def test_predict_route_v3_labeller(monkeypatch):
    hilma(monkeypatch, [N("Koulun kalusteet, puitejärjestelyn sisäinen kevennetty kilpailutus", date="2024-01-01", buyer=OULU, fw=True)])
    assert P.predict_route([OULU], "2025-01-01", None)["v2"] == "OPEN"
    assert P.predict_route([OULU], "2025-01-01", None, labeller="v3")["route"] == "FRAMEWORK_CALL_OFF"


# ---------- 6. links ----------
@pytest.mark.parametrize("n,url", [
    ({"id": "EF-9397", "noticeId": 9397, "procedureId": 7199}, "https://www.hankintailmoitukset.fi/fi/public/procedure/7199/enotice/9397/"),
    ({"id": "EF-9397", "procedureId": "7199"}, "https://www.hankintailmoitukset.fi/fi/public/procedure/7199/enotice/9397/"),
    ({"id": "OLD-126995", "procedureId": 0, "noticeNumber": "2023-126995", "tedPublicationId": "250608-2023"},
     "https://ted.europa.eu/en/notice/-/detail/250608-2023"),
    ({"id": "OLD-1", "procedureId": 0, "noticeNumber": "2023-000001", "refOldNoticeTedPublicationId": "581697-2021"},
     "https://ted.europa.eu/en/notice/-/detail/581697-2021"),
    ({"id": "OLD-2", "procedureId": 0, "noticeNumber": "2023-000002", "noticeOjsNumber": "2023/S 084-250608"},
     "https://ted.europa.eu/en/notice/-/detail/250608-2023"),
    ({"id": "OLD-150584", "procedureId": 0, "noticeNumber": "2024-150584", "tedPublicationId": None}, "hilma:2024-150584"),
    ({"id": "OLD-3", "noticeNumber": "2024-000003", "refOldNoticeTedPublicationId": "d81aa3f4-c3a3-456f-bc75-c3718c70905e-01"}, "hilma:2024-000003"),
    ({"id": "EF-5", "procedureId": 0, "noticeNumber": "2024-000005"}, "hilma:2024-000005"),
    ({"id": "OLD-4"}, "hilma:OLD-4"),
])
def test_notice_url(n, url):
    assert P.notice_url(n) == url
    assert "procedure/0/" not in P.notice_url(n) and "procedure/None" not in P.notice_url(n)
