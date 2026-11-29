"""TED client for eval_intl: disk cache, polite rate limit, retry with backoff, and the exam-country guard.

Every HTTP response is cached under eval_intl/.cache/ together with the request (query text or URL) and a small `meta`
record, so `audit_cache.py` can prove what was asked. The guard (`check_equipment_query`) is the single choke point for
any query that touches equipment CPVs (33*/38*): it raises for exam countries unless the caller passes the freeze commit,
which only run_exam.py is meant to do.
"""
import hashlib, json, os, re, threading, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("EVAL_INTL_CACHE", os.path.join(HERE, ".cache"))
API = "https://api.ted.europa.eu/v3/notices/search"
XML_URL = "https://ted.europa.eu/en/notice/{}/xml"

EU_EEA = ("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE "
          "ISL LIE NOR").split()


def is_exam(iso3):
    """Protocol split: a country is exam iff int(sha1(ISO3), 16) % 3 == 0."""
    return int(hashlib.sha1(iso3.upper().encode()).hexdigest(), 16) % 3 == 0


EXAM = frozenset(c for c in EU_EEA if is_exam(c))
PRACTICE = frozenset(c for c in EU_EEA if not is_exam(c))
assert EXAM == {"AUT", "BEL", "BGR", "CZE", "HUN", "MLT", "POL", "SVK", "ESP"}, EXAM


class ExamCountryError(RuntimeError):
    """Raised when code asks for equipment outcomes (CPV 33*/38*) of an exam country before the freeze."""


# --- exam-country guard ---------------------------------------------------------------------------------------------
_EQUIP_CPV = re.compile(r"\b3[38]\d*\*?")
_CPV_CLAUSE = re.compile(r"classification-cpv\s*(?:IN\s*\(([^)]*)\)|=\s*([0-9*]+))", re.I)
_COUNTRY_CLAUSE = re.compile(r"buyer-country\s*(?:IN\s*\(([^)]*)\)|=\s*([A-Z]{3}))", re.I)


def equipment_cpvs(query):
    """CPV codes/patterns 33*/38* referenced in an expert query's classification-cpv clauses."""
    out = []
    for m in _CPV_CLAUSE.finditer(query):
        for tok in re.split(r"[\s,]+", (m.group(1) or m.group(2) or "")):
            if tok.startswith(("33", "38")):
                out.append(tok)
    return out


def query_countries(query):
    """ISO3 codes in the query's buyer-country clauses (None if the query has no country restriction)."""
    found = []
    for m in _COUNTRY_CLAUSE.finditer(query):
        found += [t.upper() for t in re.split(r"[\s,]+", (m.group(1) or m.group(2) or "")) if t]
    return found or None


EXCLUDE_EXAM = "NOT buyer-country IN (" + " ".join(sorted(EXAM)) + ")"
_NOT_COUNTRY = re.compile(r"\bNOT\s+buyer-country\s+IN\s*\([^)]*\)", re.I)


def positive_countries(query):
    """buyer-country restriction of a query, ignoring `NOT buyer-country IN (...)` exclusions."""
    return query_countries(_NOT_COUNTRY.sub(" ", query))


def check_equipment_query(query, freeze_commit=None):
    """Single choke point for equipment queries. Raises ExamCountryError if the query asks for CPV 33*/38* notices and is
    not restricted to practice countries, or does not exclude exam-country co-buyers (joint cross-border notices list
    several buyer countries), unless an explicit freeze commit (a 40-hex git hash) is passed."""
    if not equipment_cpvs(query):
        return
    if freeze_commit is not None:
        if not re.fullmatch(r"[0-9a-f]{40}", str(freeze_commit)):
            raise ExamCountryError("freeze_commit must be a full git commit hash")
        return
    if EXCLUDE_EXAM not in query:
        raise ExamCountryError("equipment query must exclude exam-country co-buyers: add ted.EXCLUDE_EXAM")
    countries = positive_countries(query)
    if not countries:
        raise ExamCountryError("equipment query without a buyer-country restriction could return exam-country outcomes")
    bad = sorted(set(countries) & EXAM)
    if bad:
        raise ExamCountryError(f"equipment outcomes requested for exam countries {bad} before the freeze")
    unknown = sorted(set(countries) - PRACTICE)
    if unknown:
        raise ExamCountryError(f"equipment query for non-practice countries {unknown}")


def guard_outcome_country(country, freeze_commit=None):
    """Raise unless outcomes may be fetched for this buyer country."""
    if freeze_commit is not None and re.fullmatch(r"[0-9a-f]{40}", str(freeze_commit)):
        return
    if country in EXAM:
        raise ExamCountryError(f"outcomes for exam country {country} before the freeze")
    if country not in PRACTICE:
        raise ExamCountryError(f"outcomes for non-EU/EEA country {country}")


# --- HTTP with cache, rate limit and retry -------------------------------------------------------------------------
_lock = threading.Lock()
_last = [0.0]
MIN_INTERVAL = 0.36  # <= ~2.8 requests per second overall
STATS = {"http": 0, "cache": 0}


def _throttle():
    with _lock:
        wait = _last[0] + MIN_INTERVAL - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()


def _http(url, data=None, timeout=90):
    err = None
    for attempt in range(7):
        _throttle()
        try:
            req = urllib.request.Request(url, data=data, method="POST" if data else "GET",
                                         headers={"Content-Type": "application/json", "User-Agent": "eval-intl/0.1"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                STATS["http"] += 1
                return r.read()
        except urllib.error.HTTPError as e:
            err = e
            if e.code == 429 or e.code >= 500:
                time.sleep(min(60, 2 ** attempt * 1.5))
                continue
            raise
        except Exception as e:  # timeouts, resets
            err = e
            time.sleep(min(60, 2 ** attempt * 1.5))
    raise err


def _key(s):
    return hashlib.sha1(s.encode()).hexdigest()


def search(query, fields, limit=250, page=1, meta=None, freeze_commit=None):
    """One page of an expert-query search (cached)."""
    check_equipment_query(query, freeze_commit)
    body = {"query": query, "fields": list(fields), "limit": limit, "page": page}
    raw = json.dumps(body, sort_keys=True)
    path = os.path.join(CACHE, "search", _key(raw) + ".json")
    if os.path.exists(path):
        STATS["cache"] += 1
        with open(path) as f:
            return json.load(f)["response"]
    resp = json.loads(_http(API, json.dumps(body).encode()))
    if equipment_cpvs(query) and freeze_commit is None:
        # belt and braces: never keep an exam-country notice from an equipment query (not even on disk)
        kept = [n for n in resp.get("notices", []) if not (set(n.get("buyer-country") or []) & EXAM)]
        meta = dict(meta or {}, dropped_exam_notices=len(resp.get("notices", [])) - len(kept))
        resp["notices"] = kept
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"kind": "search", "url": API, "request": body, "meta": meta or {}, "response": resp}, f)
    os.replace(tmp, path)
    return resp


def search_all(query, fields, meta=None, max_pages=60, freeze_commit=None):
    """All notices for a query via page mode (TED page mode stops at 15 000 results; callers split by date)."""
    out, page = [], 1
    while True:
        r = search(query, fields, 250, page, meta, freeze_commit)
        out += r.get("notices", [])
        total = r.get("totalNoticeCount", 0)
        if len(r.get("notices", [])) < 250 or len(out) >= total or page >= max_pages:
            return out, total
        page += 1


def fetch_xml(pubno, meta=None, freeze_commit=None):
    """Notice XML (cached). For equipment notices, meta must say the buyer country, which the guard checks."""
    meta = meta or {}
    if meta.get("purpose") == "outcome":
        guard_outcome_country(meta.get("country"), freeze_commit)
    url = XML_URL.format(pubno)
    path = os.path.join(CACHE, "xml", pubno + ".xml")
    if os.path.exists(path):
        STATS["cache"] += 1
        with open(path, "rb") as f:
            return f.read()
    data = _http(url)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "wb") as f:
        f.write(data)
    os.replace(path + ".tmp", path)
    with open(path[:-4] + ".meta.json", "w") as f:
        json.dump({"kind": "xml", "url": url, "meta": meta}, f)
    return data


# --- XML parsing (old TED schema R2.0.x and eForms) ----------------------------------------------------------------
import xml.etree.ElementTree as ET


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _text(el):
    return " ".join(" ".join(el.itertext()).split()) if el is not None else ""


def _iter(root, name):
    for el in root.iter():
        if _local(el.tag) == name:
            yield el


def _first(root, name):
    return next(_iter(root, name), None)


def parse_notice(data):
    """Extract the fields eval_intl needs from either schema. Returns a dict with keys: schema, country, buyer_name,
    buyer_id, buyer_city, title, description, main_cpv, duration_months, start, end, form."""
    root = ET.fromstring(data)
    if _local(root.tag) == "TED_EXPORT":
        return _parse_r2(root)
    return _parse_eforms(root)


def _lang_pick(els, prefer=("EN",)):
    """In TED_EXPORT, FORM_SECTION has one form per language; pick the original-language one (LG_ORIG) else first."""
    return els[0] if els else None


def _parse_r2(root):
    out = {"schema": "R2"}
    cd = _first(root, "CODED_DATA_SECTION")
    lg_orig = _text(_first(cd, "LG_ORIG")) if cd is not None else ""
    fs = _first(root, "FORM_SECTION")
    forms = [el for el in list(fs)] if fs is not None else []
    form = None
    for el in forms:
        if el.get("CATEGORY") == "ORIGINAL" or el.get("LG") == lg_orig:
            form = el
            break
    form = form if form is not None else (forms[0] if forms else root)
    out["form"] = _local(form.tag) + (":" + form.get("FORM", "") if form.get("FORM") else "")
    ca = _first(form, "CONTRACTING_BODY")
    addr = _first(ca, "ADDRESS_CONTRACTING_BODY") if ca is not None else None
    out["buyer_name"] = _text(_first(addr, "OFFICIALNAME")) if addr is not None else ""
    out["buyer_id"] = _text(_first(addr, "NATIONALID")) if addr is not None else ""
    out["buyer_city"] = _text(_first(addr, "TOWN")) if addr is not None else ""
    c = _first(addr, "COUNTRY") if addr is not None else None
    out["country_iso2"] = c.get("VALUE", "") if c is not None else ""
    obj = _first(form, "OBJECT_CONTRACT")
    out["title"] = _text(_first(obj, "TITLE")) if obj is not None else ""
    cpv = _first(obj, "CPV_MAIN") if obj is not None else None
    code = _first(cpv, "CPV_CODE") if cpv is not None else None
    out["main_cpv"] = code.get("CODE", "") if code is not None else ""
    descr = [_text(_first(obj, "SHORT_DESCR"))] if obj is not None else []
    for od in (_iter(obj, "OBJECT_DESCR") if obj is not None else []):
        d = _first(od, "SHORT_DESCR")
        if d is not None:
            descr.append(_text(d))
    out["description"] = " ".join(x for x in descr if x)
    out["lot_main_cpvs"] = []
    dur = start = end = None
    for od in (_iter(obj, "OBJECT_DESCR") if obj is not None else []):
        for cm in _iter(od, "CPV_MAIN"):
            cc = _first(cm, "CPV_CODE")
            if cc is not None:
                out["lot_main_cpvs"].append(cc.get("CODE", ""))
        d = _first(od, "DURATION")
        if d is not None and dur is None:
            try:
                v = float(_text(d))
                t = (d.get("TYPE") or "MONTH").upper()
                dur = v if t == "MONTH" else v / 12.0 if t == "YEAR" else v / 30.44
            except ValueError:
                pass
        s, e = _first(od, "DATE_START"), _first(od, "DATE_END")
        if s is not None and start is None:
            start = _text(s)
        if e is not None and end is None:
            end = _text(e)
    out["duration_months"], out["start"], out["end"] = dur, start, end
    # award date of the contract (F03 AWARD_CONTRACT/AWARDED_CONTRACT/DATE_CONCLUSION_CONTRACT)
    dc = _first(form, "DATE_CONCLUSION_CONTRACT")
    out["award_date"] = _text(dc) if dc is not None else None
    return out


def _parse_eforms(root):
    out = {"schema": "eForms", "form": _local(root.tag)}
    # buyer: cac:ContractingParty/cac:Party/cac:PartyIdentification/cbc:ID -> organisation in efac:Organizations
    buyer_org_id = None
    cp = _first(root, "ContractingParty")
    if cp is not None:
        pid = _first(cp, "PartyIdentification")
        buyer_org_id = _text(_first(pid, "ID")) if pid is not None else None
    out.update(buyer_name="", buyer_id="", buyer_city="", country_iso2="")
    for org in _iter(root, "Organization"):
        comp = _first(org, "Company")
        if comp is None:
            continue
        pid = _first(comp, "PartyIdentification")
        oid = _text(_first(pid, "ID")) if pid is not None else ""
        if buyer_org_id and oid != buyer_org_id:
            continue
        pn = _first(comp, "PartyName")
        out["buyer_name"] = _text(_first(pn, "Name")) if pn is not None else ""
        le = _first(comp, "PartyLegalEntity")
        out["buyer_id"] = _text(_first(le, "CompanyID")) if le is not None else ""
        pa = _first(comp, "PostalAddress")
        if pa is not None:
            out["buyer_city"] = _text(_first(pa, "CityName"))
            cc = _first(pa, "IdentificationCode")
            out["country_iso2"] = _text(cc)
        break
    # procedure-level project
    proj = None
    for el in root:
        if _local(el.tag) == "ProcurementProject":
            proj = el
    out["title"] = _text(_first(proj, "Name")) if proj is not None else ""
    out["description"] = _text(_first(proj, "Description")) if proj is not None else ""
    mc = _first(proj, "MainCommodityClassification") if proj is not None else None
    out["main_cpv"] = _text(_first(mc, "ItemClassificationCode")) if mc is not None else ""
    out["lot_main_cpvs"] = []
    dur = start = end = None
    for lot in _iter(root, "ProcurementProjectLot"):
        lp = _first(lot, "ProcurementProject")
        if lp is None:
            continue
        lmc = _first(lp, "MainCommodityClassification")
        if lmc is not None:
            out["lot_main_cpvs"].append(_text(_first(lmc, "ItemClassificationCode")))
        pp = _first(lp, "PlannedPeriod")
        if pp is not None and dur is None:
            dm = _first(pp, "DurationMeasure")
            if dm is not None:
                try:
                    v = float(_text(dm))
                    u = (dm.get("unitCode") or "MONTH").upper()
                    dur = v if u == "MONTH" else v * 12 if u == "YEAR" else v / 30.44
                except ValueError:
                    pass
            s, e = _first(pp, "StartDate"), _first(pp, "EndDate")
            start = start or (_text(s)[:10] if s is not None else None)
            end = end or (_text(e)[:10] if e is not None else None)
        if not out["description"]:
            out["description"] = _text(_first(lp, "Description"))
    out["duration_months"], out["start"], out["end"] = dur, start, end
    out["award_date"] = None
    for el in _iter(root, "AwardDate"):
        out["award_date"] = _text(el)[:10]
        break
    return out


ISO2_TO_3 = {"AT": "AUT", "BE": "BEL", "BG": "BGR", "HR": "HRV", "CY": "CYP", "CZ": "CZE", "DK": "DNK", "EE": "EST",
             "FI": "FIN", "FR": "FRA", "DE": "DEU", "GR": "GRC", "EL": "GRC", "HU": "HUN", "IE": "IRL", "IT": "ITA",
             "LV": "LVA", "LT": "LTU", "LU": "LUX", "MT": "MLT", "NL": "NLD", "PL": "POL", "PT": "PRT", "RO": "ROU",
             "SK": "SVK", "SI": "SVN", "ES": "ESP", "SE": "SWE", "IS": "ISL", "LI": "LIE", "NO": "NOR"}
