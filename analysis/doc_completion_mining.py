#!/usr/bin/env python3
"""Mine planned-completion statements out of the tender documents of construction tenders (ST02 from Viran's own data).

Run from anywhere:  python3 analysis/doc_completion_mining.py [--dataset DIR] [--out analysis/results] [--stage scan|predict]
Stage "scan" reads notices + documents (DuckDB, selected columns only) and writes doc_completion_statements.json.
Stage "predict" turns the best statement per tender into a furniture window + light (verify.triage_light) and writes
cases/auto/predictions.json. Default runs both. Everything is rule based: no model call, every statement carries the verbatim
sentence, document id, file name and page marker.
"""
from __future__ import annotations
import argparse, calendar, datetime as dt, json, os, re, sys
from collections import Counter, defaultdict

import duckdb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
AS_OF = dt.date(2026, 11, 28)
MIN_DATE, MAX_DATE = dt.date(2026, 6, 1), dt.date(2033, 12, 31)

# ---------------------------------------------------------------- which tenders are construction / whole building
WHOLE_BUILDING_CPV = ("4521", "45453", "45454", "45210", "45200")
BUILDING_WORDS = re.compile(
    r"koulu|päiväkot|sairaal|terveys|kirjasto|kaupungintalo|toimisto|kampus|hoiva|palvelukot|urheilu|halli|uimahall|"
    r"asuinrakennus|toimitila|rakennus|saneeraus|peruskorjaus|laajennus|uudisrakennus|"
    r"skole|barnehage|sykehus|sjukhus|skola|förskola|vårdbo|byggnad|bygg(?:e|ing)|nybygg|rehab|omsorg|"
    r"\bschool|daycare|kindergarten|hospital|building|library|town hall|clinic|college|campus|gymnasium|"
    r"schule|kita\b|krankenhaus|rathaus|feuerwehr|neubau|hochbau|gebäude|sporthalle|turnhalle|kindergarten|"
    r"école|crèche|hôpital|mairie|bâtiment|gymnase|collège|lycée|construction d|"
    r"escuela|colegio|centro de salud|edificio|biblioteca|polideportivo|"
    r"escola|edifício|"
    r"budynek|szkoł|przedszkol|gmach|sala sportowa|"
    r"nemocnic|škol|budova|"
    r"gebouw|school\b|ziekenhuis|scuola|ospedale|edificio|palestra", re.I)
FURNITURE_RELEVANT = re.compile(
    r"koulu|päiväkot|sairaal|terveys|kirjasto|kaupungintalo|toimisto|kampus|hoiva|palvelukot|opisto|oppimis|"
    r"skole|barnehage|sykehus|sjukhus|skola|förskola|vårdbo|vård|omsorg|helse|"
    r"school|daycare|kindergarten|hospital|library|town hall|clinic|college|campus|office|care home|"
    r"schule|kita\b|krankenhaus|rathaus|feuerwehr|kindergarten|"
    r"école|crèche|hôpital|mairie|collège|lycée|"
    r"escuela|colegio|centro de salud|biblioteca|escola|"
    r"szkoł|przedszkol|nemocnic|škol|ziekenhuis|scuola|ospedale|"
    r"museum|teatro|theater|teater|kulttuuri|kultur|asema|station|brandstation|palokunta|paloasema|pelastus", re.I)
NOT_BUILDING = re.compile(r"serviceavtal|service\s|maintenance|vedlikehold|ylläpito|huolto|dostaw|agregat|asfaltti|päällys|tie\b|maantie|road|"
                          r"vassverk|vannverk|vesilaitos|silta|bridge|bro\b|ventilation|vattenverk|avlopp|ARV|klärschlamm|aufzug|lift|"
                          r"sem/edx|robot|building\s+management|isbana|medical|medicinsk|urządzeni|subestação|ramavtal", re.I)
FURNITURE_CPV = ("45214", "45215", "45216", "45212", "45213")

# ---------------------------------------------------------------- date grammar
MONTHS = {
    1: r"tammikuu|januar|janv|jan(?=\b)|ledn|styczn|enero|janvier|gennaio|janeiro|january",
    2: r"helmikuu|februar|febr|únor|unor|luty|lutego|febrero|février|fevrier|febbraio|fevereiro|february",
    3: r"maaliskuu|märz|maerz|marzec|marca|březn|brezn|marzo|mars(?=\b)|março|marco|march|maart|mart(?=\b)",
    4: r"huhtikuu|april|kwiet|dub(?:en|na)|abril|avril|aprile",
    5: r"toukokuu|mai(?=\b)|may(?=\b)|maj(?=\b)|maja(?=\b)|květ|kvet|mayo|maggio|maio|mei(?=\b)",
    6: r"kesäkuu|juni|czerw|červ(?:en|na)|junio|juin|giugno|junho|june",
    7: r"heinäkuu|juli|lipca|lipiec|červenec|julio|juillet|luglio|julho|july",
    8: r"elokuu|august|sierp|srpn|agosto|août|aout",
    9: r"syyskuu|september|wrze|září|zari|septiembre|septembre|settembre|setembro",
    10: r"lokakuu|oktober|październ|paźdz|říjn|rijn|octubre|octobre|ottobre|outubro|october",
    11: r"marraskuu|november|listopad|noviembre|novembre|novembro",
    12: r"joulukuu|dezember|december|desember|grud|prosin|diciembre|décembre|decembre|dicembre|dezembro",
}
MONTH_RE = "|".join(f"(?P<m{k}>{v})" for k, v in MONTHS.items())
_MONTH_ANY = "(?:" + "|".join(MONTHS.values()) + r")\w*\.?"
SEASONS = {  # month of the anchor per the protocol (last day of the period)
    "spring": (5, r"spring|kevät\w*|kevaa\w*|frühjahr\w*|fruhjahr\w*|frühling\w*|våren|varen|våråret|primavera|printemps|jaro|wiosn\w*"),
    "summer": (8, r"summer|kesä\w*|sommer\w*|sommaren|verano|été|ete(?=\s)|verão|verao|estate|léto|lato|latem"),
    "autumn": (11, r"autumn|fall(?=\s+(?:of\s+)?20)|syys\w*|herbst\w*|hösten|høsten|host(?:en)?|otoño|otono|automne|outono|autunno|podzim\w*|jesie\w*"),
    "winter": (2, r"winter|talv\w*|vinter\w*|vinteren|invierno|hiver|inverno|inverno|zim\w*"),
}
SEASON_RE = "|".join(f"(?P<s_{k}>{v[1]})" for k, v in SEASONS.items())
YEAR = r"(?P<y>20[2-3]\d)"
PAT = re.compile(
    r"(?P<iso>\b20[2-3]\d-\d{2}-\d{2}\b)"
    r"|(?P<dmy>\b(?P<d1>\d{1,2})[./-](?P<mo1>\d{1,2})[./-](?P<y1>20[2-3]\d|2[2-3])\b)"
    r"|(?P<dmon>\b(?P<d2>\d{1,2})\s*\.?\s*(?:de\s+|of\s+|på\s+)?(?:" + MONTH_RE.replace("(?P<m", "(?P<a") + r")\w*\.?,?\s*(?:de\s+|of\s+)?(?P<y2>20[2-3]\d))"
    r"|(?P<mony>(?:" + MONTH_RE + r")\w*\.?\s*(?:de\s+|of\s+|i\s+|vuonna\s+)?(?P<y3>20[2-3]\d))"
    r"|(?P<mmyy>\b(?P<mo4>0?[1-9]|1[0-2])\s*[/.]\s*(?P<y4>20[2-3]\d)\b)"
    r"|(?P<qtr>(?:\bQ(?P<q1>[1-4])\s*[/ -]?\s*(?P<y5>20[2-3]\d))|(?:(?P<y6>20[2-3]\d)\s*[/ -]?\s*Q(?P<q2>[1-4])\b)|"
    r"(?:\b(?P<q3>[1-4])\.?\s*(?:kvartal|kvartaal|quartal|quarter|neljännes|neljänne|kvartál|trimestre|trimestr|kw)\w*\s*(?:de\s+|of\s+)?(?P<y7>20[2-3]\d)))"
    r"|(?P<half>\b(?:H(?P<h1>[12])\s*[/ ]?\s*(?P<y8>20[2-3]\d)|(?P<y9>20[2-3]\d)\s*H(?P<h2>[12])\b))"
    r"|(?P<seas>\b(?:" + SEASON_RE + r")\s*(?:of\s+|de\s+|vuonna\s+|i\s+|im\s+|en\s+|em\s+)?(?P<y10>20[2-3]\d))"
    r"|(?P<pos>(?P<posw>alkuvuo\w*|loppuvuo\w*|vuoden\s+(?:alku|loppu)\w*|end\s+of|early|beginning\s+of|ende|anfang|slutten\s+av|slutet\s+av|fin\s+(?:de|d')|finales\s+de|início\s+de|final\s+de)\s*(?:of\s+|des\s+)?(?:(?:the\s+)?year\s+)?(?P<y11>20[2-3]\d))"
    r"|(?P<yr>\b(?:in|im|i|en|em|vuonna|vuoden|v\.|roku|durante|para|pour)\s+(?P<y12>20[2-3]\d)\b)",
    re.I)


def last_day(y: int, m: int) -> dt.date:
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def _mon_of(m: re.Match, prefix: str) -> int | None:
    for k in range(1, 13):
        if m.group(f"{prefix}{k}"):
            return k
    return None


def resolve(m: re.Match):
    """Return (anchor_date, precision, kind) per the protocol's mapping (last day of the stated period)."""
    g = m.groupdict()
    try:
        if g["iso"]:
            y, mo, d = map(int, g["iso"].split("-"))
            return dt.date(y, mo, d), "day", "date"
        if g["dmy"]:
            d, mo, y = int(g["d1"]), int(g["mo1"]), int(g["y1"])
            if y < 100:
                y += 2000
            return dt.date(y, mo, d), "day", "date"
        if g["dmon"]:
            mo = _mon_of(m, "a")
            return dt.date(int(g["y2"]), mo, int(g["d2"])), "day", "date"
        if g["mony"]:
            mo = _mon_of(m, "m")
            return last_day(int(g["y3"]), mo), "month", "month"
        if g["mmyy"]:
            return last_day(int(g["y4"]), int(g["mo4"])), "month", "month"
        if g["qtr"]:
            q = int(g["q1"] or g["q2"] or g["q3"]); y = int(g["y5"] or g["y6"] or g["y7"])
            return last_day(y, 3 * q), "quarter", "quarter"
        if g["half"]:
            h = int(g["h1"] or g["h2"]); y = int(g["y8"] or g["y9"])
            return last_day(y, 6 * h), "half", "half"
        if g["seas"]:
            y = int(g["y10"])
            for k, (mo, _) in SEASONS.items():
                if g[f"s_{k}"]:
                    if k == "winter":   # winter Y: Dec Y - Feb Y+1 -> end Feb Y+1 (protocol: winter Y-Y+1 -> 28/29 Feb of Y+1)
                        return last_day(y + 1, 2), "season", "season"
                    return last_day(y, mo), "season", "season"
        if g["pos"]:
            y = int(g["y11"]); w = g["posw"].lower()
            if w.startswith(("alku", "early", "beginning", "anfang", "início", "vuoden alku")):
                return dt.date(y, 4, 30), "season", "early year"
            return dt.date(y, 12, 31), "year", "end of year"
        if g["yr"]:
            return dt.date(int(g["y12"]), 12, 31), "year", "year"
    except (ValueError, TypeError):
        return None
    return None


# ---------------------------------------------------------------- cues
STRONG = re.compile(
    r"valmistu\w*|valmiiksi|valmis(?:ta|ksi)?\s+(?:viimeistään|mennessä)|luovut\w*|urakka-?aika\w*|käyttöönot\w*|työn?\s+(?:päättymis|loppu)\w*|"
    r"vastaanotto\w*|takuuaika\s+alkaa|"
    r"fertigstell\w*|fertiggestellt|bauende|bauzeit\w*|ausführungs(?:ende|frist|zeit\w*)|übergabe|uebergabe|inbetriebnahme|bezugsfertig\w*|"
    r"abnahme|vertragsende|baufertigstellung|"
    r"färdigställ\w*|slutbesikt\w*|slutdatum|överlämn\w*|inflytt\w*|klart\s+senast|färdig\w*|slutförd\w*|"
    r"ferdigstill\w*|ferdig(?:\s+(?:innen|senest|til))?|overlever\w*|overtak\w*|innflytt\w*|ferdigdato|sluttdato|mekanisk\s+ferdig|"
    r"færdig\w*|aflever\w*|overdragelse\w*|"
    r"achèvement|achevement|livraison|fin\s+des\s+travaux|fin\s+de\s+chantier|réception\s+des\s+travaux|mise\s+en\s+service|"
    r"finalizaci\w*|finalizar|fin\s+de\s+obra|entrega|puesta\s+en\s+(?:marcha|servicio)|plazo\s+de\s+ejecuci\w*|recepci\w*"
    r"|conclus\w*|conclusão|prazo\s+de\s+execu\w*|entrega\s+da\s+obra|"
    r"completion|completed|handover|hand-over|practical\s+completion|substantial\s+completion|"
    r"completion\s+date|date\s+for\s+completion|time\s+for\s+completion|programme|program\s+for|"
    r"zakończen\w*|oddani\w*|termin\s+realizacji|termin\s+wykonania|"
    r"oplever\w*|gereed|ultimazione|fine\s+lavori|dokončen\w*|ukončen\w*|odovzdan\w*|predanie|"
    r"inauguraç\w*|inaugurac\w*|avautuu|opens\s+to|grand\s+opening", re.I)
START = re.compile(r"aloit\w*|alkaa|alkamis\w*|työt\s+alka\w*|start\w*|baubeginn|beginn\w*|begin\w*|påbörj\w*|oppstart|igangs\w*|"
                   r"commenc\w*|inicio|início|inicio de|début|debut|démarrage|comienzo|rozpoczęci\w*|zahájen\w*|"
                   r"julkaistu|published|publicado|sopimuskauden\s+alku", re.I)
NEGATIVE = re.compile(
    r"tarjo\w*|tilbud\w*|offer\w*|tender\w*(?:\s+(?:deadline|submission))|\bbids?\b|angebot\w*|gebot\w*|abgabe\w*|bindefrist|anbud\w*|"
    r"offerte|oferta|propuesta|proposta|candidatur\w*|submission|submitted|inlämn\w*|innlevering|innsending|deadline|frist\b|"
    r"kysymy\w*|spørsmål|question\w*|clarif\w*|tarkennus|täsmennys|"
    r"takuu\w*|garanti\w*|warrant\w*|guarant\w*|gewährleist\w*|defect\w*|virhe\w*|reklamation\w*|garantia|"
    r"maksu\w*|payment\w*|zahlung\w*|betal\w*|invoice\w*|lasku\w*|factura\w*|pago|paiement|"
    r"voimassa|valid\s+(?:until|for)|gültig|bindande|julkaisu\w*|publication|osallistumis\w*|hakemu\w*|ilmoittaudu\w*|"
    r"vakuutus\w*|insurance|hinnat?\s|indeksi|index\w*|kustannus\w*|vuosikertomus|tilinpäätös|"
    r"vuokran\s+tarkist\w*|rent\s+review|tarkistetaan|licen[sc]e|certificat\w*|todistus\w*|expir\w*|päättyy\s+(?:\w+\s+){0,3}(?:vuosi|vuotta)|dpo|gdpr|"
    r"tarjouspyyntö|tilaisuus|tutustumis\w*|katselmus|besiktning\s+av\s+tomten|site\s+visit|infomøte|informasjons\w*|"
    r"opening\s+date|avaamis\w*|tilbudsåpn\w*|åpning\s+av|apertura\s+de\s+(?:ofertas|plicos)|ouverture\s+des\s+(?:plis|offres)|"
    r"tarjouskilpailu|tarjousaika|ilmoitus\w*|ilmoitettu|päivämäärä:?\s*\d", re.I)
PHASE = re.compile(r"vaihe\w*|phase\w*|bauabschnitt\w*|etapp\w*|delmilepæl\w*|milestone\w*|välitavoit\w*|osa-?alue\w*|osa\s+\d|stage\s+\d|"
                   r"delleverans\w*|delomleveranse\w*|section\s+\d|lot\s+\d|osaurakka|option\w*|optio\w*|vaihtoehto\w*|"
                   r"tilaajan\s+toimitus|ennakkotyö\w*|väliaik\w*|interim", re.I)
PROJECT = re.compile(r"urakka\w*|hanke\w*|kohde\w*|rakennus\w*|työ(?:t|n|)\b|koko\s+\w+|bauvorhaben|baumaßnahme|bauleistung\w*|bauvertrag|"
                     r"entreprise\w*|byggeprosjekt|prosjekt\w*|bygg\w*|kontrakt\w*|avtal\w*|works|project|contract|building|facility|"
                     r"obra\w*|obras|chantier|travaux|marché|projet|contrato|empreitada|roboty|inwestycj\w*|sopimus\w*|"
                     r"entreprise|opstart|byg\w*", re.I)
DOC_HINT = re.compile(r"sopimus|aikataulu|urakkaohjelma|urakkasopimus|kontrakt|vertrag|bauzeit|tidplan|fremdrift|framdrift|schedule|"
                      r"contract|avtal|agreement|programme|cahier|ccap|cctp|pliego|caderno|kilpailutus|tarjouspyynt|"
                      r"hankekuvaus|rakennusselostus|työselostus|ydinasiakirj|urakkaohje|lisätiedot|invitation|ausschreibung|"
                      r"beskrivelse|konkurransegrunnlag|kravspec|kommissorium|bestek|disciplinare|specyfikacja|siwz|swz|opz|zadávací", re.I)


def build_context(text: str, a: int, b: int):
    """Sentence-like context around [a, b): bounded by blank lines and sentence ends, clipped to ~420 chars."""
    lo = max(0, a - 260)
    left = text[lo:a]
    cut = max(left.rfind("\n\n"), left.rfind("--- page"), len(left) - 1 if False else -1)
    for m in re.finditer(r"(?<=[a-zåäöüéèáàóúñ0-9\)])[.!?;:]\s+(?=[A-ZÅÄÖÜÉ•\-–\d])", left):
        cut = max(cut, m.end() - 1)
    start = lo + (cut + 1 if cut >= 0 else 0)
    hi = min(len(text), b + 200)
    right = text[b:hi]
    end_rel = len(right)
    for m in re.finditer(r"\n\n|[.!?](?=\s+[A-ZÅÄÖÜÉ•])|--- page", right):
        # a '.' directly after a digit is part of a date: skip when followed by a month/number
        end_rel = m.start() + (1 if right[m.start()] in ".!?" else 0)
        break
    return start, b + end_rel


PAGE_RE = re.compile(r"--- page (\d+) ---")


def page_of(pages, pos: int) -> int | None:
    """pages = [(offset, n)] from PAGE_RE; the last marker at or before pos."""
    import bisect
    i = bisect.bisect_right([p[0] for p in pages], pos) - 1 if pages else -1
    return pages[i][1] if i >= 0 else None


YEAR_ANCHOR = re.compile(r"(?<!\d)20[2-3]\d(?!\d)|\d{1,2}[./-]\d{1,2}[./-]2[2-3](?!\d)")


class _M:
    """Match proxy with absolute offsets (PAT is run on a window of the text)."""
    def __init__(self, m, off):
        self._m, self._o = m, off
    def groupdict(self): return self._m.groupdict()
    def group(self, *a): return self._m.group(*a)
    def span(self): return (self._m.start() + self._o, self._m.end() + self._o)


def _date_matches(text: str):
    """PAT is slow on 150 MB, so run it only in windows around year-like tokens (every date form contains one)."""
    wins = []
    for y in YEAR_ANCHOR.finditer(text):
        lo, hi = max(0, y.start() - 60), min(len(text), y.end() + 14)
        if wins and lo <= wins[-1][1]:
            wins[-1][1] = hi
        else:
            wins.append([lo, hi])
    for lo, hi in wins:
        for m in PAT.finditer(text[lo:hi]):
            yield _M(m, lo)


def scan_text(text: str, filename: str):
    out = []
    pages = [(m.start(), int(m.group(1))) for m in PAGE_RE.finditer(text)]
    for m in _date_matches(text):
        r = resolve(m)
        if not r:
            continue
        anchor, prec, kind = r
        if not (MIN_DATE <= anchor <= MAX_DATE):
            continue
        a, b = m.span()
        # skip dates that are part of a longer numeric token such as an id
        if a > 0 and text[a - 1].isdigit():
            continue
        s, e = build_context(text, a, b)
        ctx = text[s:e]
        rel = a - s
        before = ctx[max(0, rel - 140):rel]
        after = ctx[rel + (b - a):rel + (b - a) + 60]
        # nearest completion cue before the date (or just after for table layouts like "04/2028 valmistuu")
        cue = None
        for cm in STRONG.finditer(before):
            cue = cm
        post_cue = STRONG.search(after[:40]) if cue is None else None
        if cue is None and post_cue is None:
            continue
        cue_pos = (len(before) - cue.end()) if cue else 0  # chars between cue and date
        # a start cue closer to the date than the completion cue means it is a start date
        st = None
        for sm in START.finditer(before):
            st = sm
        if cue is not None and st is not None and st.end() > cue.end() and (len(before) - st.end()) < 80:
            continue
        if cue is None and START.search(before[-50:]):
            continue
        if cue is not None:
            between = before[cue.end():]
            other = PAT.search(between)
            if other and not re.fullmatch(r"\s*(?:[–—-]|bis|to|until|till|päättyy|mennessä|til|innen|au|hasta|até|do|asti|saakka|\s)*", between[other.end():], re.I):
                continue   # a nearer date follows the cue: this one belongs to something else
        near = ctx[max(0, rel - 90):rel + (b - a) + 50]
        if NEGATIVE.search(near):
            continue
        cuetxt = (cue or post_cue).group(0)
        sc = 0.0
        sc += 2.0 if prec == "day" else 1.6 if prec == "month" else 1.2 if prec in ("quarter", "season", "half") else 0.6
        sc += 1.5 if cue_pos <= 60 else 0.5
        if re.search(r"(?:bis|until|till|to|päättyy|mennessä|viimeistään|senest|innen|au|hasta|até|do|asti|saakka|–|-)\s*$", before.rstrip()[-14:] + " ", re.I):
            sc += 0.7
        if PROJECT.search(ctx):
            sc += 0.7
        if PHASE.search(ctx):
            sc -= 1.8
        if DOC_HINT.search(filename or ""):
            sc += 0.6
        if re.search(r"(?:valmistu\w*|fertigstell\w*|completion|færdig|ferdigstill\w*|slutbesikt\w*|käyttöönot\w*|luovut\w*|achèvement|conclus\w*|finalizaci\w*|übergabe|handover)", cuetxt, re.I):
            sc += 0.8
        # other dates in the same sentence
        n_other = len(PAT.findall(ctx)) - 1
        if n_other >= 3:
            sc -= 1.0
        out.append({
            "date": anchor.isoformat(), "precision": prec, "kind": kind, "matched": m.group(0), "cue": cuetxt,
            "ctx": re.sub(r"\s+", " ", ctx).strip(), "pos": a, "score": round(sc, 2),
            "page": page_of(pages, a), "n_dates_in_sentence": n_other + 1,
        })
    return out


# ---------------------------------------------------------------- data
def load(dataset: str):
    con = duckdb.connect()
    n = os.path.join(dataset, "data", "notices.parquet")
    d = os.path.join(dataset, "data", "documents.parquet")
    con.sql(f"""create view tn as select tender_id, any_value(country) country, any_value(buyer_name) buyer,
        any_value(buyer_id) buyer_id, arg_min(title, published_at) title, min(published_at) first_pub,
        max(published_at) last_pub, list_distinct(flatten(list(cpv_codes))) cpvs, list(notice_ref) refs,
        arg_min(url, published_at) url
        from '{n}' group by 1""")
    tenders = con.sql("""select tn.* from tn where len(list_filter(cpvs, lambda x: x like '45%'))>0
        and tender_id in (select distinct tender_id from '""" + d + """')""").fetchall()
    cols = [c[0] for c in con.sql("select * from tn limit 0").description]
    tenders = [dict(zip(cols, r)) for r in tenders]
    return con, d, tenders


def classify(t: dict):
    cpvs = t["cpvs"] or []
    c45 = [c for c in cpvs if c.startswith("45")]
    title = t["title"] or ""
    whole_cpv = any(c.startswith(WHOLE_BUILDING_CPV) for c in c45)
    word = bool(BUILDING_WORDS.search(title))
    t["whole_building"] = whole_cpv or word
    t["whole_building_basis"] = "cpv" if whole_cpv else ("title" if word else None)
    not_bldg = bool(NOT_BUILDING.search(title))
    t["whole_building"] = t["whole_building"] and not not_bldg
    t["furniture_relevant"] = (not not_bldg) and (bool(FURNITURE_RELEVANT.search(title)) or any(c.startswith(FURNITURE_CPV) for c in c45))
    return t


def scan(dataset: str, outdir: str):
    con, dpath, tenders = load(dataset)
    for t in tenders:
        classify(t)
    by_id = {str(t["tender_id"]): t for t in tenders}
    ids = ",".join(f"'{i}'" for i in by_id)
    rows = con.execute(f"select tender_id, document_id, filename, text from '{dpath}' where tender_id in ({ids})").fetchall()
    stmts = []
    n_docs = 0
    docs_per_tender = Counter()
    for tid, did, fn, text in rows:
        if not text:
            continue
        n_docs += 1
        docs_per_tender[str(tid)] += 1
        for s in scan_text(text, fn or ""):
            s.update(tender_id=str(tid), document_id=int(did), filename=fn)
            stmts.append(s)
    return tenders, by_id, stmts, n_docs, docs_per_tender


def rank(stmts):
    """One best statement per tender: the highest score; ties go to the latest date (final completion over phases)."""
    best = {}
    for s in stmts:
        k = s["tender_id"]
        if s["score"] < 3.0:
            continue
        cur = best.get(k)
        if cur is None or (s["score"], s["date"]) > (cur["score"], cur["date"]):
            best[k] = s
    return best


def jdump(obj, path):
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False, default=str)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="/home/user/data/win-before-the-tender-drops")
    ap.add_argument("--out", default=os.path.join(ROOT, "analysis", "results"))
    a = ap.parse_args()
    tenders, by_id, stmts, n_docs, dpt = scan(a.dataset, a.out)
    best = rank(stmts)
    jdump({"n_docs_scanned": n_docs, "n_tenders": len(tenders), "statements": stmts,
           "best": best, "tenders": {k: {kk: vv for kk, vv in v.items() if kk != "refs"} for k, v in by_id.items()}},
          os.path.join(a.out, "doc_completion_statements.json"))
    print(f"tenders {len(tenders)} docs {n_docs} statements {len(stmts)} tenders-with-best {len(best)}")


if __name__ == "__main__":
    main()
