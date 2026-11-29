"""forecasts/club_terms.py with fake Hilma answers (no network)."""
import forecasts.club_terms as CT

CALL = {"id": "EF-1", "procedureId": "1", "datePublished": "2026-09-16T00:00:00Z", "mainType": "ContractNotices",
        "titleFi": "Irtokalusteet", "organisationNameFi": "Numera Palvelut Oy"}
AWARD = dict(CALL, id="EF-2", datePublished="2026-10-07T00:00:00Z", mainType="ContractAwardNotices")
RERUN = dict(CALL, id="EF-3", procedureId="2", datePublished="2026-10-07T00:00:00Z")
LATER = dict(CALL, id="EF-4", procedureId="2", datePublished="2026-12-01T00:00:00Z", mainType="ContractAwardNotices")
OTHER = dict(CALL, id="EF-5", organisationNameFi="Sarastia Oy")
XML = {
    "1": '<cbc:Description languageID="FIN">Sopimuskausi on 1.1.2025-31.12.2026. Hinta on kiinteä.</cbc:Description>',
    "2": '<efbc:WinnerSelectionStatusCode listName="winner-selection-status">clos-nw</efbc:WinnerSelectionStatusCode>',
    "3": ('<cac:TenderSubmissionDeadlinePeriod><cbc:EndDate>2026-11-09+00:00</cbc:EndDate></cac:TenderSubmissionDeadlinePeriod>'
          '<cbc:Note languageID="FIN">Sopimusta voidaan jatkaa kahdella (2) optiokaudella.</cbc:Note>'),
    "4": '<efbc:WinnerSelectionStatusCode listName="winner-selection-status">selec-w</efbc:WinnerSelectionStatusCode>',
}


def fake(monkeypatch, notices):
    monkeypatch.setattr(CT.br, "search", lambda q: [dict(n) for n in notices])
    monkeypatch.setattr(CT.P, "fetch_notice_xml", lambda nid: XML.get(str(nid)))
    monkeypatch.setattr(CT.P, "notice_url", lambda n: f"https://example/{n['id']}")


def test_no_winner_then_new_call_is_re_tendering(monkeypatch):
    fake(monkeypatch, [CALL, AWARD, RERUN, OTHER])
    r = CT.club_terms("Numera Palvelut Oy", "Irtokalusteet", as_of="2026-11-29")
    assert r["status"] == "re-tendering: no holders yet"
    assert [x["notice"] for x in r["notices"]] == ["EF-1", "EF-2", "EF-3"]  # other owner dropped
    assert r["open_calls"][-1]["notice"] == "EF-3" and r["open_calls"][-1]["bids_due"] == "2026-11-09"
    assert r["term_quotes"][-1]["quotes"] == ["Sopimusta voidaan jatkaa kahdella (2) optiokaudella."]


def test_as_of_hides_later_notices(monkeypatch):
    fake(monkeypatch, [CALL, AWARD, RERUN, LATER])
    assert CT.club_terms("Numera Palvelut Oy", "Irtokalusteet", as_of="2026-11-29")["status"].startswith("re-tendering")
    assert CT.club_terms("Numera Palvelut Oy", "Irtokalusteet", as_of="2026-12-02")["status"] == "awarded"
    assert CT.club_terms("Numera Palvelut Oy", "Irtokalusteet", as_of="2026-09-20")["status"] == "call only"


def test_sentences_keep_term_lines_only(monkeypatch):
    fake(monkeypatch, [CALL])
    r = CT.club_terms("Numera Palvelut Oy", "Irtokalusteet", as_of="2026-11-29")
    assert r["term_quotes"][-1]["quotes"] == ["Sopimuskausi on 1.1.2025-31.12.2026."]
