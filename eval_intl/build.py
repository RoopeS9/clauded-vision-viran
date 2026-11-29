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


# --- legal forms, buyer-name normalisation ------------------------------------------------------------------------
LEGAL_FORMS = ["gmbh", "ggmbh", "mbh", "ag", "kg", "kgaa", "ohg", "ug", "ev", "e v", "aör", "aor", "kdör", "kdor",
               "anstalt des öffentlichen rechts", "körperschaft des öffentlichen rechts", "eigenbetrieb",
               "gmbh co kg", "co kg", "sa", "sas", "sarl", "sasu", "sca", "spa", "srl", "scarl", "scrl", "sl", "slu",
               "sau", "bv", "nv", "vzw", "asbl", "ab", "publ", "as", "a s", "asa", "aps", "a/s", "oy", "oyj", "ky",
               "ltd", "limited", "plc", "llp", "lda", "sp z o o", "sp zoo", "sa", "spol s r o", "s r o", "sro",
               "as", "d o o", "doo", "d d", "dd", "kft", "zrt", "nyrt", "ou", "uab", "sia", "ehf", "hf", "epe",
               "ae", "ike", "sc", "ifn", "e p e", "s p a", "s r l", "s a", "s l", "b v", "n v", "ltd", "inc"]
LEGAL_FORM_RE = re.compile(r"(?:\b(?:GmbH|gGmbH|mbH|AG|KG|SE|S\.?A\.?S?|S\.?R\.?L\.?|S\.?p\.?A\.?|S\.?L\.?U?|B\.?V\.?|"
                           r"N\.?V\.?|Ltd|Limited|Oy|Oyj|AB|A/S|ApS|ASA|AS|Sp\. ?z ?o\.? ?o\.?|s\.r\.o\.|Kft|Zrt|"
                           r"d\.o\.o\.|UAB|SIA|OÜ|Aktiebolag|Aktiengesellschaft|Gesellschaft|SARL|SCOP|Lda)\b)")
_LF_SORTED = sorted(set(LEGAL_FORMS), key=lambda x: -len(x))


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_buyer(name):
    """lower-case, drop parenthesised parts, punctuation and legal forms; accents kept (TED names are consistent)."""
    s = re.sub(r"\([^)]*\)", " ", (name or "").lower())
    s = " ".join(re.sub(r"[^\w]+", " ", s).split())
    changed = True
    while changed:
        changed = False
        for lf in _LF_SORTED:
            if s.endswith(" " + lf) or s == lf:
                s = s[: -len(lf)].strip()
                changed = True
            if s.startswith(lf + " ") and lf in ("ab", "as", "sa"):
                s = s[len(lf):].strip()
                changed = True
    return s


def buyer_names(notice):
    out = []
    for v in (notice.get("buyer-name") or {}).values():
        for x in (v if isinstance(v, list) else [v]):
            if x and x not in out:
                out.append(x)
    return out


def first_city(notice):
    bc = notice.get("buyer-city") or {}
    ol = [x.lower() for x in (notice.get("OL") or [])]
    for l in ol + ["eng"] + sorted(bc):
        v = bc.get(l)
        if v:
            return v[0] if isinstance(v, list) else v
    return ""


# --- tokens -----------------------------------------------------------------------------------------------------------
GENERIC = set("""
hospital hospitals hôpital hopital hôpitaux hospitalier hospitaliers hospitalière ospedale ospedali ospedaliera ospedaliero
hospitalario hospitalaria sjukhus sjukhuset sygehus sygehuset sykehus sykehuset sairaala sairaalan ziekenhuis krankenhaus
krankenhauses krankenhäuser klinik kliniken klinikum klinikums kreisklinik kreiskliniken uniklinik universitätsklinikum
universitätsklinik clinic clinics clinique cliniques clinica clinico klinikk klinikken kliniikka szpital szpitala szpitalu
nemocnice nemocnica kórház bolnica spital spitalul ligoninė slimnīca haigla
building buildings bâtiment bâtiments batiment edificio edifici edificios gebäude gebäudes gebaeude byggnad byggnaden
bygning bygningen bygg rakennus rakennuksen gebouw budynek budynku budova épület stavba
construction constructions costruzione construcción construccion construção bauarbeiten bauleistungen baumaßnahme
baumassnahme bauvorhaben byggnation byggnadsarbeten byggeri byggearbejder rakentaminen rakennustyöt bouw bouwwerken
budowa budowy výstavba építése izgradnja gradnja
works travaux lavori obras trabajos arbeiten arbeten arbejder arbeider työt werken werkzaamheden roboty robót práce munkák
lots lot lotto lotti lote lotes losen loses delområde delkontrakt partie parties
phase phases fase fasen etappe etapp vaihe faze
neubau neubaus neubaues nouveau nouvelle nouvel nuovo nuova nueva nuevo nybyggnad nybygning nybygg uudisrakennus nieuwbouw
extension extensions erweiterung erweiterungsbau ampliación ampliacion ampliamento agrandissement tillbyggnad udvidelse
laajennus uitbreiding rozbudowa rozbudowy bővítés
renovation rénovation renovación rinnovo ristrutturazione sanierung modernisierung umbau umbaus ombyggnad renovering
renovering ombygning saneeraus peruskorjaus renovatie modernizacja przebudowa felújítás rekonstrukce
réhabilitation rehabilitation restructuration réaménagement aménagement adeguamento riqualificazione reforma
general generale général générale allgemein allgemeine
public publique pubblico pubblica público pública öffentliche öffentlichen offentlig julkinen
contract contrat contratto contrato vertrag auftrag auftrags kontrakt kontrakt sopimus overeenkomst umowa zamówienie
procurement marché marchés appalto contratación vergabe upphandling udbud anskaffelse hankinta aanbesteding przetarg
services service servizi servicios dienstleistungen tjänster tjenester palvelut diensten usługi
supply fourniture forniture fornitura suministro lieferung leverans levering hankinnat levering dostawa
health santé salute salud gesundheit hälsa sundhed terveys gezondheid zdrowie egészség
medical médical medicale médicale medico medica médico medizinisch medizinische medicinsk lääketieteellinen medisch
center centre centro zentrum zentrums centrum keskus center centras
research recherche ricerca investigación forschung forskning tutkimus onderzoek badania
laboratory laboratoire laboratorio laboratorium laboratoriums labor labors laboratorier laboratorio laboratoriet
university université università universidad universität universitaet universitet universitetet yliopisto universiteit
uniwersytet egyetem univerzita universitatea
campus faculty faculté facoltà facultad fakultät fakultet institut institute istituto instituto institutet
building works floor floors étage etage piano planta geschoss geschosse våning kerros verdieping piętro
north south east west nord süd sud ouest ovest norte este oeste
works werk bauteil bauteils bauabschnitt bauabschnitts abschnitt teil tranche tranches
gros œuvre oeuvre second rohbau rohbauarbeiten ausbau technische technischen technique techniques tecnico
installation installations impianti impianto instalaciones anlagen anlage installationer asennus installaties instalacje
electrical électricité elettrico eléctrica elektro elektrotechnik heating chauffage riscaldamento calefacción heizung
ventilation lüftung sanitär sanitaire sanitari plumbing plomberie
operating theatre theater bloc opératoire operationssaal operationssäle intensive soins
nursing pflege pflegeheim pflegeheimes residential résidence residenza residencia
authority authorities trust trusts county counties region regional regions national central western eastern northern
southern english norwegian swedish danish finnish german french italian spanish dutch polish european union norway
sweden denmark finland germany france italy netherlands ireland portugal croatia slovenia estonia latvia lithuania
romania greece cyprus luxembourg iceland liechtenstein
january february march april august september october november december januar februar märz juni juli oktober
dezember janvier février avril juillet septembre octobre novembre décembre gennaio febbraio marzo aprile maggio giugno
luglio agosto settembre ottobre novembre dicembre enero febrero abril junio julio septiembre octubre noviembre diciembre
monday tuesday wednesday thursday friday saturday sunday
mercell doffin tendsign kommers ajour visma avrop eavrop achatpublic marches megalis maximilien dematis vergabe
subreport evergabe cosinex deutsches vergabeportal vergabemarktplatz hilma cloudia tenders tender tenderer tenderers
contracting entity entities annex annexes appendix section article paragraph clause directive regulation
documentation documents document specification specifications requirements requirement criteria criterion
""".split())


PROJECT_STEMS = ("hospital", "hôpital", "hopital", "ospedal", "sjukhus", "sykehus", "sygehus", "sairaala", "ziekenhuis",
                 "krankenhaus", "klinik", "clinic", "clínic", "clinic", "szpital", "nemocnic", "kórház", "bolnic", "spital",
                 "ligonin", "slimnīc", "haigla", "bau", "haus", "gebäude", "building", "bâtiment", "batiment", "edifici",
                 "byggnad", "bygning", "bygg", "rakennu", "gebouw", "budyn", "budov", "épület", "construct", "costru",
                 "constru", "erweiter", "extension", "ampli", "renov", "rénov", "sanier", "modern", "labor", "research",
                 "recherche", "ricerca", "investiga", "forsk", "tutkimu", "onderzoek", "campus", "universit", "faculty",
                 "facult", "institut", "zentrum", "centre", "center", "centro", "centrum", "keskus", "pavil", "wing",
                 "flügel", "aile", "tower", "standort", "site", "sede", "plateau", "pôle", "polo", "block", "trakt",
                 "health", "santé", "salute", "salud", "gesundheit", "hälsa", "sundhed", "terveys", "medic", "médic",
                 "psychiatr", "psykiatr", "reha", "pflege", "nursing", "ehpad", "station", "unit", "unité", "unidad",
                 "afdeling", "avdelning", "osasto", "oddział", "neonat", "operat", "akut", "urgen", "emergen")


def project_strings(strings):
    """Anchor strings that describe the building/project (contain a building, health or research stem)."""
    return [s for s in strings if any(st in s.lower() for st in PROJECT_STEMS)]


def tokens_of(text):
    """words >= 5 letters, lower-cased (letters only; hyphenated parts split)."""
    return [w for w in re.findall(r"[^\W\d_]+", text.lower()) if len(w) >= 5]


def capitalised_words(strings):
    """Lower-cased words that occur capitalised somewhere other than at the start of a string or sentence
    (proper names; in German also common nouns, which the corpus filters remove)."""
    out = set()
    for s in strings:
        for m in re.finditer(r"[^\W\d_]+", s):
            w = m.group(0)
            if not w[0].isupper() or w.isupper() and len(w) > 6:
                continue
            before = s[:m.start()].rstrip()
            if not before or before[-1] in ".:;!?–—-•(\"'„“«":
                continue
            out.add(w.lower())
    return out


def distinct_tokens(strings, buyer_tok=frozenset(), common=frozenset(), proper_only=False):
    out = []
    caps = capitalised_words(strings) if proper_only else None
    for s in strings:
        for w in tokens_of(s):
            if w in GENERIC or w in buyer_tok or w in common or w in out:
                continue
            if caps is not None and w not in caps:
                continue
            out.append(w)
    return out


def match_tokens(anchor_tokens, call_text):
    """Token matcher: first anchor project token present in the call's text (title/description), else None."""
    ct = set(tokens_of(call_text))
    for t in anchor_tokens:
        if t in ct:
            return t
    return None


# --- main CPV ---------------------------------------------------------------------------------------------------------
FAMILY_LABELS = {  # CPV 2008 English labels of the anchor-family codes (fallback when the learned map is ambiguous)
    "Construction work for buildings relating to health and social services, for crematoriums and public conveniences": "45215000",
    "Construction work for buildings relating to health": "45215100", "Spa construction work": "45215110",
    "Special medical building construction work": "45215120", "Clinic construction work": "45215130",
    "Hospital facilities construction work": "45215140", "Operating theatre construction work": "45215141",
    "Intensive-care unit construction work": "45215142", "Diagnostic screening room construction work": "45215143",
    "Screening rooms construction work": "45215144", "Fluoroscopy room construction work": "45215145",
    "Pathology room construction work": "45215146", "Forensic room construction work": "45215147",
    "Catheter room construction work": "45215148", "Construction work for social services buildings": "45215200",
    "Construction work for research buildings": "45214600", "Laboratory building construction work": "45214610",
    "Research and testing facilities construction work": "45214620", "Scientific installations": "45214630",
    "Installation of clean rooms": "45214631", "Meteorological stations construction work": "45214640",
    "Construction work for university buildings": "45214400", "Polytechnic construction work": "45214410",
    "Construction work for lecture theatre": "45214420", "Language laboratory construction work": "45214430",
}


def ti_label(notice):
    ti = (notice.get("notice-title") or {}).get("eng") or ""
    return ti.split(": ", 1)[1].strip() if ": " in ti else ""


def learn_label_map(rows):
    """English TI label -> candidate main CPVs: intersection of classification-cpv over notices with that label."""
    acc = {}
    for n in rows:
        L = ti_label(n)
        if not L:
            continue
        cs = set(n.get("classification-cpv") or [])
        acc[L] = acc[L] & cs if L in acc else cs
    return acc


def main_cpv(notice, label_map):
    mc = notice.get("main-classification-proc")
    if mc:
        return (mc[0] if isinstance(mc, list) else mc)[:8]
    L = ti_label(notice)
    cs = set(notice.get("classification-cpv") or [])
    if L in FAMILY_LABELS and FAMILY_LABELS[L] in cs:
        return FAMILY_LABELS[L]
    cand = (label_map.get(L) or set()) & cs
    if len(cand) == 1:
        return next(iter(cand))
    return "?" + ",".join(sorted(cand)) if cand else ""


def family_any(code, fam_fn):
    """For an ambiguous main CPV ('?a,b'), the family only if all candidates agree."""
    if not code.startswith("?"):
        return fam_fn(code)
    fams = {fam_fn(c) for c in code[1:].split(",") if c}
    return fams.pop() if len(fams) == 1 else None


# --- dates -----------------------------------------------------------------------------------------------------------
def pdate(s):
    return dt.date.fromisoformat(s[:10])


def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    import calendar
    return dt.date(d.year + y, mo + 1, min(d.day, calendar.monthrange(d.year + y, mo + 1)[1]))


def months_between(a, b):
    return round((b - a).days / 30.4375, 2)


def split_of(country):
    return "exam" if ted.is_exam(country) else "practice"


# --- step 1+2: anchors ----------------------------------------------------------------------------------------------
def string_buyer_df(rows):
    """normalised string -> number of distinct buyers whose notices contain it (corpus boilerplate detector)."""
    seen = collections.defaultdict(set)
    for n in rows:
        b = (tuple(n.get("buyer-country") or [""])[0], norm_buyer((buyer_names(n) or [""])[0]))
        for s in raw_strings(n):
            seen[norm_str(s)].add(b)
    return {k: len(v) for k, v in seen.items()}


# --- READABLE rule (the frozen matcher if the strict one fails the precision gate) ------------------------------------
ADDRESS_RE = re.compile(
    r"(?i:\b(?:str\.|straße|strasse|allee|gasse|rue|avenue|boulevard|bd|chemin|via|viale|piazza|largo|corso|calle|"
    r"avda|avenida|rua|gatan|vägen|gata|vej|gade|veien|katu|ulica|ul\.|cesta|straat|laan|plein|street|road|lane|"
    r"cedex|postbox|postboks|box)\b)|\b\d{4,5}\s+[A-ZÄÖÜÅ][a-zäöüåéèß]+|\b[A-Z]{1,2}-\d{3,5}\b|"
    r"\b[^\W\d_]+(?:straße|strasse|gatan|vägen|vej|veien|katu)\b|\bg\.\s*\d")
JUNK_WORDS = set("deems interested prequalification jaotamine filialo filialas filialai judetean judeţean judetului "
                 "spitalul spitalului ligonines ligoninės klinikos klinikų orășenesc orasenesc integrado infantil "
                 "materno integrada municipal municipale municipiul".split())
CONTACT_RE = re.compile(r"^(?:Herr|Frau|Mr\.?|Mrs\.?|Ms\.?|Mme|M\.|Monsieur|Madame|Sig\.(?:ra)?|Sr\.|Sra\.|"
                        r"Dott\.(?:ssa)?|Pan|Pani|Hr\.|Fr\.)\s")


def sa(w):
    return strip_accents(w).lower()


GENERIC_SA = {sa(w) for w in GENERIC} | {sa(w) for w in JUNK_WORDS}


def buyer_excluded(tok, buyer_sa):
    """A token is one of the buyer's own words if it equals one, or one is a prefix (>= 6 letters) of the other
    (inflected forms: Gesundheitszentrums / Gesundheitszentrum, Barmherzigen / Barmherzige)."""
    k = sa(tok)
    if k in buyer_sa:
        return True
    return len(k) >= 6 and any(len(b) >= 6 and (k.startswith(b) or b.startswith(k)) for b in buyer_sa)


def is_address(s):
    return bool(ADDRESS_RE.search(s))


def title_strings(strings, project_only=True):
    """Title-like strings: 2-30 words, not an address; for anchors also describing a building/project."""
    out = [x for x in strings if 2 <= len(x.split()) <= 30 and not is_address(x) and not CONTACT_RE.match(x)]
    return project_strings(out) if project_only else out


def readable_tokens(strings, exclude_sa=frozenset()):
    """Building/site tokens of title-like strings: >= 5 letters, capitalised in the text (a name), not generic,
    clinical, junk, address or excluded (buyer name, city) -- compared without accents."""
    caps = capitalised_words(strings)
    out = []
    for x in strings:
        for w in tokens_of(x):
            k = sa(w)
            if w not in caps or k in GENERIC_SA or buyer_excluded(w, exclude_sa) or k in CLINICAL_SA \
                    or k in (sa(t) for t in out):
                continue
            out.append(w)
    return out


def build_anchors(rows):
    label_map = learn_label_map(rows)
    sdf = string_buyer_df(rows)
    boiler = {k for k, v in sdf.items() if v >= 3}
    cand = []
    for n in rows:
        countries = [c for c in (n.get("buyer-country") or []) if c in ted.EU_EEA]
        if not countries:
            continue
        mc = main_cpv(n, label_map)
        fam = family_any(mc, family_of_anchor_cpv)
        if not fam:
            continue
        names = buyer_names(n)
        strings = clean_strings(n, boiler)
        cand.append({"n": n, "country": countries[0], "main_cpv": mc, "family": fam, "buyer_name": names[0] if names else "",
                     "buyer_norm": norm_buyer(names[0] if names else ""), "strings": strings,
                     "published": n["publication-date"][:10], "city": first_city(n)})
    # document frequency of tokens over all anchor texts (> 1 % -> not distinctive)
    df = collections.Counter()
    for c in cand:
        df.update(set(tokens_of(" ".join(c["strings"]))))
    common = {w for w, k in df.items() if k > 0.01 * len(cand)}
    for c in cand:
        btok = set(tokens_of(" ".join(buyer_names(c["n"]))))
        toks = distinct_tokens(project_strings(c["strings"]), frozenset(btok), frozenset(common), proper_only=True)
        city = (c["city"] or "").lower()
        cw = [w for w in re.findall(r"[^\W\d_]+", city) if len(w) >= 4]
        if cw:
            ctok = max(cw, key=len)   # the buyer's city is a token unless it is part of the buyer's own name
            if ctok not in toks and ctok not in GENERIC and ctok not in btok:
                toks.append(ctok)
        c["tokens"] = toks
        c["city_token"] = cw and max(cw, key=len) or None
        addr = {sa(w) for x in c["strings"] if is_address(x) for w in tokens_of(x)}
        excl = frozenset({sa(w) for w in btok} | {sa(w) for w in cw} | addr | {sa(w) for w in common})
        ts = title_strings(c["strings"])
        c["title_strings"] = ts
        c["title_tokens"] = readable_tokens(ts, excl)
    # dedupe: one unit per buyer + family + project (token overlap), keep the earliest award
    groups = collections.defaultdict(list)
    for c in cand:
        groups[(c["country"], c["buyer_norm"], c["family"])].append(c)
    units = []
    for key, cs in groups.items():
        cs.sort(key=lambda c: (c["published"], c["n"]["publication-number"]))
        clusters = []
        for c in cs:
            ts = set(c["tokens"]) - {c["city_token"]}
            for cl in clusters:
                rs = set(cl[0]["tokens"]) - {cl[0]["city_token"]}
                inter = ts & rs
                if (not ts and not rs) or (len(inter) >= 2 and len(inter) >= 0.3 * min(len(ts), len(rs))) \
                        or (inter and min(len(ts), len(rs)) <= 2):
                    cl.append(c)
                    break
            else:
                clusters.append([c])
        for cl in clusters:
            units.append((cl[0], len(cl)))
    anchors = []
    for c, k in sorted(units, key=lambda u: (u[0]["published"], u[0]["n"]["publication-number"])):
        n = c["n"]
        strings = c["strings"]
        ps = [s for s in project_strings(strings) if 2 <= len(s.split()) <= 30] or \
             [s for s in strings if 2 <= len(s.split()) <= 30]
        title = max(ps, key=lambda s: (len(set(tokens_of(s)) & set(c["tokens"])), -len(s)), default="")
        desc = " | ".join(s for s in sorted(strings, key=len, reverse=True)[:3])[:400]
        pub = n["publication-number"]
        anchors.append({
            "anchor_id": "A" + hashlib.sha1(pub.encode()).hexdigest()[:10], "publication_number": pub,
            "published": c["published"], "country": c["country"], "split": split_of(c["country"]),
            "buyer_name": c["buyer_name"], "buyer_norm": c["buyer_norm"], "buyer_id": None,
            "buyer_city": c["city"], "title": title, "ti": (n.get("notice-title") or {}).get("eng"),
            "description": desc, "main_cpv": c["main_cpv"], "family": c["family"],
            "duration_months": None, "start": None, "end": None, "completion_estimate": None,
            "project_tokens": c["tokens"], "city_token": c["city_token"], "award_notices_in_unit": k,
            "title_tokens": c["title_tokens"], "title_strings": [x[:200] for x in c["title_strings"][:15]],
        })
    stats = {"candidates_fetched": len(rows), "family_main_cpv": len(cand), "units": len(anchors),
             "common_tokens_dropped": len(common), "boilerplate_strings": len(boiler)}
    return anchors, stats, label_map


# --- step 3: outcomes, PRACTICE countries only ---------------------------------------------------------------------
LIGHT = ["publication-number", "publication-date", "buyer-name", "buyer-country", "notice-title", "classification-cpv",
         "main-classification-proc", "OL", "notice-type", "organisation-identifier-buyer"]
TEXT = ["publication-number", "buyer-name", "buyer-country", "buyer-city", "notice-title", "OL", "FT", "title-proc",
        "description-proc", "title-lot", "description-lot"]
OUTCOME_CPV = "33100000 38000000"
MAX_TOKEN_BUYERS = 3                # a token used by >= 3 distinct buyers is generic
UBIQ_SHARE = 0.2                    # a token in > 20 % of one buyer's calls (>= 5 calls) names the buyer or a site
REPEAT_MAX_WORDS = 20               # strings up to 20 words repeated in >= 2 of a buyer's notices are buyer boilerplate   # hierarchical; 3314*, 381*, 382* removed on the main CPV afterwards


def phrase_for(name):
    p = norm_buyer(name)
    p = re.sub(r"[^\w ]", " ", p)
    return " ".join(p.split())


def _excl(freeze_commit):
    return "" if freeze_commit else f" AND {ted.EXCLUDE_EXAM}"


def fetch_buyer_calls(country, name, a, b, freeze_commit=None):
    """cn-standard notices of one buyer with any CPV in 331*/38*, a..b (yyyymmdd). Light fields. Practice countries
    only, unless run_exam.py passes the freeze commit."""
    ted.guard_outcome_country(country, freeze_commit)
    ph = phrase_for(name)
    if len(ph) < 4:
        return []
    q = (f'buyer-name ~ "{ph}" AND buyer-country IN ({country}) AND classification-cpv IN ({OUTCOME_CPV}) '
         f"AND notice-type IN (cn-standard) AND publication-date>={a} AND publication-date<={b}{_excl(freeze_commit)}")
    meta = {"purpose": "outcome", "country": country, "freeze_commit": freeze_commit}
    rows, total = ted.search_all(q, LIGHT, meta=meta, max_pages=8, freeze_commit=freeze_commit)
    return rows


def fetch_texts(country, pubs, freeze_commit=None):
    """Text fields for selected notices, in batches (same guard as fetch_buyer_calls)."""
    ted.guard_outcome_country(country, freeze_commit)
    out = {}
    pubs = sorted(set(pubs))
    for i in range(0, len(pubs), 50):
        chunk = pubs[i:i + 50]
        q = (f"publication-number IN ({' '.join(chunk)}) AND buyer-country IN ({country}) "
             f"AND classification-cpv IN ({OUTCOME_CPV}){_excl(freeze_commit)}")
        meta = {"purpose": "outcome", "country": country, "freeze_commit": freeze_commit}
        rows, _ = ted.search_all(q, TEXT, meta=meta, max_pages=2, freeze_commit=freeze_commit)
        for r in rows:
            out[r["publication-number"]] = r
    return out


def ymd(d):
    return d.strftime("%Y%m%d")


def outcome_window(anchor_date):
    lo = add_months(anchor_date, -12)
    hi = min(add_months(anchor_date, 72), pdate("2026-11-28"))
    return lo, hi


def load_anchor_rows():
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        return fetch_anchor_candidates()


def step_anchors():
    rows = load_anchor_rows()
    anchors, stats, _ = build_anchors(rows)
    with open(os.path.join(OUT, "anchors.json"), "w") as f:
        json.dump(anchors, f, ensure_ascii=False, indent=0)
    with open(os.path.join(OUT, ".cache", "anchor_stats.json"), "w") as f:
        json.dump(stats, f)
    print("anchors", stats)
    return anchors


def buyers_of(anchors, split="practice"):
    g = collections.defaultdict(list)
    for a in anchors:
        if a["split"] == split:
            g[(a["country"], a["buyer_norm"])].append(a)
    return g


def practice_buyers(anchors):
    return buyers_of(anchors, "practice")


def step_fetch_outcomes(anchors, workers=4, split="practice", freeze_commit=None):
    """Pass 1: light fields, one query per buyer of `split` (exam only with the freeze commit)."""
    from concurrent.futures import ThreadPoolExecutor
    g = buyers_of(anchors, split)
    jobs = []
    for (country, bn), al in g.items():
        ds = [pdate(a["published"]) for a in al]
        lo, _ = outcome_window(min(ds))
        _, hi = outcome_window(max(ds))
        jobs.append((country, al[0]["buyer_name"], ymd(max(lo, dt.date(2016, 1, 1))), ymd(hi), bn))
    res = {}
    def run(j):
        try:
            return j, fetch_buyer_calls(j[0], j[1], j[2], j[3], freeze_commit)
        except ted.ExamCountryError:
            raise
        except Exception as e:
            print("ERR", j[:2], str(e)[:120], flush=True)
            return j, []
    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for j, rows in ex.map(run, jobs):
            res[(j[0], j[4])] = rows
            done += 1
            if done % 100 == 0:
                print("pass1", done, len(jobs), ted.STATS, flush=True)
    return res


CLINICAL = set("""
dermatology dermatologie dermatologia oncology oncologie onkologie onkologi oncologia radiology radiologie radiologia
radiologi röntgen rontgen cardiology cardiologie kardiologie kardiologi cardiologia neurology neurologie neurologi
pathology pathologie patologie patologi patologia pediatric pediatrics pédiatrie pädiatrie pediatri pediatria
paediatric surgery surgical chirurgie chirurgia kirurgi kirurgia emergency urgences notaufnahme akutmottagning
akutmodtagelse intensive intensiv réanimation intensivstation sterile sterilgut sterilisation stérilisation
sterilcentral sterilization decontamination imaging imagerie bildgebung endoscopy endoskopie endoscopie nuclear
nuklearmedizin strahlentherapie radiotherapy radiothérapie strålbehandling stralebehandling gynecology gynäkologie
gynécologie gynekologi obstetrics geburtshilfe obstétrique urology urologie urologi orthopedics orthopädie
orthopédie ortopedi psychiatry psychiatrie psykiatri anaesthesia anesthesia anästhesie anesthésie anestesi
laboratory labordiagnostik diagnostics diagnostik diagnostic diagnostique microbiology mikrobiologie microbiologie
hematology hämatologie hématologie hematologi dialysis dialyse ophthalmology augenheilkunde ophtalmologie
oftalmologi cardiac cardiaque herzzentrum maternity neonatal neonatology neonatologie newborn kinderklinik
frauenklinik dental dentaire zahnmedizin clinical clinique klinische klinisk medical medizintechnik equipment
geräte appareils apparatus utrustning udstyr utstyr laitteet apparatuur instruments instrumente
somatic interested organised organized safeguard prequalification implementation assignment consists primarily deems
stage first areas regulations scandinavian
""".split())


CLINICAL_SA = {strip_accents(w).lower() for w in CLINICAL}


def buyer_place_tokens(n):
    """Tokens of every buyer name, buyer city and title town of a notice, plus NUTS-style place labels (short lines
    of the FT bag that occur in several language entries)."""
    out = set()
    for x in buyer_names(n):
        out |= set(tokens_of(x))
    for v in (n.get("buyer-city") or {}).values():
        for x in (v if isinstance(v, list) else [v]):
            out |= set(tokens_of(x or ""))
    for ti in (n.get("notice-title") or {}).values():
        head = (ti or "").split(": ", 1)[0]
        if "-" in head:
            out |= set(tokens_of(head.split("-", 1)[1]))
    ft = ft_by_lang(n)
    if len(ft) >= 2:
        langs = sorted(ft)
        a, b = set(ft[langs[0]].split("\n")), set(ft[langs[1]].split("\n"))
        for line in a & b:
            if 1 <= len(line.split()) <= 4 and not re.fullmatch(r"[A-Z_]+", line.strip()):
                out |= set(tokens_of(line))
    return out


def lang_values(d):
    out = []
    if isinstance(d, dict):
        for v in d.values():
            out += v if isinstance(v, list) else [v]
    elif isinstance(d, list):
        for x in d:
            out += lang_values(x) if isinstance(x, (dict, list)) else [x]
    elif d:
        out.append(d)
    return [x for x in out if isinstance(x, str)]


def call_strings(text_row, drop):
    """Title/description strings of a call: eForms fields when present, else the cleaned FT bag (R2 notices)."""
    ef = []
    for k in ("title-proc", "description-proc", "title-lot", "description-lot"):
        for v in lang_values(text_row.get(k)):
            if v not in ef:
                ef.append(v)
    if ef:
        return ef, "eforms"
    return clean_strings(text_row, drop), "ft"


def step_outcomes(anchors, pass1, workers=4, split="practice", freeze_commit=None, out_name="outcomes_practice.json"):
    from concurrent.futures import ThreadPoolExecutor
    anchor_rows = load_anchor_rows()
    all_rows = [r for rows in pass1.values() for r in rows]
    label_map = learn_label_map(all_rows + anchor_rows)
    g = buyers_of(anchors, split)
    keep = collections.defaultdict(list)          # (country, buyer_norm) -> [(row, family, main)]
    stats = collections.Counter()
    for key, rows in pass1.items():
        country, bn = key
        fams = {a["family"] for a in g[key]}
        seen = set()
        for r in rows:
            pub = r["publication-number"]
            if pub in seen:
                continue
            seen.add(pub)
            stats["pass1_rows"] += 1
            if country not in (r.get("buyer-country") or []):
                continue
            if bn not in {norm_buyer(x) for x in buyer_names(r)}:
                stats["name_mismatch"] += 1
                continue
            mc = main_cpv(r, label_map)
            fam = family_any(mc, family_of_outcome_cpv)
            if fam is None:
                stats["main_cpv_outside_family_or_ambiguous"] += 1
                continue
            if fam not in fams:
                stats["family_not_of_buyer_anchor"] += 1
                continue
            keep[key].append((r, fam, mc))
            stats["kept"] += 1
    # pass 2: text fields
    by_country = collections.defaultdict(list)
    for (country, bn), lst in keep.items():
        by_country[country] += [r["publication-number"] for r, _, _ in lst]
    texts = {}
    with ThreadPoolExecutor(workers) as ex:
        for res in ex.map(lambda c: fetch_texts(c, by_country[c], freeze_commit), sorted(by_country)):
            texts.update(res)
    stats["texts"] = len(texts)
    # boilerplate strings: shared by >= 3 buyers over anchors + practice calls; and short strings repeated in one
    # buyer's notices (contact names, addresses, review bodies)
    sdf = string_buyer_df(anchor_rows + list(texts.values()))
    boiler = {k for k, v in sdf.items() if v >= 3}
    buyer_strings = collections.defaultdict(collections.Counter)
    for n in anchor_rows + list(texts.values()):
        b = ((n.get("buyer-country") or [""])[0], norm_buyer((buyer_names(n) or [""])[0]))
        for s in set(raw_strings(n)):
            if len(s.split()) <= REPEAT_MAX_WORDS:
                buyer_strings[b][norm_str(s)] += 1
    # tokens common in practice equipment calls are not distinctive (frozen list, written to disk)
    call_tok = {}
    for key, lst in keep.items():
        rep = {s for s, k in buyer_strings[key].items() if k >= 2}
        for r, fam, mc in lst:
            t = texts.get(r["publication-number"])
            if t is None:
                continue
            strs, src = call_strings(t, boiler | rep)
            call_tok[r["publication-number"]] = (strs, src)
    # call titles for the READABLE rule: eForms title fields, else title-like FT strings that are not addresses
    call_titles = {}
    for key, lst in keep.items():
        for r, fam, mc in lst:
            t = texts.get(r["publication-number"])
            if t is None:
                continue
            tl = []
            for k in ("title-proc", "title-lot"):
                tl += [v for v in lang_values(t.get(k)) if v not in tl]
            call_titles[r["publication-number"]] = tl or title_strings(call_tok[r["publication-number"]][0], False)
    cdf = collections.Counter()
    for strs, _ in call_tok.values():
        cdf.update(set(tokens_of(" ".join(strs))))
    common_calls = {w for w, k in cdf.items() if k > 0.005 * max(1, len(call_tok))}
    # tokens used by many different buyers are not project names (review-body towns, English filler words, ...):
    # distinct buyers over the anchor corpus (all countries) and the practice call corpus
    tok_buyers = collections.defaultdict(set)
    for n in anchor_rows:
        b = ((n.get("buyer-country") or [""])[0], norm_buyer((buyer_names(n) or [""])[0]))
        for w in set(tokens_of(" ".join(clean_strings(n, boiler)))):
            tok_buyers[w].add(b)
    for key, lst in keep.items():
        for r, fam, mc in lst:
            for w in set(tokens_of(" ".join(call_tok.get(r["publication-number"], ([], ""))[0]))):
                tok_buyers[w].add(key)
    multi_buyer = {w for w, bs in tok_buyers.items() if len(bs) >= MAX_TOKEN_BUYERS}
    multi_buyer_sa = {sa(w) for w in multi_buyer}
    # tokens in > UBIQ_SHARE of one buyer's calls (>= 5 calls) name the buyer or its site, not a building project
    ubiq = {}
    for key, lst in keep.items():
        docs = [set(tokens_of(" ".join(call_tok.get(r["publication-number"], ([], ""))[0]))) for r, _, _ in lst]
        if len(docs) >= 5:
            c = collections.Counter(w for d in docs for w in d)
            ubiq[key] = {w for w, k in c.items() if k > UBIQ_SHARE * len(docs)}
    common_calls |= multi_buyer
    with open(os.path.join(OUT, f"common_call_tokens_{split}.json"), "w") as f:
        json.dump(sorted(common_calls), f, ensure_ascii=False)
    # strict matcher: also drop the buyer's own names (every buyer name on its anchors and calls), its places (buyer
    # city, TED title town, NUTS labels) and generic clinical / equipment words
    own = collections.defaultdict(set)
    rows_by_buyer = collections.defaultdict(list)
    for n in anchor_rows:
        rows_by_buyer[((n.get("buyer-country") or [""])[0], norm_buyer((buyer_names(n) or [""])[0]))].append(n)
    for key, lst in keep.items():
        rows_by_buyer[key] += [texts[r["publication-number"]] for r, _, _ in lst if r["publication-number"] in texts]
    for key in keep:
        for n in rows_by_buyer[key]:
            own[key] |= buyer_place_tokens(n)
    out = []
    for key, lst in keep.items():
        for a in g[key]:
            ad = pdate(a["published"])
            lo, hi = outcome_window(ad)
            atoks = [t for t in a["project_tokens"] if t not in common_calls and t not in ubiq.get(key, ())]
            stoks = [t for t in atoks if t not in own[key] and t not in CLINICAL and t != a.get("city_token")]
            own_sa = {sa(w) for w in own[key]} | {sa(w) for w in ubiq.get(key, ())} | multi_buyer_sa
            rtoks = [t for t in a.get("title_tokens", []) if not buyer_excluded(t, own_sa)]
            for r, fam, mc in lst:
                if fam != a["family"]:
                    continue
                d = pdate(r["publication-date"])
                if not (lo <= d <= hi):
                    continue
                strs, src = call_tok.get(r["publication-number"], ([], "missing"))
                text = " ".join(strs)
                tok = match_tokens(atoks, text)
                ctx = next((x for x in strs if tok and tok in tokens_of(x)), "") if tok else ""
                stok = match_tokens(stoks, text)
                rtitles = call_titles.get(r["publication-number"], [])
                rtok, rctx = None, ""
                for t in rtoks:
                    hit = next((x for x in rtitles if sa(t) in {sa(w) for w in tokens_of(x)}), None)
                    if hit:
                        rtok, rctx = t, hit
                        break
                actx = next((x for x in a.get("title_strings", []) if rtok and rtok in tokens_of(x)), "") if rtok else ""
                sctx = next((x for x in strs if stok in tokens_of(x)), "") if stok else ""
                tl = lang_values((texts.get(r["publication-number"]) or {}).get("title-proc"))
                title = tl[0] if tl else next((s for s in strs if 2 <= len(s.split()) <= 30), (strs or [""])[0])
                out.append({"anchor_id": a["anchor_id"], "family": fam, "country": a["country"],
                            "publication_number": r["publication-number"], "published": r["publication-date"][:10],
                            "main_cpv": mc, "title": title[:300], "ti": (r.get("notice-title") or {}).get("eng"),
                            "lag_months": months_between(ad, d), "named": tok is not None, "matched_token": tok,
                            "city_only": tok is not None and tok == a.get("city_token"), "text_source": src,
                            "match_context": ctx[:240], "named_strict": stok is not None,
                            "matched_token_strict": stok, "match_context_strict": sctx[:240],
                            "named_readable": rtok is not None, "matched_token_readable": rtok,
                            "call_title_readable": rctx[:240], "anchor_title_readable": actx[:240]})
    out.sort(key=lambda x: (x["anchor_id"], x["published"]))
    with open(os.path.join(OUT, out_name), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    stats["outcome_pairs"] = len(out)
    stats["named_pairs"] = sum(x["named"] for x in out)
    stats["named_pairs_strict"] = sum(x["named_strict"] for x in out)
    stats["named_pairs_readable"] = sum(x["named_readable"] for x in out)
    stats["common_call_tokens"] = len(common_calls)
    print("outcomes", dict(stats))
    return out, stats


# --- step 4: power check --------------------------------------------------------------------------------------------
def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return round(xs[f] + (xs[c] - xs[f]) * (k - f), 1)


MATCHERS = [("loose", "named", "matched_token"), ("strict", "named_strict", "matched_token_strict"),
            ("readable", "named_readable", "matched_token_readable")]
FROZEN_MATCHER = "readable"   # strict failed the precision gate (see power.md); readable is the frozen rule
FIRST_AUDIT = """cached requests: 1389 (search pages 1389, of which equipment queries 1262; xml 0)
exam countries: AUT BEL BGR CZE ESP HUN MLT POL SVK
construction-anchor responses holding an exam-country award notice with an additional 33*/38* CPV: 190 (anchor notices, not outcomes)
FAIL: 1 equipment requests concern exam countries
  56e4a5517b2650f044a87e88028c144531fd6f52.json:  response holds exam-country notices ['362440-2026', '363094-2026', '363988-2026']: buyer-name ~ "sihtasutus põhja eesti regionaalhaigla" AND buyer-country IN (EST) AND classification-cpv IN (33100000 38000000) AND notice-type IN (cn-standard) AND publication-date>=20190723 AND publication-date<=20261128
exit code: 1"""


def handcheck_sample(outcomes, k=30, seed=20261129, field="named"):
    named = [o for o in outcomes if o.get(field)]
    if len(named) <= k:
        return named
    return random.Random(seed).sample(named, k)


def _fam_row(anchors, outcomes, fam, field):
    pa = [a for a in anchors if a["split"] == "practice" and (fam == "all" or a["family"] == fam)]
    ea = [a for a in anchors if a["split"] == "exam" and (fam == "all" or a["family"] == fam)]
    ids = {a["anchor_id"] for a in pa}
    oc = [o for o in outcomes if o["anchor_id"] in ids]
    nm = [o for o in oc if o.get(field)]
    rate = len(nm) / len(pa) if pa else 0
    lags = [o["lag_months"] for o in nm]
    return dict(pa=len(pa), with_named=len({o["anchor_id"] for o in nm}), named=len(nm), rate=rate, exam=len(ea),
                exp=len(ea) * rate, med=pct(lags, .5), p10=pct(lags, .1), p90=pct(lags, .9), allcalls=len(oc),
                with_any=len({o["anchor_id"] for o in oc}))


def _hand_table(L, sample, byid, labels, tokf):
    cell = lambda x: (x or "").replace("|", "/").replace("\n", " ")
    L.append("| # | label | why | token | lag | anchor (country, buyer, TED, string with the token) | call (TED, string with the token) |")
    L.append("|---|---|---|---|---|---|---|")
    for i, s in enumerate(sample, 1):
        a = byid[s["anchor_id"]]
        lab, why = labels.get(f"{s['anchor_id']}|{s['publication_number']}", ["?", ""])
        tok = s.get(tokf)
        actx = s.get("anchor_title_readable") or next((x for x in a.get("title_strings", []) if tok and tok in tokens_of(x)), a["title"])
        cctx = s.get("call_title_readable") if tokf.endswith("readable") else s.get("match_context_strict") or s.get("match_context")
        L.append(f"| {i} | {lab} | {cell(why)} | {tok} | {s['lag_months']} | {a['country']}, {cell(a['buyer_name'])[:35]}, "
                 f"{a['publication_number']}: {cell(actx)[:120]} | {s['publication_number']}: {cell(cctx)[:140]} |")


def step_power(anchors, outcomes, audit_text="", hand=None, notes=""):
    L = []
    byid = {a["anchor_id"]: a for a in anchors}
    hand = hand or {}
    L.append("# eval_intl power check (practice countries only)\n")
    L.append("Generated by `python -m eval_intl.build power`. Outcomes were fetched **only for practice countries**; "
             "for exam countries only construction award notices (anchors) were fetched.\n")
    summary = {}
    for name, field, tokf in MATCHERS:
        summary[name] = {fam: _fam_row(anchors, outcomes, fam, field) for fam in ("health", "lab", "all")}
    fz = summary[FROZEN_MATCHER]
    verdict = "clears" if fz["health"]["exp"] >= 30 else "does NOT clear"
    L.append(f"**Verdict:** with the frozen matcher (`{FROZEN_MATCHER}`) expected exam named calls are "
             f"health {fz['health']['exp']:.1f}, lab {fz['lab']['exp']:.1f}, all {fz['all']['exp']:.1f}: the protocol's "
             f">= 30 {verdict}. The loose matcher would clear it but fails on precision.\n")
    L.append("| matcher | family | practice anchors | with >=1 named call | named calls (pairs) | named / anchor | "
             "lag median (m) | lag p10 | lag p90 | exam anchors | expected exam named calls | clears >= 30 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, _, _ in MATCHERS:
        for fam in ("health", "lab", "all"):
            r = summary[name][fam]
            L.append(f"| {name} | {fam} | {r['pa']} | {r['with_named']} ({r['with_named'] / max(1, r['pa']):.0%}) | {r['named']} | "
                     f"{r['rate']:.3f} | {r['med']} | {r['p10']} | {r['p90']} | {r['exam']} | {r['exp']:.1f} | "
                     f"{'yes' if r['exp'] >= 30 else 'NO'} |")
    r = summary["loose"]["all"]
    L.append(f"\nBuyer-level calls (any family-CPV call of the same buyer, the plain secondary metric): {r['allcalls']} "
             f"anchor-call pairs; {r['with_any']} of {r['pa']} practice anchors ({r['with_any'] / max(1, r['pa']):.0%}) have >= 1; "
             f"expected exam pairs ~ {r['exam'] * r['allcalls'] / max(1, r['pa']):.0f}.\n")
    L.append("Lags are months from the anchor (award-notice publication) to the call's publication; the window is "
             "anchor -12 .. +72 months (capped at 2026-11-28). **Lag from completion: not available** (no anchor has a "
             "duration; see notes).\n")
    L.append("Matchers: **loose** = an anchor project token (proper name from the award notice's free text, corpus "
             "filters) in the call text; **strict** = loose minus every buyer name/city/title-town/NUTS word of the "
             "buyer's notices, tokens in > 20 % of the buyer's calls (buyers with >= 5 calls) and clinical/equipment/"
             "filler words; **readable** = a building/site name (capitalised, not generic, not the buyer's own words "
             "incl. inflections, not the city, not from an address or contact line) from the anchor's title-like strings "
             "(2-30 words, describing a building/project) appears in the call's title (eForms title fields; for R2 calls "
             "title-like strings of 2-30 words that are not addresses).\n")
    L.append("Temporal check inside practice (readable named calls per anchor): " + "; ".join(
        f"{fam} 2016-18 {_rate(anchors, outcomes, fam, '2016', '2018', 'named_readable'):.3f} vs 2019-21 "
        f"{_rate(anchors, outcomes, fam, '2019', '2021', 'named_readable'):.3f}" for fam in ("health", "lab")) + ".\n")
    cc = collections.Counter(a["country"] for a in anchors if a["split"] == "practice")
    cn = {name: collections.Counter(byid[o["anchor_id"]]["country"] for o in outcomes if o.get(f))
          for name, f, _ in MATCHERS}
    L.append("Practice anchors / named pairs (loose, strict, readable) by country: " + ", ".join(
        f"{c} {cc[c]}/{cn['loose'][c]},{cn['strict'][c]},{cn['readable'][c]}" for c, _ in cc.most_common()) + ".\n")
    ec = collections.Counter(a["country"] for a in anchors if a["split"] == "exam")
    L.append("Exam anchors by country (anchors only, no outcomes fetched): " + ", ".join(f"{c} {k}" for c, k in ec.most_common()) + ".\n")
    # precision gate
    L.append("## Precision gate (hand check before the freeze)\n")
    for name, field, tokf in (("strict", "named_strict", "matched_token_strict"), ("readable", "named_readable", "matched_token_readable")):
        sample = handcheck_sample(outcomes, field=field)
        labels = hand.get(name, {})
        c = collections.Counter(labels.get(f"{s['anchor_id']}|{s['publication_number']}", ["?"])[0] for s in sample)
        L.append(f"### {name}: {c['yes']} yes / {c['no']} no / {c['unclear']} unclear of {len(sample)} "
                 f"({'all pairs' if len(sample) < 30 else 'random sample, seed 20261129'}); "
                 f"gate (yes >= 80 %): {'PASS' if c['yes'] >= 0.8 * max(1, len(sample)) else 'FAIL'}\n")
        _hand_table(L, sample, byid, labels, tokf)
        L.append("")
    if notes:
        L.append(notes)
    L.append("## Cache audit runs (`python -m eval_intl.audit_cache`)\n")
    L.append("Run 1 (before the fix):\n\n```\n" + FIRST_AUDIT + "\n```\n")
    if audit_text:
        L.append("Run 2 (after deleting that file, purging and re-fetching every equipment query with the exam "
                 "exclusion, and dropping exam-country notices before caching):\n\n```\n" + audit_text.strip() + "\n```\n")
    with open(os.path.join(OUT, "power.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    return summary


def _rate(anchors, outcomes, fam, y0, y1, field="named"):
    pa = {a["anchor_id"] for a in anchors if a["split"] == "practice" and a["family"] == fam and y0 <= a["published"][:4] <= y1}
    return sum(1 for o in outcomes if o.get(field) and o["anchor_id"] in pa) / max(1, len(pa))


def load_pass1(anchors):
    """Re-run pass 1 from the cache (no network for cached pages)."""
    return step_fetch_outcomes(anchors)


NOTES = """## How the data were built, and what breaks the design

1. **Notice XML is not reachable.** `ted.europa.eu/{lang}/notice/{id}/xml` (and the HTML/udl/viewer pages) answer with an
   AWS WAF browser challenge (HTTP 202, empty body) from this environment; it was not worked around. Everything comes
   from the anonymous search API. For pre-eForms (R2) notices the API has no structured title, description, duration,
   lot data or national ID: only `FT` (the notice's text values as an unordered bag, one entry per language),
   `notice-title` (TI = "Country-Town: <English label of the main CPV>"), `classification-cpv` (main + additional,
   sorted) and buyer name/city/country. So:
   - **main CPV** = the code whose English label is the TI suffix (label->code learned as the intersection of
     `classification-cpv` over all notices with that label, plus the CPV 2008 labels of the anchor families);
     `main-classification-proc` for eForms notices. `classification-cpv IN (x)` matches x and all codes below it, main
     or additional, so the family filter is applied on this derived main CPV.
   - **title/description** of R2 notices = free-text lines of the original-language FT entry (lines that do not occur
     in another language's entry), minus e-mails/URLs/phones, short strings with digits (addresses), the buyer's name
     and city, company names (legal forms), form enumerations, strings shared by >= 3 buyers (review bodies, legal
     boilerplate) and, on the call side, strings of <= 20 words repeated in >= 2 of the buyer's notices. The anchor
     `title` field is a best guess among these strings; `ti` is the CPV-based TED title.
   - **duration / start / end / completion: unknown for every anchor.** R2 award notices (F03) carry no contract
     duration (it sits in the earlier F02 contract notice, which was not linked). The completion-based window of the
     protocol cannot be calibrated with this data; only the award anchor is usable.
   - **buyer_id: none.** Buyer match is normalised name (lower-case, parentheses, punctuation and legal forms removed)
     + same country; TED names vary (3 585 of 19 800 fetched candidate calls were rejected on the name), so recall is
     a lower bound.
2. **The API index starts on 2016-11-29.** Nothing earlier is searchable, so anchors are 2016-11-29 .. 2021-12-31 and
   the -12-month part of the outcome window is truncated for anchors published before 2017-11-29.
3. **Anchor families used:** health = main CPV 45215000, 452151xx (health buildings, clinics, hospital facilities,
   operating theatres, ICU, ...) or exactly 45215200; lab = 452146xx (research/laboratory) or 452144xx (higher
   education). Award notices whose main CPV is generic (45000000, 45210000: 567 notices) are not anchors.
   Outcomes: health = main CPV 331* minus 3314*; lab = 38* minus 381*/382*; notice-type `cn-standard` (covers R2 F02/F05
   and eForms); `can-modif` never read. Dedupe: one unit per country + buyer + family + project (token overlap), the
   earliest award kept with its own tokens only.
4. **Project tokens (deviations from the brief, needed because R2 text is a bag):** words >= 5 letters that occur
   capitalised (proper names) in project-describing strings (strings containing a building/health/research stem), minus
   the generic list, minus the buyer's own name tokens, minus tokens in > 1 % of anchor texts (texts, not titles: no
   titles exist), plus the buyer's city unless it is part of the buyer's name (loose matcher). At match time an anchor
   token is ignored if it is used by >= 3 distinct buyers (anchor corpus + calls), occurs in > 0.5 % of calls, or in
   > 20 % of the buyer's calls (>= 5 calls). Strict and readable add the exclusions in the matcher paragraph above.
   These corpus rules are re-applied to the exam calls by the same code (`step_outcomes(split="exam")`).
5. **Precision gate and recall.** Loose matches are mostly the buyer's own words, sites and addresses; strict still
   matches mostly street addresses and site names (5/30 yes): it fails the gate, so the READABLE rule is frozen. It is
   precise enough to read (13/22 yes, 3 unclear) but finds only 22 named pairs in 1 623 practice anchors, so the exam
   would see about 4 named calls. Widening is allowed but does not rescue it: the period cannot start before
   2016-11-29 (API) or end after 2021 (5-year follow-up); taking every award notice with a family CPV anywhere in its
   CPV list (6 897 instead of 4 254 notices, +62 %) would give roughly 6-7 expected named calls. The root cause is the
   missing notice XML (no real titles/descriptions for 2016-2023 notices); with XML titles the readable rule would
   likely find many more pairs (see the eForms-era calls, where it works).
6. **Text quality changes with calendar time.** Calls from late 2023 on are eForms with real title/description fields;
   earlier calls only have the FT bag. The named rate is higher for 2019-21 anchors than 2016-18 anchors, partly for
   this reason, and lags of named calls are pulled towards the eForms era.
7. **Concentration.** Germany is ~73 % of practice anchors; named pairs come from few buyers (a single buyer can
   give 3-13 pairs). Exam anchors are spread over ESP/POL/AUT/CZE/BEL; with ~4 expected named calls no exam country
   could reach the >= 5 needed for pass criterion 2.
8. **Exam co-buyer incident (fixed).** One practice-country query (an Estonian buyer) returned three 2026 joint notices
   that also list an exam-country buyer; the cache audit caught it. The file was deleted unread (only the three
   publication numbers were printed by the audit), every cached equipment query was purged and re-fetched with
   `NOT buyer-country IN (<exam>)` (now required by the guard) and exam-country notices are dropped before caching.
"""


def main(argv):
    step = argv[0] if argv else "all"
    if step in ("anchors", "all"):
        step_anchors()
    anchors = json.load(open(os.path.join(OUT, "anchors.json")))
    if step in ("outcomes", "all"):
        pass1 = load_pass1(anchors)
        step_outcomes(anchors, pass1)
    if step in ("power", "all"):
        import subprocess
        outcomes = json.load(open(os.path.join(OUT, "outcomes_practice.json")))
        audit = subprocess.run([sys.executable, "-m", "eval_intl.audit_cache", "--list",
                                os.path.join(OUT, "cache_audit.txt")], capture_output=True, text=True,
                               cwd=os.path.dirname(OUT))
        hp = os.path.join(OUT, "handcheck.json")
        hand = json.load(open(hp)) if os.path.exists(hp) else None
        s = step_power(anchors, outcomes, audit.stdout + audit.stderr + f"exit code: {audit.returncode}\n", hand, NOTES)
        print(json.dumps({k: {f: round(v[f]["exp"], 1) for f in v} for k, v in s.items()}))
        if audit.returncode:
            sys.exit("cache audit FAILED")


if __name__ == "__main__":
    main(sys.argv[1:])
