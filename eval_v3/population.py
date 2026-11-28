#!/usr/bin/env python3
"""Population of Finnish public building projects with a stated/noticed completion 2023-01..2026-10.

Built ONLY from Hilma construction notices (CPV 45*, published 2020-06..2025-10), never from furniture notices.
Stages:  python eval_v3/population.py        (needs eval_v3/.cache/construction_*.json from eval_v3/harvest.py)
Output: eval_v3/units.json (split fields are filled by eval_v3/split.py units), eval_v3/population_stats.json (feeds population.md).
"""
from __future__ import annotations
import base64, calendar, collections, datetime as dt, glob, hashlib, json, os, re, sys, time, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "route_test")); sys.path.insert(0, HERE)
import buying_route as br
import hilma_cache  # noqa: F401
from split import norm_id
br.load_env()
XMLDIR = f"{HERE}/.cache/xml"; os.makedirs(XMLDIR, exist_ok=True)

TYPES = [  # (type, regex on lowercase title)
    ("daycare", r"päiväkot|esikoulu|varhaiskasvatus|daghem|lastentalo|leikkikoulu"),
    ("library", r"kirjasto|bibliotek"),
    ("rescue_station", r"paloasema|pelastusasema|palo- ja pelastus|brandstation|räddningsstation|pelastuslaitoksen"),
    ("hospital_health", r"sairaala|terveysasema|terveyskeskus|hyvinvointikeskus|terveys- ja hyvinvointi|sote-keskus|sote-asema|sotekeskus|neuvola|lääkärikeskus|psykiatri|poliklinik|sjukhus|hälsocentral|hyvinvointiasema|terveystalo|toimintakeskus|vastaanottokeskus"),
    ("care_home", r"hoivakoti|hoivakot|palvelutalo|palvelukoti|vanhainkoti|hoiva|asumispalvelu|palveluasumi|palvelukeskus|vårdhem|ikääntyneiden|kehitysvammaisten"),
    ("school", r"koulu|lukio|oppimiskeskus|oppilaitos|ammattiopisto|opisto|skola|gymnasium|oppimisympäristö|kampus|monitoimitalo|kouluk"),
]
BUILD = re.compile("|".join(p for _, p in TYPES))
MAJOR = re.compile(r"uudisrakenn|uudisrakent|\buusi|\buuden|laajennus|laajent|peruskorj|perusparan|saneera|kokonaisurakka|rakennusurakka|pääurakka|projektijohto|allianssi|kvr|rakentamisurakka|rakentaminen|rakennushanke|rakennustyöt|korjaus- ja muutos|remontti|kokonaisvaltai|rakennuttaminen|toteutusvaihe")
TRADE = re.compile(r"\b(lvi\w*|ivk|iv|iv-\w*|sähkö\w*|putki\w*|ilmanvaihto\w*|rakennusautomaatio\w*|automaatio\w*|laitetoimitus\w*|toimitus\w*|kalustus|maanrakennus\w*|paalutus\w*|teräsrunko\w*|teräsrakenne\w*|teräsliitto\w*|elementti\w*|betoni\w*|runko\w*|julkisivu\w*|ikkuna\w*|lämpöpumppu\w*|kylmä\w*|jäähdytys\w*|sprinkler\w*|hissi\w*|piha\w*|pintaurakka\w*|lattia\w*|maalaus\w*|talotekniik\w*|rakennusosa\w*|paloturva\w*|paloilmoitin\w*)\b")
EXCL = re.compile(r"\bpurku|purkami|pihan|piha-?alue|pihojen|pihatyö|väistö|siirrettävä|siirtokelp|kuntotutk|siivous|kunnossapito|huoltoso|vesikatto|katon |katto|julkisivu|ikkunoi|paloilmoitin|opaste|kenttä|liikuntahall|urheilu|uimahall|jäähall|asfaltoi|päällystys|tilaelementti|aurinkopaneel|aurinkosähkö|maalämpö|lämmitysjärjestelm|lämmönjako|viemäri|vesijohto|kattilalaitos|jätekesk|pysäköin|leikkipaikka|leikkivälin|ravintola|keittiölaite|kylmäkalusteet|asiakaspalvelu|kiinteistönhoito|vartioin|valvonta|konsultti|suunnittelu|tutkimus|tarkastus|määräaikais|ulkoalue|ulko-?alue|kaukolämp|paikkaus|kuivaus|\bhuolto|palvelusopimus|asennus.{0,12}(laitteet|paneeli)|vesikate|katteen|tiilikate|lähiliikunta|väestönsuoj|kadun|vesijohto|vesivahinko|lvis-|viilennys|väistörakennu|väistötila|ovikorj|palo-ov|leikkipiha|ikkunoiden|keittiön|ruokasali|infra|ympäristön|saattoliikenn|käyttövesi|kunnantalo|kaupungintalo|virastotalo|tilamuutosurakka|korjaustyöt|korjausurakka|lattian|lattiapäällys|tiivistys|alapohja|\bhuolto|kosteus|homekorj|sisäilma")
CENTRAL = re.compile(r"hansel|kuntahankinnat|sarastia|tuomi logistiikka|monetra|sansia|hankintakeskus|hankintapalvelu|kuntien hankinta|ps-hankinta|hankintatoimi", re.I)
PUBLIC = re.compile(r"kaupunki|kunta\b|kuntayhtymä|kommun|stad\b|hyvinvointialue|sairaanhoito|senaatti|tilapalvelu|tilakeskus|\bstara\b|liikelaitos|koulutuskuntayhtymä|yliopisto|ammattikorkeakoulu|valtion |hallintovirasto|pelastuslaitos|\bsedu\b|\bsote\b|kiinteistöt|rakennuttaja|keskus-?kiinteistö|municipal", re.I)
PROPERTY = re.compile(r"tilapalvelu|tilakeskus|\bstara\b|senaatti|kiinteistöt|rakennuttaja|kuntayhtymä", re.I)  # builder differs from the user of the building
STOP = {"koulu", "koulun", "uusi", "uuden", "talo", "talon", "kaupunki", "kunta", "ja", "the", "new", "building", "school", "library", "incl"}
TRADE_WORDS = r"(lvi\w*|lvia\w*|ivk|iv|sähkö\w*|putki\w*|ilmanvaihto\w*|rakennusautomaatio\w*|automaatio\w*|kokonais\w*|rakennus\w*|pääurakka\w*|uudisrakennus\w*|laajennus\w*|peruskorjaus\w*|saneeraus\w*|urakka\w*|elementti\w*|teräs\w*|betoni\w*|maanrakennus\w*|paalutus\w*|runko\w*|talotekniik\w*|projektijohto\w*|allianssi\w*|toteutus\w*|sivu\w*|kvr|yhteistoiminnallinen|markkinavuoropuhelu\w*|kutsu\w*|osallistumishakemus\w*|tarjouspyyntö\w*|ennakkoilmoitus\w*|hankinta\w*|toteutus\w*|hanke\w*|kokonaisvaltai\w*|remontti\w*|rakentamis\w*|rakentaminen)"
CPV_WHOLE = re.compile(r"\b(4521\d{4}|45453\d{3}|45454\d{3})\b")

MONTHS = {"tammi": 1, "helmi": 2, "maalis": 3, "huhti": 4, "touko": 5, "kesä": 6, "heinä": 7, "elo": 8, "syys": 9, "loka": 10, "marras": 11, "joulu": 12}
KEYW = r"(valmistu\w*|valmiiksi|valmiina|käyttöön\w*|luovut\w*|urakka-aika\w*|urakka-ajan|työn kesto|töiden? (?:tulee|on)|loppuun|toteutusaika\w*|valmistuminen)"
DATE = r"(\d{1,2}\.\s?\d{1,2}\.\s?20\d\d|\d{1,2}/20\d\d|(?:tammi|helmi|maalis|huhti|touko|kesä|heinä|elo|syys|loka|marras|joulu)kuu\w*\s+20\d\d|\b20\d\d\b)"


def parse_date(s: str) -> tuple[dt.date, str] | None:
    s = s.strip().lower()
    m = re.match(r"(\d{1,2})\.\s?(\d{1,2})\.\s?(20\d\d)", s)
    try:
        if m: return dt.date(int(m[3]), int(m[2]), int(m[1])), "day"
        m = re.match(r"(\d{1,2})/(20\d\d)", s)
        if m and 1 <= int(m[1]) <= 12: y, mo = int(m[2]), int(m[1]); return dt.date(y, mo, calendar.monthrange(y, mo)[1]), "month"
        m = re.match(r"([a-zäö]+?)kuu\w*\s+(20\d\d)", s)
        if m and m[1] in MONTHS: y, mo = int(m[2]), MONTHS[m[1]]; return dt.date(y, mo, calendar.monthrange(y, mo)[1]), "month"
        m = re.fullmatch(r"(20\d\d)", s)
        if m: return dt.date(int(m[1]), 12, 31), "year"
    except ValueError: return None
    return None


def text_completion(text: str) -> tuple[dt.date, str, str] | None:
    """A completion/handover/contract-end date stated in free text: keyword followed within 90 chars by a date. Returns (date, precision, verbatim)."""
    t = re.sub(r"\s+", " ", text or "")
    best = None
    for m in re.finditer(KEYW + r"[^.;]{0,90}?" + DATE + r"(?:\s*[-–]\s*" + DATE + r")?", t, re.I):
        ds = [g for g in m.groups()[1:] if g]
        d = parse_date(ds[-1])
        if d and dt.date(2022, 6, 1) <= d[0] <= dt.date(2028, 12, 31) and not re.search(r"tarjou|määräaika|ilmoittaudu|viimeistään|osallistumis|kyselyt|markkinavuoro", t[m.start(): m.end()], re.I):
            cand = (d[0], d[1], t[max(0, m.start() - 20): m.end() + 20].strip())
            if best is None or (d[1] != "year" and best[1] == "year") or (d[1] == best[1] and d[0] > best[0]): best = cand
    return best


def fetch_xml(eid: str) -> str | None:
    num = eid[3:]; p = f"{XMLDIR}/{num}.xml"
    if os.path.exists(p): return open(p).read() or None
    for attempt in range(6):
        try:
            req = urllib.request.Request(f"https://api.hankintailmoitukset.fi/avp-eforms/external-read/v1/notice/{num}", headers={"Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"]})
            x = base64.b64decode(json.load(urllib.request.urlopen(req, timeout=40))["eForm"]).decode()
            open(p, "w").write(x); time.sleep(0.1); return x
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2 ** attempt * 2); continue
            open(p, "w").write(""); return None
        except Exception: time.sleep(2)
    return None


def xml_period(x: str, pub: dt.date) -> list[dict]:
    out = []
    for m in re.finditer(r"<cac:PlannedPeriod>(.*?)</cac:PlannedPeriod>", x, re.S):
        b = m.group(1); e = re.search(r"<cbc:EndDate>(\d{4}-\d\d-\d\d)", b); s = re.search(r"<cbc:StartDate>(\d{4}-\d\d-\d\d)", b)
        du = re.search(r'<cbc:DurationMeasure unitCode="(\w+)">(\d+)', b)
        if e: out.append({"end": e[1], "start": s[1] if s else None, "field": "cac:PlannedPeriod/cbc:EndDate", "snippet": re.sub(r"\s+", " ", b).strip()[:200]})
        elif du and s:
            n = int(du[2]); sd = dt.date.fromisoformat(s[1]); days = {"DAY": n, "WEEK": n * 7, "MONTH": round(n * 30.4375), "YEAR": n * 365}.get(du[1])
            if days: out.append({"end": (sd + dt.timedelta(days=days)).isoformat(), "start": s[1], "field": "StartDate + DurationMeasure", "snippet": re.sub(r"\s+", " ", b).strip()[:200]})
        elif du:
            n = int(du[2]); days = {"DAY": n, "WEEK": n * 7, "MONTH": round(n * 30.4375), "YEAR": n * 365}.get(du[1])
            if days: out.append({"end": (pub + dt.timedelta(days=days)).isoformat(), "start": None, "field": "DurationMeasure from publication date", "weak": True, "snippet": re.sub(r"\s+", " ", b).strip()[:200]})
    return out


def btype(title: str) -> str | None:
    t = title.lower()
    hits = [(t.find(m.group(0)), k) for k, p in TYPES for m in [re.search(p, t)] if m]
    return min(hits)[1] if hits else None


def name_key(title: str) -> str:
    t = re.sub(r"\(.*?\)", " ", title.lower())
    segs = re.split(r"[,/;:–]| - ", t)
    seg = next((g for g in segs if BUILD.search(g)), segs[0])
    seg = re.sub(r"\b" + TRADE_WORDS + r"\b", " ", seg); seg = re.sub(r"\b(uusi|uuden|uudet|uudisrakennus|ja|sekä|sr|aluehanke|ja|och|sekä)\b", " ", seg)
    toks = re.findall(r"[a-zåäö0-9\-]+", seg); out = []
    for i, w in enumerate(toks):
        out.append(w)
        if BUILD.search(w):
            if i == 0 and len(toks) > 1 and len(toks[1]) > 3: out.append(toks[1])
            break
    return " ".join(out[-3:]).strip()


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower().translate(str.maketrans("åäö", "aao"))).strip("_")[:50]


def link(n: dict) -> str:
    pid = n.get("procedureId"); num = n.get("noticeNumber") or n["id"]
    if pid and str(pid) != "0" and n["id"].startswith("EF-"): return f"https://www.hankintailmoitukset.fi/fi/public/procedure/{pid}/enotice/{n['id'][3:]}/"
    return f"hilma:{num}"


def place(buyer: str) -> str:
    b = re.sub(r"\s*(kaupunki|kunta|kommun|stad|kaupungin.*|kunnan.*)$", "", buyer, flags=re.I).strip()
    b = re.sub(r"(n|ssa)$", "", b) if re.search(r"(lan|län|rin|sen|nen)n$", b) else b
    return b


def stem(u: dict) -> str:
    w = [x for x in re.findall(r"[a-zåäö]{5,}", u["name"].lower()) if x not in STOP and not BUILD.search(x)]
    return (w[0][:6] if w else u["name"].lower()[:6]) + "|" + u["building_type"]


def merge_same_site(units):
    by, out, merged = {}, [], 0
    for u in sorted(units, key=lambda u: u["completion"]["date"]):
        k = (u["primary_buyer_id"], stem(u))
        if k in by:
            t = by[k]; merged += 1
            t["construction_notices"] = sorted(t["construction_notices"] + u["construction_notices"], key=lambda n: n["date"])
            t["aliases"] = sorted(set(t["aliases"]) | set(u["aliases"])); t["buyer_names"] = sorted(set(t["buyer_names"]) | set(u["buyer_names"]))
            t["owner_ids"] = sorted(set(t["owner_ids"]) | set(u["owner_ids"]))
            t["merged_projects"] = t.get("merged_projects", 1) + 1
            if u["completion"]["date"] > t["completion"]["date"]:  # later project at the same site: use its completion
                t["completion"] = u["completion"]; t["prediction_date"] = u["prediction_date"]
        else: by[k] = u; out.append(u)
    return out, merged


PARENT_WORD = {"tilapalvelut": "kaupunki", "tilapalvelu": "kunta", "talotoimi": "kaupunki", "tilakeskus": "kaupunki", "tuki- ja kiinteistöpalvelut": "hyvinvointialue"}


def attach_users(units):
    """For buildings built by a property company/unit of a body (Tilapalvelut Oy, HVA property services), the owning body is the user."""
    for u in units:
        nm = u["buyer_names"][0]
        if not re.search(r"tilapalvelut? oy|tuki- ja kiinteistöpalvelut", nm, re.I): continue
        w = nm.split()[0]
        cands = [w.replace("hyvinvointialueen", "hyvinvointialue")] if "hyvinvointialue" in w.lower() else [w[:-1] + "n kaupunki" if False else w + " kaupunki", w + " kunta"]
        if "tuki- ja" in nm.lower(): cands = [" ".join(nm.split()[:2]).replace("hyvinvointialueen", "hyvinvointialue")]
        for c in cands:
            try: uid = norm_id(br.resolve_buyer(c)); u["user_ids"] = [uid]; u["user_names"] = [c]; break
            except SystemExit: continue
            except Exception: continue
    return units


def add_heldout(units):
    sc = {}
    for f in ("cases/heldout/score.json", "cases/heldout/r2/score.json"):
        for c in json.load(open(f"{ROOT}/{f}"))["cases"]: sc[c["id"]] = c
    ho = []
    for fn in sorted(glob.glob(f"{ROOT}/cases/heldout/raw/*.json") + glob.glob(f"{ROOT}/cases/heldout/r2/raw/*.json")):
        cid = os.path.basename(fn)[:-5]; d = json.load(open(fn)); bid = norm_id(d["buyer_business_id"]); sc_c = sc.get(cid, {})
        words = sorted({w for w in re.findall(r"[a-zåäö]{5,}", d["project"].lower()) if w not in STOP})
        users = ["0244688-2"] if cid == "t4_vanha_vaasan_sairaala" else []
        month = d["stated_completion"]["month"]; y, m = int(month[:4]), int(month[5:7]); cdate = dt.date(y, m, calendar.monthrange(y, m)[1])
        u = {"unit_id": "heldout_" + cid, "name": d["project"], "aliases": words, "building_type": btype(d["building_type"] + " " + d["project"]) or "other", "building_type_text": d["building_type"], "municipality": d.get("municipality") or "",
             "owner_ids": [bid], "user_ids": users, "buyer_names": [d["buyer"]], "primary_buyer_id": bid, "construction_notices": [],
             "completion": {"date": cdate.isoformat(), "basis": "stated completion in held-out case evidence (" + d["stated_completion"].get("precision", "") + ")",
                            "evidence": [{"evidence_ids": d.get("evidence_ids"), "field_or_quote": d["stated_completion"]["text"]}]},
             "prediction_date": dt.date(y - 1, m, min(cdate.day, calendar.monthrange(y - 1, m)[1])).isoformat(), "source": "heldout_case", "heldout_case": cid}
        pre = [w[:6] for w in words]
        for s_ in list(units):
            if s_["primary_buyer_id"] != bid and bid not in s_.get("user_ids", []): continue
            sw = [w[:6] for w in s_["aliases"] if len(w) >= 5]
            if set(sw) & set(pre) and s_.get("source") == "hilma_construction_notices":
                u["construction_notices"] += s_["construction_notices"]; u["merged_search_unit"] = s_["unit_id"]; units.remove(s_)
        ho.append(u)
    return units + ho, ho


MANUAL = [  # completion found outside Hilma (search-engine extracts, opened=false); only construction/opening news, never furniture
    {"ids": ["OLD-131103"], "name": "Pirtin koulu", "type": "school", "date": "2026-08-12", "basis": "web: opening/handover stated by the city",
     "url": "https://www.kuopio.fi/2026/08/11/uusi-pirtin-koulu-avaa-ovensa-oppilaille", "quote": "Kuopion uusi Pirtin koulu aloittaa toimintansa lukuvuoden käynnistyessä 12.8.2026."},
    {"ids": ["OLD-91536"], "name": "Riistaveden yhtenäiskoulu", "type": "school", "date": "2023-08-31", "basis": "web: opening stated by the city",
     "url": "https://www.kuopio.fi/uploads/2023/12/ks2024-kasvun-ja-oppimisen-palvelualueen-kayttosuunnitelma.pdf", "quote": "Riistaveden monitoimijatalo, jossa toimivat yhtenäiskoulu, kirjasto sekä nuorisopalvelut, aloitti toimintansa elokuussa 2023."},
    {"ids": ["OLD-138784"], "name": "Kuunsilta palvelutalo Juva", "type": "care_home", "date": "2024-12-31", "basis": "web: expected completion in local news headline (month)",
     "url": "https://www.juvanlehti.fi/aihe/Laitoshuolto", "quote": "Eloisan rakennuttama palvelutalo valmistuu Juvalle joulukuussa (Juvan Lehti 27.8.2024)"},
    {"ids": ["OLD-120902"], "name": "Varkauden pelastusasema", "type": "rescue_station", "date": "2024-09-30", "basis": "web: planned completion in press release (month)",
     "url": "https://www.sttinfo.fi/tiedote/69965692/varkaus-saa-uuden-nykyaikaisen-ja-toimivan-pelastusaseman?publisherId=55623418", "quote": "Pelastusaseman rakentaminen alkaa huhtikuussa 2023, ja se valmistuu syyskuussa 2024."},
    {"ids": ["EF-9833", "EF-26580"], "name": "Saarikellon päiväkoti", "type": "daycare", "date": "2026-10-19", "basis": "web: opening stated by the city",
     "url": "https://www.kuopio.fi/kuopionkaupunki/tilapalvelut/hankkeet-2/saarikellon-paivakodin-hanke", "quote": "Päiväkoti aloitti toimintansa 19.10.2026."},
]


def add_manual(units, notes):
    have = {n["id"] for u in units for n in u["construction_notices"]}
    for m in MANUAL:
        ns = [notes[i] for i in m["ids"] if i in notes]
        if not ns or any(i in have for i in m["ids"]): continue
        n = ns[0]; pb = norm_id(n["organisationNationalRegistrationNumber"]); cd = dt.date.fromisoformat(m["date"])
        key = name_key(n["titleFi"])
        units.append({"unit_id": slug(f"{n['organisationNameFi'].split()[0]}_{m['name']}")[:60] + "_" + hashlib.sha1((pb + m["name"]).encode()).hexdigest()[:4], "name": m["name"],
            "aliases": sorted({w for w in re.findall(r"[a-zåäö]{5,}", m["name"].lower()) if w not in STOP and not BUILD.search(w)} | {key}), "building_type": m["type"],
            "municipality": place(n["organisationNameFi"]), "owner_ids": [pb], "user_ids": [], "buyer_names": [n["organisationNameFi"]], "primary_buyer_id": pb,
            "construction_notices": [{"id": x["id"], "date": x["datePublished"][:10], "title": x["titleFi"], "url": link(x), "type": x["mainType"], "buyer_id": pb, "role": "main"} for x in ns],
            "completion": {"date": m["date"], "basis": m["basis"], "evidence": [{"url": m["url"], "field_or_quote": m["quote"], "opened": False, "source_type": "news"}]},
            "prediction_date": dt.date(cd.year - 1, cd.month, min(cd.day, calendar.monthrange(cd.year - 1, cd.month)[1])).isoformat(), "source": "hilma_construction_notices+web_completion"})
    return units


def main() -> int:
    t0 = time.time()
    notes = {}
    for f in glob.glob(f"{HERE}/.cache/construction_*.json"):
        for n in json.load(open(f)): notes[n["id"]] = n
    print("construction notices harvested:", len(notes))
    st = collections.Counter()
    cand = []
    for n in notes.values():
        title = n.get("titleFi") or ""
        if n.get("mainType") not in ("ContractNotices", "ContractAwardNotices", "PriorInformationNotices", "ContractModificationNotices") or n.get("isPlan"): st["drop_type"] += 1; continue
        if not BUILD.search(title.lower()): st["drop_no_building_word"] += 1; continue
        cpvs = str(n.get("cpvCodes") or "")
        if not any(c.startswith("45") for c in cpvs.split()): st["drop_cpv"] += 1; continue
        nm = n.get("organisationNameFi") or ""
        if CENTRAL.search(nm): st["drop_central_body"] += 1; continue
        if not PUBLIC.search(nm): st["drop_not_public_body"] += 1; continue
        if not n.get("organisationNationalRegistrationNumber"): st["drop_no_buyer_id"] += 1; continue
        n["_main"] = bool(MAJOR.search(title.lower()) or CPV_WHOLE.search(cpvs)) and not TRADE.search(title.lower()) and not EXCL.search(title.lower())
        n["_excl"] = bool(EXCL.search(title.lower()))
        cand.append(n)
    print("candidate notices:", len(cand), dict(st))
    # union-find by procedure and (buyer, name key)
    par = {n["id"]: n["id"] for n in cand}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    def union(a, b): par[find(a)] = find(b)
    byk, byp = {}, {}
    for n in cand:
        k = (norm_id(n["organisationNationalRegistrationNumber"]), name_key(n["titleFi"])); n["_key"] = k[1]
        if k[1]: 
            if k in byk: union(n["id"], byk[k])
            else: byk[k] = n["id"]
        p = n.get("procedureId")
        if p and str(p) != "0":
            if p in byp: union(n["id"], byp[p])
            else: byp[p] = n["id"]
    groups = collections.defaultdict(list)
    for n in cand: groups[find(n["id"])].append(n)
    units, dropped = [], collections.Counter()
    dropped_list = []
    for g in groups.values():
        g.sort(key=lambda n: n["datePublished"])
        mains = [n for n in g if n["_main"]]
        if not mains: dropped["no_main_construction_notice (only trade/minor/excluded works)"] += 1; continue
        first = mains[0]
        bt = btype(first["titleFi"]) or btype(" ".join(n["titleFi"] for n in g))
        # completion
        comps = []
        for n in g:
            pub = dt.date.fromisoformat(n["datePublished"][:10])
            if n["id"].startswith("EF-"):
                x = fetch_xml(n["id"])
                if x:
                    xt = re.sub(r"<[^>]+>", " ", x)
                    tcx = text_completion(xt)
                    if tcx: comps.append({"date": tcx[0].isoformat(), "basis": f"stated in eForms notice text ({tcx[1]} precision)", "notice": n, "quote": tcx[2], "weak": tcx[1] == "year", "main": n["_main"], "prec": tcx[1]})
                    for pp in xml_period(x, pub): comps.append({"date": pp["end"], "basis": "eForms contract period: " + pp["field"] + (" (weak)" if pp.get("weak") else ""), "notice": n, "quote": pp["snippet"], "weak": bool(pp.get("weak")), "main": n["_main"], "prec": "day"})
            tc = text_completion((n.get("titleFi") or "") + ". " + (n.get("descriptionFi") or ""))
            if tc: comps.append({"date": tc[0].isoformat(), "basis": f"stated in notice text ({tc[1]} precision)", "notice": n, "quote": tc[2], "weak": tc[1] == "year", "main": n["_main"], "prec": tc[1]})
        if not comps: dropped["no completion date found"] += 1; dropped_list.append((first["titleFi"], first["organisationNameFi"], "no completion date")); continue
        strong = [c for c in comps if not c["weak"]] or comps
        pick = max(([c for c in strong if c["main"]] or strong), key=lambda c: c["date"])
        cd = dt.date.fromisoformat(pick["date"])
        if not (dt.date(2023, 1, 1) <= cd <= dt.date(2026, 10, 31)): dropped[f"completion outside 2023-01..2026-10"] += 1; dropped_list.append((first["titleFi"], first["organisationNameFi"], f"completion {cd}")); continue
        key = first["_key"] or name_key(first["titleFi"])
        pb = norm_id(first["organisationNationalRegistrationNumber"]); bn = first["organisationNameFi"]
        words = sorted({w for w in re.findall(r"[a-zåäö]{5,}", key) if w not in STOP})
        aliases = sorted({key} | set(words)) if key else words
        pd = dt.date(cd.year - 1, cd.month, min(cd.day, calendar.monthrange(cd.year - 1, cd.month)[1]))
        u = {"unit_id": slug(f"{bn.split()[0]}_{key}")[:60] + "_" + hashlib.sha1((pb + key).encode()).hexdigest()[:4], "name": " ".join(w.capitalize() if i == 0 else w for i, w in enumerate(key.split())) or first["titleFi"],
             "aliases": aliases, "building_type": bt or "unknown", "municipality": place(bn) if re.search(r"kaupunki|kunta|kommun|stad", bn, re.I) else "",
             "owner_ids": [pb], "user_ids": [], "buyer_names": sorted({n["organisationNameFi"] for n in g}), "primary_buyer_id": pb,
             "construction_notices": [{"id": n["id"], "date": n["datePublished"][:10], "title": n["titleFi"], "url": link(n), "type": n["mainType"], "buyer_id": norm_id(n["organisationNationalRegistrationNumber"]), "role": "main" if n["_main"] else "trade_or_other"} for n in g],
             "completion": {"date": pick["date"], "basis": pick["basis"], "evidence": [{"notice_id": pick["notice"]["id"], "url": link(pick["notice"]), "field_or_quote": pick["quote"]}]},
             "prediction_date": pd.isoformat(), "source": "hilma_construction_notices"}
        if len({n["organisationNationalRegistrationNumber"] for n in g}) > 1: u["owner_ids"] = sorted({norm_id(n["organisationNationalRegistrationNumber"]) for n in g})
        units.append(u)
    print("units from search:", len(units), dict(dropped), "t=%ds" % (time.time() - t0))
    units, merged = merge_same_site(units)
    units = add_manual(units, notes)
    units = attach_users(units)
    units, ho = add_heldout(units)
    for u in units: u["unit_id"] = u["unit_id"][:80]
    print("after same-site merge:", len(units) - len(ho), "merged:", merged, "heldout added:", len(ho))
    json.dump(units, open(f"{HERE}/units.json", "w"), ensure_ascii=False, indent=1)
    json.dump({"units": units, "dropped": dict(dropped), "dropped_list": dropped_list[:400], "filter_counts": dict(st), "n_candidates": len(cand)}, open(f"{HERE}/.cache/units_stage1.json", "w"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
