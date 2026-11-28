import json, os, urllib.request, time
SEARCH = "https://api.hankintailmoitukset.fi/avp/eformnotices/docs/search"
FIELDS = ("id,noticeNumber,datePublished,titleFi,cpvCodes,organisationNameFi,organisationNationalRegistrationNumber,"
          "includesFrameworkAgreement,includesDynamicPurcharingSystem,isPlan,mainType,type,procedureType,"
          "winnerOrganisations,descriptionFi,isCancelled")
def search(body):
    body = {"select": FIELDS, "top": 100, "count": True, **body}
    for i in range(4):
        try:
            req = urllib.request.Request(SEARCH, data=json.dumps(body).encode(), method="POST", headers={
                "Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"], "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            err = e; time.sleep(2*(i+1))
    raise err

import base64, re
import xml.etree.ElementTree as ET
SCR = os.environ.get("MONEY_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")) + "/"; os.makedirs(SCR, exist_ok=True)
def fetch_xml(nid):
    nid = str(nid).replace("EF-","")
    p = SCR + f"xml/{nid}.xml"
    if os.path.exists(p): return open(p).read()
    os.makedirs(SCR + "xml", exist_ok=True)
    for i in range(6):
        try:
            time.sleep(0.4)
            req = urllib.request.Request(f"https://api.hankintailmoitukset.fi/avp-eforms/external-read/v1/notice/{nid}",
                headers={"Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"]})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
            x = base64.b64decode(json.loads(raw)['eForm']).decode()
            open(p, "w").write(x); return x
        except Exception as e:
            err = e; time.sleep(5*(i+1)**2 if getattr(e,'code',0)==429 else 2*(i+1))
    raise err

def ln(e): return e.tag.split('}')[1] if '}' in e.tag else e.tag
def parse(nid):
    """Pull value/bid facts out of an eForms notice. Returns dict."""
    root = ET.fromstring(fetch_xml(nid))
    def txt(e): return (e.text or "").strip()
    out = {"notice_type": None, "lots": {}, "est_total": None, "amounts": []}
    # path-aware walk for money
    def walk(e, path):
        p = path + [ln(e)]
        if ln(e) in ("EstimatedOverallContractAmount", "EstimatedOverallFrameworkContractAmount", "PayableAmount", "TotalAmount",
                     "MaximumValueAmount", "FrameworkMaximumAmount", "EstimatedOverallFrameworkAmount", "ValueAmount") and txt(e):
            out["amounts"].append(("/".join(p[-4:]), ln(e), txt(e), e.get("currencyID")))
        if ln(e) == "StatisticsNumeric":
            pass
        for c in e: walk(c, p)
    walk(root, [])
    # lots
    for lot in root.iter():
        if ln(lot) == "ProcurementProjectLot":
            lid = next((txt(c) for c in lot if ln(c) == "ID"), None)
            pp = next((c for c in lot if ln(c) == "ProcurementProject"), None)
            name = next((txt(c) for c in pp if ln(c) == "Name"), "") if pp is not None else ""
            est = None
            if pp is not None:
                for e in pp.iter():
                    if ln(e) == "EstimatedOverallContractAmount": est = (float(txt(e)), e.get("currencyID"))
            out["lots"][lid] = {"name": name, "estimate": est}
    # results: lot results with bids
    for lr in root.iter():
        if ln(lr) == "LotResult":
            lid = None; bids = None; tenders = []; stats = {}
            for e in lr.iter():
                if ln(e) == "TenderLot" or ln(e) == "FrameworkAgreement": pass
                if ln(e) == "ID" and e.get("schemeName") == "Lot": lid = txt(e)
            for e in lr.iter():
                if ln(e) == "ReceivedSubmissionsStatistics":
                    code = next((txt(c) for c in e if ln(c) == "StatisticsCode"), None)
                    num = next((txt(c) for c in e if ln(c) == "StatisticsNumeric"), None)
                    stats[code] = int(float(num))
            if "tenders" in stats: bids = stats["tenders"]
            elif stats: bids = max(stats.values())
            lot_tender_ids = [txt(e) for e in lr.iter() if ln(e) == "ID" and e.get("schemeName") == "tender"]
            out.setdefault("results", []).append({"lot": lid, "bids": bids, "stats": stats, "tenders": lot_tender_ids})
    # tender amounts
    tamt = {}
    for lt in root.iter():
        if ln(lt) == "LotTender":
            tid = next((txt(c) for c in lt if ln(c) == "ID"), None)
            amt = None
            for e in lt.iter():
                if ln(e) == "PayableAmount": amt = (float(txt(e)), e.get("currencyID"))
            if amt is not None or tid not in tamt: tamt[tid] = amt
    out["tender_amounts"] = tamt
    out["notice_results"] = [(txt(e), e.get("currencyID")) for e in root.iter() if ln(e) == "TotalAmount"]
    d = [txt(e) for e in root.iter() if ln(e) == "EndDate"]
    out["end_dates"] = d[:3]
    title = next((txt(e) for p in root.iter() if ln(p) == "ProcurementProject" for e in p if ln(e) == "Name"), "")
    out["title"] = title
    return out
