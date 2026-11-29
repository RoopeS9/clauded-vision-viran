"""eval_intl builder: anchors (all countries), outcomes (PRACTICE countries only), power check.

Usage: python -m eval_intl.build anchors | outcomes | power | all
Data source: TED API v3 search fields only. The notice XML/HTML pages on ted.europa.eu answer with an AWS WAF browser
challenge (HTTP 202, empty body) from this environment, so pre-eForms (R2) notices are read from the API's `FT` field
(the notice's text values, one bag per language, unordered), `notice-title` (TI: "Country-Town: <main CPV label>") and
`classification-cpv` (all CPVs, main + additional). See power.md for what this changes.
"""
import collections, datetime as dt, hashlib, json, math, os, random, re, sys, unicodedata

from eval_intl import ted

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE
CAP = "20261128"
ANCHOR_FROM, ANCHOR_TO = "20160101", "20211231"
ANCHOR_QUERY_CPV = "45215000 45214600 45214400"   # hierarchical: matches every code below these
FIELDS = ["publication-number", "publication-date", "buyer-name", "buyer-country", "buyer-city", "notice-title",
          "classification-cpv", "notice-type", "main-classification-proc", "OL", "FT", "form-type",
          "title-proc", "description-proc", "title-lot", "description-lot", "organisation-identifier-buyer"]


def family_of_anchor_cpv(code):
    """Protocol anchor families. health: 45215000, 452151xx (health buildings incl. hospital facilities, clinics,
    operating theatres), 45215200 (social services, exact code). lab: 452146xx research/lab, 452144xx higher education."""
    c = (code or "")[:8]
    if c in ("45215000", "45215200") or c.startswith("452151"):
        return "health"
    if c.startswith("452146") or c.startswith("452144"):
        return "lab"
    return None


def family_of_outcome_cpv(code):
    c = (code or "")[:8]
    if c.startswith("331") and not c.startswith("3314"):
        return "health"
    if c.startswith("38") and not c.startswith(("381", "382")):
        return "lab"
    return None


# --- quarter windows ------------------------------------------------------------------------------------------------
def quarters(y0, y1):
    for y in range(y0, y1 + 1):
        for a, b in (("0101", "0331"), ("0401", "0630"), ("0701", "0930"), ("1001", "1231")):
            yield f"{y}{a}", f"{y}{b}"


def fetch_anchor_candidates():
    rows = []
    cs = " ".join(ted.EU_EEA)
    for a, b in quarters(2016, 2021):
        q = (f"classification-cpv IN ({ANCHOR_QUERY_CPV}) AND publication-date>={a} AND publication-date<={b} "
             f"AND notice-type IN (can-standard) AND buyer-country IN ({cs})")
        got, total = ted.search_all(q, FIELDS, meta={"purpose": "anchor"})
        print("anchors", a, b, len(got), total, ted.STATS, flush=True)
        rows += got
    return rows



# --- text from the API's FT bag ----------------------------------------------------------------------------------------
LANG3 = {"BUL": "bul", "CES": "ces", "DAN": "dan", "DEU": "deu", "ELL": "ell", "ENG": "eng", "EST": "est", "FIN": "fin",
         "FRA": "fra", "GLE": "gle", "HRV": "hrv", "HUN": "hun", "ITA": "ita", "LAV": "lav", "LIT": "lit", "MLT": "mlt",
         "NLD": "nld", "POL": "pol", "POR": "por", "RON": "ron", "SLK": "slk", "SLV": "slv", "SPA": "spa", "SWE": "swe",
         "NOR": "nor", "ISL": "isl"}


def ft_by_lang(notice):
    out = {}
    for d in notice.get("FT") or []:
        if isinstance(d, dict):
            for k, v in d.items():
                out[k.lower()] = v
        elif isinstance(d, str):
            out.setdefault("und", d)
    return out


def raw_strings(notice):
    """Free-text values of a notice: lines of the original-language FT entry that do not occur in another language's
    entry (each entry holds the English code labels and enumerations, its own translation of the title TI, and, for the
    original language only, the notice's free text), minus the parts of the translated title TI (country, town, label)."""
    ft = ft_by_lang(notice)
    if not ft:
        return []
    ol = [x.lower() for x in (notice.get("OL") or [])]
    orig = next((l for l in ol if l in ft), None) or ("eng" if "eng" in ft else sorted(ft)[0])
    other = next((l for l in ("eng", "fra", "deu") if l in ft and l != orig), None)
    lines = [s.strip() for s in ft[orig].split("\n") if s.strip()]
    if other is None:
        return lines
    oth = set(s.strip() for s in ft[other].split("\n"))
    ti = (notice.get("notice-title") or {}).get(orig) or ""
    tparts = set(x.strip() for x in re.split(r"[-:]", ti) if x.strip()) | {ti.split(": ", 1)[-1].strip()}
    return [s for s in lines if s not in oth and s not in tparts]


_JUNK = re.compile(r"@|https?:|www\.|\.(?:de|fr|eu|com|org|net|it|es|se|fi|nl|pl|at|be|dk|pt|cz)\b", re.I)


def norm_str(s):
    return " ".join(re.sub(r"[^\w]+", " ", s.lower()).split())


def clean_strings(notice, extra_drop=()):
    """Free-text strings likely to be title / description / lot titles: drop e-mails, URLs, phone numbers, references,
    short strings with digits (addresses, contact points), the buyer's own name and city, and `extra_drop`
    (normalised strings judged boilerplate: shared by >= 3 buyers in the corpus or repeated across one buyer's notices)."""
    names = set()
    for v in (notice.get("buyer-name") or {}).values():
        for x in (v if isinstance(v, list) else [v]):
            names.add(norm_str(x))
    for v in (notice.get("buyer-city") or {}).values():
        for x in (v if isinstance(v, list) else [v]):
            names.add(norm_str(x))
    out = []
    for s in raw_strings(notice):
        if _JUNK.search(s):
            continue
        letters = sum(ch.isalpha() for ch in s)
        if letters < 4 or letters < 0.5 * len(s.replace(" ", "")):
            continue
        words = s.split()
        if any(ch.isdigit() for ch in s) and len(words) <= 6:
            continue
        if re.fullmatch(r"[A-Z_]+", s):      # form enumerations (ORIGINAL, HEALTH, REGIONAL_AUTHORITY)
            continue
        if len(words) <= 8 and LEGAL_FORM_RE.search(s):   # company names (contractors, review bodies' operators)
            continue
        n = norm_str(s)
        if n in names or n in extra_drop:
            continue
        out.append(s)
    return out
