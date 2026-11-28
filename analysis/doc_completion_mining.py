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
    r"koulu|päiväkot|sairaal|terveys|kirjasto|kaupungintalo|toimisto|kampus|hoiva|palvelukot|palveluasum|asumispalvelu|opisto|oppimis|"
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
    r"valmistu\w*|\bvalmis\b|vastaanotettu|valmiiksi|valmis(?:ta|ksi)?\s+(?:viimeistään|mennessä)|luovut\w*|urakka-?aika\w*|käyttöönot\w*|työn?\s+(?:päättymis|loppu)\w*|"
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
    r"referens\w*|viimeisten\s+\w+\s+\(?\d*\)?\s*vuo\w*|viimeisen\s+\w+\s+\(?\d*\)?\s*vuo\w*|vuoden\s+aikana|last\s+\d+\s+years|past\s+\w+\s+years|vuokran\s+tarkist\w*|rent\s+review|tarkistetaan|licen[sc]e|certificat\w*|todistus\w*|expir\w*|päättyy\s+(?:\w+\s+){0,3}(?:vuosi|vuotta)|dpo|gdpr|"
    r"tarjouspyyntö|tilaisuus|tutustumis\w*|katselmus|besiktning\s+av\s+tomten|site\s+visit|infomøte|informasjons\w*|"
    r"opening\s+date|avaamis\w*|tilbudsåpn\w*|åpning\s+av|apertura\s+de\s+(?:ofertas|plicos)|ouverture\s+des\s+(?:plis|offres)|"
    r"tarjouskilpailu|tarjousaika|ilmoitus\w*|ilmoitettu|päivämäärä:?\s*\d", re.I)
PHASE = re.compile(r"\bvaihe\w*|\bphase\w*|bauabschnitt\w*|etapp\w*|delmilepæl\w*|milestone\w*|välitavoit\w*|osa-?alue\w*|osa\s+\d|stage\s+\d|"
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
        if re.match(r"\s*(?:[–—-]+|\b(?:bis|to|until|till|asti|saakka|til|innen)\b)\s*[^.;]{0,25}?20[2-3]\d", ctx[rel + (b - a):]) and prec in ("day", "month"):
            continue   # start of a range 'A - B': the end B is the completion
        near = ctx[max(0, rel - 90):rel + (b - a) + 50]
        if NEGATIVE.search(near):
            continue
        cuetxt = (cue or post_cue).group(0)
        sc = 0.0
        sc += 2.0 if prec == "day" else 1.6 if prec == "month" else 1.2 if prec in ("quarter", "season", "half") else 0.9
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
            "ctx": re.sub(r"\s+", " ", ctx).strip(),
            "quote": re.sub(r"\s+", " ", text[max(s, a - 230):min(e, b + 110)]).strip(), "pos": a, "score": round(sc, 2),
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
        max(published_at) last_pub, max(value) value, any_value(currency) currency, list_distinct(flatten(list(cpv_codes))) cpvs, list(notice_ref) refs,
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
    rows = con.execute(f"select tender_id, document_id, filename, file_path, text from '{dpath}' where tender_id in ({ids})").fetchall()
    stmts = []
    n_docs = 0
    docs_per_tender = Counter()
    for tid, did, fn, fpath, text in rows:
        if not text:
            continue
        n_docs += 1
        docs_per_tender[str(tid)] += 1
        for s in scan_text(text, fpath or fn or ""):
            s.update(tender_id=str(tid), document_id=int(did), filename=fn, file_path=fpath)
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


# ---------------------------------------------------------------- stage 2: predictions, backtest, coverage
def _sig_entry():
    import yaml
    reg = yaml.safe_load(open(os.path.join(ROOT, "schema", "signal_types.yaml")))
    return reg["ST02"]


def furniture_window(anchor: dt.date, country: str):
    """ST02 window via the registry (verify.registry_window): FI + CPV 39 -> anchor-17..anchor-8 months, else anchor-9..anchor-0."""
    import verify as vf
    lo, hi = vf.registry_window(_sig_entry(), -1, country, "39")
    return vf.add_months(anchor, -int(hi)), vf.add_months(anchor, -int(lo)), (lo, hi)


def light_for(anchor: dt.date, country: str, earliest: dt.date, latest: dt.date) -> str:
    """verify.triage_light on a synthetic case: generic furniture supplier in the buyer's country, stage L4 (completion stated)."""
    import verify as vf, yaml
    prof = yaml.safe_load(open(os.path.join(ROOT, "schema", "supplier_profile.fi_furniture.yaml")))
    prof["regions"] = [country]
    case = {"project": {"buyer": {"country": country, "nuts": country}}}
    p = {"expected": {"cpv_division": "39"}, "window": {"earliest": earliest.isoformat(), "latest": latest.isoformat()}}
    t = {"as_of": AS_OF.isoformat(), "stage_level": "L4", "expected_call": earliest.isoformat()}
    return vf.triage_light(case, p, t, prof)


def hilma_calls(business_id: str, since: dt.date):
    """Finnish buyer's CPV 39 calls for competition on Hilma since a date (buying_route.search), or None if unavailable."""
    try:
        import buying_route as br
        br.load_env()
        rows = br.search({"search": "39*", "searchFields": "cpvCodes", "queryType": "full",
                          "filter": f"organisationNationalRegistrationNumber eq '{br.odata(business_id)}' and datePublished ge {since.isoformat()}T00:00:00Z and isCancelled eq false",
                          "orderby": "datePublished asc"})
        return [{"id": r.get("noticeNumber") or r.get("id"), "published": (r.get("datePublished") or "")[:10], "title": r.get("titleFi"),
                 "cpv": r.get("cpvCodes"), "mainType": r.get("mainType"), "isPlan": r.get("isPlan"),
                 "framework_or_dps": bool(r.get("includesFrameworkAgreement") or r.get("includesDynamicPurcharingSystem"))}
                for r in rows if br.is_product(r, "39") and not r.get("isPlan") and r.get("mainType") == "ContractNotices"]
    except Exception as e:  # network / key problems must not break the run
        return {"error": str(e)[:120]}


def dataset_calls(con, dataset: str, buyer_name: str, tender_id: str, since: dt.date):
    """Same-buyer CPV 39 calls for competition in the dataset since a date. Matched on the buyer NAME (buyer_id can be a platform
    id, e.g. German bkms), never on the tender itself."""
    n = os.path.join(dataset, "data", "notices.parquet")
    rows = con.execute(f"""select published_at::date, notice_ref, title, cpv_codes from '{n}'
        where lower(trim(buyer_name)) = lower(trim(?)) and notice_type='competition' and published_at::date >= ?
        and tender_id::varchar <> ? and len(list_filter(cpv_codes, lambda x: x like '39%'))>0 order by 1""", [buyer_name, since, tender_id]).fetchall()
    return [{"published": str(r[0]), "ref": r[1], "title": r[2]} for r in rows]


def predict(dataset: str, outdir: str, auto_dir: str):
    data = json.load(open(os.path.join(outdir, "doc_completion_statements.json")))
    T, best, stmts = data["tenders"], data["best"], data["statements"]
    hand = {}
    hp = os.path.join(outdir, "doc_completion_handcheck.json")
    if os.path.exists(hp):
        hand = json.load(open(hp))
    qen = {}
    qp = os.path.join(outdir, "doc_completion_quote_en.json")
    if os.path.exists(qp):
        qen = json.load(open(qp))
    con = duckdb.connect()
    preds = []
    for k, st in best.items():
        t = T[k]
        if not (t["whole_building"] and t["furniture_relevant"]):
            continue
        if st["precision"] == "year" and st["score"] < 3.5:
            continue
        anchor = dt.date.fromisoformat(st["date"])
        made = dt.datetime.fromisoformat(str(t["first_pub"])).date()
        earliest, latest, (lo, hi) = furniture_window(anchor, t["country"])
        light = light_for(anchor, t["country"], earliest, latest) if anchor > AS_OF else "n/a (completion date already passed)"
        pr = {
            "tender_id": k, "tender": (t["title"] or "")[:140], "buyer": t["buyer"], "buyer_id": t["buyer_id"], "country": t["country"],
            "made_as_of": made.isoformat(), "quote": st["quote"], "quote_en": qen.get(k, {}).get("en"),
            "completion": st["date"], "completion_precision": st["precision"], "completion_matched_text": st["matched"], "cue": st["cue"],
            "predicted_window": {"earliest": earliest.isoformat(), "latest": latest.isoformat(), "months_before_completion": [lo, hi],
                                 "rule": "registry ST02 " + ("lag.by_country.FI (CPV 39)" if t["country"] == "FI" else "default lag 0..9 months")},
            "light": light, "stage_level": "L4", "score": st["score"],
            "source": {"document_id": st["document_id"], "file": st["file_path"] or st["filename"], "page": st["page"],
                       "notice_url": t["url"], "page_marker": f"--- page {st['page']} ---" if st["page"] else None},
            "hand_check": hand.get("predictions", {}).get(k[:8], {}),
        }
        # furniture calls already visible (same buyer, CPV 39, after the tender was published)
        pr["furniture_calls_since_made_as_of"] = {"dataset": dataset_calls(con, dataset, t["buyer"], k, made) if t["buyer"] else []}
        if t["country"] == "FI" and t["buyer_id"]:
            pr["furniture_calls_since_made_as_of"]["hilma"] = hilma_calls(t["buyer_id"], made)
        preds.append(pr)
    return preds


STOP = {"urakka", "rakennus", "uusi", "suomi", "rakennustyöt", "kvr", "koulun", "koulu", "ennakkoilmoitus", "uudisrakennus", "hanke"}


def _tokens(s: str):
    return {w for w in re.findall(r"[^\W\d_]{5,}", (s or "").lower()) if w not in STOP}


def backtest(preds):
    """Eligible = hand-checked: correct completion statement, building-level, furniture plausible. Evaluated when the window has opened
    by the dataset end (AS_OF) and the tender (the statement) was public before the window closed."""
    rows = []
    for p in preds:
        h = p["hand_check"]
        if not (h.get("statement_correct") and h.get("level") == "building" and h.get("furniture_plausible")):
            continue
        earliest, latest = (dt.date.fromisoformat(p["predicted_window"][k]) for k in ("earliest", "latest"))
        made = dt.date.fromisoformat(p["made_as_of"])
        if earliest > AS_OF:
            continue
        r = {"tender": p["tender"], "buyer": p["buyer"], "country": p["country"], "completion": p["completion"],
             "window": [earliest.isoformat(), latest.isoformat()], "made_as_of": made.isoformat()}
        if made > latest:
            r.update(outcome="not_predictive", note="statement published after the window had closed")
            rows.append(r); continue
        calls = list(p["furniture_calls_since_made_as_of"]["dataset"])
        hil = p["furniture_calls_since_made_as_of"].get("hilma")
        seen = {c["published"] + c["title"] for c in calls}
        for c in (hil if isinstance(hil, list) else []):
            if c["published"] + (c["title"] or "") not in seen and not c["framework_or_dps"]:
                calls.append({"published": c["published"], "title": c["title"], "ref": "hilma:" + str(c["id"])})
        tk = _tokens(p["tender"])
        named = [c for c in calls if tk & _tokens(c["title"])]
        r["same_buyer_cpv39_calls"] = [{"published": c["published"], "title": (c["title"] or "")[:90]} for c in calls]
        if named:
            c = sorted(named, key=lambda c: c["published"])[0]
            pub = dt.date.fromisoformat(c["published"])
            r["project_named_call"] = {"published": c["published"], "title": (c["title"] or "")[:90]}
            r["months_before_completion"] = round((dt.date.fromisoformat(p["completion"]) - pub).days / 30.44, 1)
            r["outcome"] = "hit" if earliest <= pub <= latest else ("early" if pub < earliest else "late")
        else:
            r["outcome"] = "no_named_call_window_closed" if latest < AS_OF else "pending_window_open_no_call_yet"
        rows.append(r)
    return rows


def finalize(dataset: str, outdir: str, auto_dir: str):
    data = json.load(open(os.path.join(outdir, "doc_completion_statements.json")))
    T, best = data["tenders"], data["best"]
    hand = json.load(open(os.path.join(outdir, "doc_completion_handcheck.json")))
    preds = predict(dataset, outdir, auto_dir)
    vcon = duckdb.connect()
    dpath = os.path.join(dataset, "data", "documents.parquet")
    for pr in preds:   # every quote must be found, word for word (whitespace collapsed), in the source document text
        src = pr["source"]
        row = vcon.execute(f"select text from '{dpath}' where document_id = ? and file_path is not distinct from ?", [src["document_id"], src["file"] if src["file"] != src.get("_fn") else None]).fetchone()
        if row is None:
            row = vcon.execute(f"select text from '{dpath}' where document_id = ? limit 1", [src["document_id"]]).fetchone()
        pr["quote_found_in_source"] = bool(row and pr["quote"] in re.sub(r"\s+", " ", row[0] or ""))
    routes = json.load(open(os.path.join(outdir, "doc_completion_routes.json")))   # buying_route.check(buyer, "39", 2026-11-28), run once
    for pr in preds:
        pr["hand_check"] = hand["predictions"].get(pr["tender_id"], {})
        for bname, r in routes.items():
            if pr["country"] == "FI" and (pr["buyer"] or "").startswith(bname):
                pr["buying_route"] = {"verdict": r.get("verdict"), "own_frameworks_or_dps": r.get("own_fw"), "note": "buying_route.py, indicative (known false positives); ST09 cap NOT applied to the light"}
    order = {"green": 0, "yellow": 1, "red": 2}
    prec = {"day": 0, "month": 1, "quarter": 2, "season": 2, "half": 2, "year": 3}

    def eligible(p):
        h = p["hand_check"]
        return bool(h.get("statement_correct") and h.get("level") == "building" and h.get("furniture_plausible")
                    and dt.date.fromisoformat(p["completion"]) > AS_OF)
    top_order = ["Sallilan", "Noljakan", "Liedon keskuskoulun", "Joutsan päiväkoti", "Brundalen", "oppføring av ny barnehage", "Katharinengrundschule",
                 "Immersive Theater", "Omsundet", "Jämsän sosiaali", "palveluasumisen yksikkö", "Pukinmäenkaaren", "Laajasalon", "Bråvolltunet", "I-huset"]

    def pos(p):
        for i, k in enumerate(top_order):
            if k in p["tender"]:
                return i
        return 99
    preds.sort(key=lambda p: (not eligible(p), pos(p), order.get(p["light"], 3), prec[p["completion_precision"]], p["completion"]))
    bt = backtest(preds)
    # coverage by country over all CPV-45 tenders with documents, and over the whole-building subset
    cov = defaultdict(lambda: Counter())
    for k, t in T.items():
        for key, ok in (("construction_with_docs", True), ("whole_building_with_docs", t["whole_building"])):
            if ok:
                cov[t["country"]][key] += 1
                if k in best:
                    cov[t["country"]][key.replace("_with_docs", "_with_statement")] += 1
                    if best[k]["date"] > AS_OF.isoformat():
                        cov[t["country"]][key.replace("_with_docs", "_with_future_statement")] += 1
    tot = Counter()
    for c in cov.values():
        tot.update(c)
    cov_out = {cc: dict(v) for cc, v in sorted(cov.items(), key=lambda x: -x[1]["construction_with_docs"])}
    cov_out["ALL"] = dict(tot)
    for v in cov_out.values():
        for a, b in (("construction_with_statement", "construction_with_docs"), ("whole_building_with_statement", "whole_building_with_docs")):
            v[a.replace("with_statement", "share")] = round(v.get(a, 0) / v[b], 3) if v.get(b) else None
    n_stmt = len(data["statements"])
    sample = hand["precision_sample"]
    qen = json.load(open(os.path.join(outdir, "doc_completion_quote_en.json")))
    top = [p for p in preds if eligible(p)]
    res = [r for r in bt if r["outcome"] in ("hit", "early", "late", "no_named_call_window_closed")]
    summary = {
        "n_docs_scanned": data["n_docs_scanned"], "n_statements": n_stmt, "n_projects": len(best),
        "n_construction_tenders_with_docs": data["n_tenders"],
        "n_whole_building_projects": sum(1 for k in best if T[k]["whole_building"]),
        "n_predictions_furniture_relevant": len(preds), "n_predictions_hand_checked_good": len(top),
        "precision_sample": {"n": sample["n"], "correct": sample["correct"],
                             "building_level_correct": sample["building_level_correct"], "contract_level_correct": sample["contract_level_correct"],
                             "population": sample["population"], "note": sample["note"]},
        "examples": [{"tender": p["tender"], "buyer": p["buyer"], "country": p["country"], "quote": p["quote"],
                      "quote_en": p.get("quote_en"), "completion": p["completion"], "predicted_window": p["predicted_window"],
                      "light": p["light"], "source": p["source"]} for p in top[:10]],
        "backtest": {"n": len(bt), "n_resolved": len(res), "hits": sum(1 for r in bt if r["outcome"] == "hit"),
                     "pending_window_open": sum(1 for r in bt if r["outcome"].startswith("pending")),
                     "rows": bt,
                     "note": "Documents exist only for procedures from ~June 2026, so almost every window is still open. Of the resolved cases none is a hit: "
                             "Ikaalinen's furniture call came 6 weeks after the window closed (-6.6 months vs the document's 30.9.2026; it would sit at -8.6 against the news anchor 'autumn 2026'), "
                             "Mäntsälä Anttila has no named call (lease model)."},
        "coverage_by_country": cov_out,
    }
    jdump(summary, os.path.join(outdir, "doc_completion_summary.json"))
    os.makedirs(auto_dir, exist_ok=True)
    jdump(preds, os.path.join(auto_dir, "predictions.json"))
    write_docs(summary, preds, top, bt, hand, auto_dir, outdir)
    return summary, preds, top, bt


def write_docs(summary, preds, top, bt, hand, auto_dir, outdir):
    cov = summary["coverage_by_country"]
    ps = summary["precision_sample"]
    L = []
    L.append("# Completion dates found inside Viran's own tender documents (ST02 from documents), as of 2026-11-28\n")
    L.append("Idea: the construction tenders in the dataset state their planned completion inside the tender documents (contract schedule, "
             "'valmistuu', 'Fertigstellung', 'ferdigstillelse', 'slutbesiktning', ...). A rule-based scanner "
             "(`analysis/doc_completion_mining.py`, no model call) finds them, keeps the verbatim sentence, file, page marker and document id, "
             "and turns each into a dated furniture window per the ST02 registry (FI buyers: completion -17..-8 months; others 0..9 months before) "
             "and today's light from `verify.triage_light`. Hypothesis-level: ST02 is not promoted; none of these predictions is scored.\n")
    L.append("## Numbers\n")
    L.append(f"- Scanned {summary['n_docs_scanned']:,} document files of {summary['n_construction_tenders_with_docs']} construction tenders (CPV 45) with documents.")
    L.append(f"- {summary['n_statements']} dated completion statements, **{summary['n_projects']} tenders (projects) with at least one**, "
             f"{summary['n_whole_building_projects']} of them whole-building tenders (CPV 4521x/45453/45454/45210/45200 or a building word in the title).")
    L.append(f"- **Precision (hand-checked random sample): {ps['correct']}/{ps['n']} = {ps['correct']/ps['n']:.0%}** "
             f"({ps['building_level_correct']} building-level, {ps['contract_level_correct']} contract-level such as a trade package; "
             f"the sample is {ps['n']} of {ps['population']} whole-building extractions, so near a census). The 3 errors are listed below.")
    L.append(f"- Of the {summary['n_predictions_furniture_relevant']} furniture-relevant extractions, {summary['n_predictions_hand_checked_good']} are hand-checked "
             "(correct statement, building-level, furniture plausible, completion after today) and carry a live prediction.")
    L.append("- Coverage: share of construction tenders with documents that state a completion date: "
             f"**{cov['ALL']['construction_share']:.0%} of all CPV 45 tenders ({cov['ALL']['construction_with_statement']}/{cov['ALL']['construction_with_docs']}), "
             f"{cov['ALL']['whole_building_share']:.0%} of whole-building tenders ({cov['ALL']['whole_building_with_statement']}/{cov['ALL']['whole_building_with_docs']})**. "
             "A floor: many packages hold only drawings or forms, a date can sit in a scanned page that was not OCR'd, and the cue list is not exhaustive.\n")
    L.append("| Country | CPV 45 with docs | with statement | share | whole-building with docs | with statement | share |")
    L.append("|---|---|---|---|---|---|---|")
    for cc, v in cov.items():
        if cc != "ALL" and v["construction_with_docs"] < 5:
            continue
        sh = lambda x: "-" if x is None else f"{x:.0%}"
        L.append(f"| {cc} | {v['construction_with_docs']} | {v.get('construction_with_statement', 0)} | {sh(v['construction_share'])} | "
                 f"{v.get('whole_building_with_docs', 0)} | {v.get('whole_building_with_statement', 0)} | {sh(v.get('whole_building_share'))} |")
    L.append("\n(countries with fewer than 5 construction tenders are folded into ALL only)\n")
    L.append("## Backtest (honest, tiny)\n")
    L.append("Documents exist only for procedures from about June 2026, so nearly every completion is in 2027 or later and nearly every window is still open. "
             "Eligible = hand-checked building-level statement with plausible furniture, window already open on 2026-11-28. "
             "Calls searched: same buyer (exact name), CPV 39, call for competition, published after the tender; dataset plus Hilma for Finnish buyers (business ID).\n")
    L.append("| Project | Buyer | Completion | Window | Outcome |")
    L.append("|---|---|---|---|---|")
    for r in bt:
        o = r["outcome"]
        if o == "late":
            o = f"**late miss**: named call {r['project_named_call']['published']} ({r['months_before_completion']} months before completion)"
        elif o == "no_named_call_window_closed":
            o = "**miss**: window closed, no furniture call by this buyer"
        elif o == "pending_window_open_no_call_yet":
            o = "pending: window open, no call yet"
        elif o == "not_predictive":
            o = "not scored: statement published after the window had closed"
        L.append(f"| {r['tender'][:60]} | {r['buyer'][:30]} ({r['country']}) | {r['completion']} | {r['window'][0]} .. {r['window'][1]} | {o} |")
    L.append(f"\nResult: 0 hits, 2 resolved misses (Ikaalinen's call came 6 weeks after the window closed; Mäntsälä has no visible call, a lease model), "
             f"{summary['backtest']['pending_window_open']} pending. Joutsa's window closes 2026-11-30. This is no evidence for or against ST02: n is far below the 20 needed. "
             "The Finnish routes matter too: Pohjois-Karjala (Noljakka) and Etelä-Karjala buy furniture through frameworks, so no named call is expected there.\n")
    L.append("## Errors found in the precision sample\n")
    for it in hand["precision_sample"]["items"]:
        if not it["correct"]:
            L.append(f"- {it['title']} ({it['country']}, {it['date']}): {it['note']}.")
    L.append("\nKnown failure modes: start dates read as completions (building-part starts), bid/opening dates (filtered by a negative list, not perfectly), "
             "supply contracts that are not construction, a date range read at its first year ('2032-2033'), and form text around the sentence in German VOB documents.\n")
    open(os.path.join(outdir, "doc_completion_mining.md"), "w").write("\n".join(L) + "\n")

    R = []
    R.append("# Auto predictions from tender documents (as of 2026-11-28)\n")
    R.append("Each row is a construction tender in Viran's dataset whose own documents state a planned completion date. The quote is verbatim from the document "
             "(whitespace collapsed); file, page marker and document id say where. Window and light follow the ST02 registry and `verify.triage_light` "
             "(Finnish buyers: completion -17..-8 months; others: -9..0 months). The light is the *timing* light for a generic furniture supplier in that country; "
             "the ST09 route cap is not applied (indicative routes for Finnish buyers are in `predictions.json`). Live predictions, not scored. "
             "Method, precision (27/30 = 90%) and coverage: `analysis/results/doc_completion_mining.md`.\n")
    R.append("| # | Project | Buyer | Completion | Furniture window | Light |")
    R.append("|---|---|---|---|---|---|")
    for i, pr in enumerate(top[:15], 1):
        R.append(f"| {i} | {pr['tender'][:70]} | {pr['buyer'][:34]} ({pr['country']}) | {pr['completion']} ({pr['completion_precision']}) | "
                 f"{pr['predicted_window']['earliest']} .. {pr['predicted_window']['latest']} | {pr['light']} |")
    R.append("")
    for i, pr in enumerate(top[:15], 1):
        src = pr["source"]
        R.append(f"### {i}. {pr['tender'][:90]}")
        R.append(f"{pr['buyer']} ({pr['country']}). Completion anchor **{pr['completion']}**, furniture window **{pr['predicted_window']['earliest']} .. {pr['predicted_window']['latest']}**, light **{pr['light']}**.\n")
        R.append(f"> {pr['quote']}\n")
        if pr.get("quote_en") and pr["quote_en"] != pr["quote"]:
            R.append(f"English (our translation): {pr['quote_en']}\n")
        R.append(f"Source: document {src['document_id']}, `{src['file']}`, {src['page_marker'] or 'no page marker (non-PDF)'}; tender published {pr['made_as_of']}. Notice: {src['notice_url']}")
        if pr.get("buying_route"):
            R.append(f"Route (indicative): {pr['buying_route']['verdict']}.")
        calls = pr["furniture_calls_since_made_as_of"]
        hil = calls.get("hilma")
        n_calls = len(calls["dataset"]) + (len(hil) if isinstance(hil, list) else 0)
        R.append(f"Furniture calls by this buyer since the tender (dataset + Hilma for FI): {n_calls}.\n")
    R.append("## Also extracted, not in the top 15\n")
    for pr in preds:
        if pr in top[:15]:
            continue
        h = pr["hand_check"]
        why = "good (rank > 15)" if pr in top else ("wrong statement" if not h.get("statement_correct") else
              "not furniture-relevant" if not h.get("furniture_plausible") else "completion already passed or not building-level")
        R.append(f"- {pr['tender'][:80]} ({pr['country']}, {pr['completion']}): {why}. {h.get('note','')}")
    open(os.path.join(auto_dir, "README.md"), "w").write("\n".join(R) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="/home/user/data/win-before-the-tender-drops")
    ap.add_argument("--out", default=os.path.join(ROOT, "analysis", "results"))
    ap.add_argument("--stage", default="all", choices=["scan", "predict", "all"])
    a = ap.parse_args()
    if a.stage == "predict":
        summary, preds, top, bt = finalize(a.dataset, a.out, os.path.join(ROOT, "cases", "auto"))
        print(f"predictions {len(preds)} good {len(top)} backtest rows {len(bt)}")
        return
    if a.stage == "scan" or a.stage == "all":
        pass
    tenders, by_id, stmts, n_docs, dpt = scan(a.dataset, a.out)
    best = rank(stmts)
    jdump({"n_docs_scanned": n_docs, "n_tenders": len(tenders), "statements": stmts,
           "best": best, "tenders": {k: {kk: vv for kk, vv in v.items() if kk != "refs"} for k, v in by_id.items()}},
          os.path.join(a.out, "doc_completion_statements.json"))
    print(f"tenders {len(tenders)} docs {n_docs} statements {len(stmts)} tenders-with-best {len(best)}")
    if a.stage == "all":
        summary, preds, top, bt = finalize(a.dataset, a.out, os.path.join(ROOT, "cases", "auto"))
        print(f"predictions {len(preds)} good {len(top)} backtest rows {len(bt)}")


if __name__ == "__main__":
    main()
