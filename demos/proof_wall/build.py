#!/usr/bin/env python3
"""Build demos/proof_wall/data.json and index.html from the verified result files.
Run from anywhere: python3 demos/proof_wall/build.py
No case is typed here by hand except the three worked examples (Noodi, Tampere imaging, H2Go),
whose dates and quotes are read from cases/noodi_summary.md, NIGHT_RESULTS.md-linked case files and BIOPARTS.md."""
import json, re, statistics, subprocess, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TODAY = date(2026, 11, 29)
def D(s): return date.fromisoformat(s)
def load(p): return json.load(open(ROOT / p, encoding="utf-8"))

COUNTRY = {"AT":"Austria","BE":"Belgium","BG":"Bulgaria","HR":"Croatia","CY":"Cyprus","CZ":"Czechia","DK":"Denmark",
 "EE":"Estonia","FI":"Finland","FR":"France","DE":"Germany","EL":"Greece","HU":"Hungary","IE":"Ireland","IT":"Italy",
 "LV":"Latvia","LT":"Lithuania","LU":"Luxembourg","MT":"Malta","NL":"Netherlands","NO":"Norway","PL":"Poland",
 "PT":"Portugal","RO":"Romania","SK":"Slovakia","SI":"Slovenia","ES":"Spain","SE":"Sweden"}
def ted_url(ref):
    m = re.match(r"ted:[A-Z]+:(\d+-\d{4})$", ref or "")
    return f"https://ted.europa.eu/en/notice/-/detail/{m.group(1)}" if m else None
def ok(rows): return [r for r in rows if r.get("hand_check") == "ok"]

cases, warnings = [], []
def add(**k):
    k["days"] = (D(k["tender_date"]) - D(k["trace_date"])).days
    k["country_name"] = COUNTRY.get(k["country"], k["country"])
    cases.append(k)

# 1. grant traces in 11 countries
for r in ok(load("sources/results/money_scored.json")):
    add(id=r["unit_id"], family="money", status="hit", buyer=r["buyer"], country=r["country"],
        trace_date=r["grant_date"], trace_kind="project start date" if r["date_kind"] == "start" else "grant decision date",
        tender_date=r["call_date"], title=r["call_title"], tender_ref=r["call_ref"], tender_url=r.get("call_url"),
        source_url=r["source_url"], quote=r["quote"], event=r.get("project_title") or "",
        source_file="sources/results/money_scored.json")
    if int(r["lead_days"]) != cases[-1]["days"]: warnings.append(f"{r['unit_id']}: lead_days {r['lead_days']} != recomputed {cases[-1]['days']}")
# 2. visibility
for r in ok(load("sources/results/visibility/scored.json")):
    add(id=r["unit_id"], family=r["family"], status="hit", buyer=r["buyer"], country=r["country"],
        trace_date=r["trace_date"], trace_kind="page date", tender_date=r["published"], title=r["title"],
        tender_ref=r["notice_ref"], tender_url=ted_url(r["notice_ref"]), source_url=r["source_url"],
        quote=r["quote"], event=r.get("event", ""), industry=r.get("industry"),
        source_file="sources/results/visibility/scored.json")
    if int(r["lead_days"]) != cases[-1]["days"]: warnings.append(f"{r['unit_id']}: lead_days {r['lead_days']} != recomputed {cases[-1]['days']}")
# 3. Finnish lab equipment (family: grant-funded projects = money)
fi_lab = []
for r in ok(load("sources/fi_lab/scored.json")):
    fi_lab.append(dict(id=r["unit_id"], family="money", status="hit", buyer=r["buyer"], country="FI",
        trace_date=r["trace_date"], trace_kind="project start or grant date", tender_date=r["published"], title=r["title"],
        tender_ref="ted:FI:" + r["unit_id"].lstrip("f"), tender_url=ted_url("ted:FI:" + r["unit_id"].lstrip("f")),
        source_url=r["source_url"], quote=r["quote"], event=r["event"], source_file="sources/fi_lab/scored.json"))
    if int(r["lead_days"]) != (D(r["published"]) - D(r["trace_date"])).days: warnings.append(f"{r['unit_id']}: lead_days mismatch")

# 4. Oulu BioParts card
bp = load("sources/fi_grants/bioparts_card.json")
launch = bp["launch_news"]
bp_cases = []
for h in bp["happened"]:
    bp_cases.append(dict(id="bioparts-" + h["hilma_notice"], family="money", status="hit", buyer="Oulun yliopisto (Biocenter Oulu)",
        country="FI", trace_date=launch["date"], trace_kind="launch news date", tender_date=h["first_call"], title=h["title"],
        tender_ref="hilma:" + h["hilma_notice"], tender_url=None, source_url=launch["url"], quote=launch["quote"],
        event="BioParts (ERDF) equipment project, launch news.", source_file="sources/fi_grants/bioparts_card.json"))
    if h["days_after_launch_news"] != (D(h["first_call"]) - D(launch["date"])).days: warnings.append("bioparts days mismatch " + h["hilma_notice"])
due = bp["forecast"]["by"]
open_cases = [dict(id=f"bioparts-open-{i+1}", family="money", status="open", buyer="Oulun yliopisto (Biocenter Oulu)", country="FI",
    trace_date=launch["date"], trace_kind="launch news date", tender_date=due, title=t + " (forecast, due " + due + ")",
    tender_ref=None, tender_url=None, source_url=launch["url"], quote=launch["quote"],
    event="Still open: the project's public equipment list names it, no tender yet. Right end is the due date.",
    source_file="sources/fi_grants/bioparts_card.json") for i, t in enumerate(bp["not_out_yet"])]

# 5. worked examples (cases/noodi_summary.md, NIGHT_RESULTS.md T1/F1, sources/fi_grants/BIOPARTS.md)
manual = [
 dict(id="noodi", family="change", status="hit", buyer="Tampere University (Noodi building)", country="FI",
  trace_date="2024-05-07", trace_kind="page date", tender_date="2025-12-21", title="Laboratory furniture, 4 lots (Noodi, Hervanta campus)",
  tender_ref="hilma:2025-037017", tender_url="https://www.hankintailmoitukset.fi/fi/public/procedure/24827/enotice/37017/",
  source_url="https://www.srv.fi/srv-yrityksena/ajankohtaista/sijoittajauutinen/srv-toteuttaa-research-hubin-tampereen-sahkotalon-yhteyteen-ja-peruskorjaa-vanhan-rakennuksen-4814210",
  quote="Uudisosan rakennustyöt aloitetaan syksyllä 2024 ja Research Hub valmistuu kesällä 2026.",
  event="The builder announced the building and its completion date. The furniture call fell inside the window we predicted.",
  source_file="cases/noodi_summary.md", expect_days=593),
 dict(id="tampere-imaging", family="money", status="hit", buyer="Tampere University (Tampere Imaging Facility)", country="FI",
  trace_date="2025-04-16", trace_kind="page date", tender_date="2026-08-29", title="Fast 3D live cell imaging microscope",
  tender_ref="hilma:EF-55736", tender_url="https://www.hankintailmoitukset.fi/fi/public/procedure/36402/enotice/55736/",
  source_url="https://www.tuni.fi/en/news/record-funding-finnish-bioimaging-opens-new-opportunities",
  quote="Tampere Imaging Facility will use the funding to acquire equipment that enables the rapid 3D imaging of biological and biomaterial samples.",
  event="Research Council of Finland funding news. The tender does not name the grant; linked by content.",
  source_file="NIGHT_RESULTS.md (F1) and forecasts/money_finland/GRANTS.md", expect_days=500),
 dict(id="oulu-h2go", family="money", status="hit", buyer="University of Oulu (H2Go Invest)", country="FI",
  trace_date="2025-10-28", trace_kind="page date (funding news)", tender_date="2026-06-10",
  title="Relocatable filling and hydrogen production (electrolyser) device with transportable hydrogen storage",
  tender_ref="hilma:2026-051165", tender_url=None, source_url="https://www.oulu.fi/en/projects/h2go-invest",
  quote="a mobile hydrogen refueling station will be acquired",
  event="The university's funding news of 28 Oct 2025 announced the project (oulu.fi/fi/uutiset); the project page, quoted here, says what will be bought. The tender says it is carried out as part of the H2Go Invest project. That first call was suspended on 16 Aug 2026 and re-published on 22 Aug 2026.",
  source_file="sources/fi_grants/WATCH.md", expect_days=225),
 dict(id="kajaani-cobot", family="money", status="hit", buyer="Kainuu Vocational College, City of Kajaani (Teknologia kehittyy)", country="FI",
  trace_date="2025-05-21", trace_kind="page date (decision news)", tender_date="2025-10-07",
  title="KAO Cobottihitsausaseman hankinta (cobot welding station)",
  tender_ref="hilma:2025-031466", tender_url=None, source_url="https://kamk.fi/projektit/teknologia-kehittyy-investoinnit",
  quote='Hankkeessa otetaan käyttöön laitteistoja ja ratkaisuja, jotka tukevat nykyaikaista metallituotantoa, materiaalien tutkimusta, laadunvarmistusta, automaatiota ja kestävää valmistusta.',
  event="The Regional Council of Kainuu's news of 21 May 2025 announced the funding decision (kainuunliitto.fi); the project page, quoted here, says what will be bought. The tender quotes the project's application 405883 'Teknologia kehittyy investoinnit'.",
  source_file="sources/fi_grants/WATCH.md", expect_days=139),
 dict(id="kajaani-camera", family="money", status="hit", buyer="Kajaani University of Applied Sciences (Teknologia kehittyy)", country="FI",
  trace_date="2025-05-21", trace_kind="page date (decision news)", tender_date="2025-11-23",
  title="Motion amplification camera for teaching condition monitoring (small purchase)",
  tender_ref="hilma:2025-034720", tender_url=None, source_url="https://kamk.fi/projektit/teknologia-kehittyy-investoinnit",
  quote='Hankkeessa otetaan käyttöön laitteistoja ja ratkaisuja, jotka tukevat nykyaikaista metallituotantoa, materiaalien tutkimusta, laadunvarmistusta, automaatiota ja kestävää valmistusta.',
  event="Same funding decision news of 21 May 2025. The tender says it is part of the ERDF investment project Teknologia kehittyy (A81669).",
  source_file="sources/fi_grants/WATCH.md", expect_days=186),
]
for m in manual:
    exp = m.pop("expect_days", None)
    m["days"] = (D(m["tender_date"]) - D(m["trace_date"])).days
    if exp and exp != m["days"]: warnings.append(f"{m['id']}: expected {exp}, got {m['days']}")

# de-duplicate across files: same buyer and tender date (+-1 day for Oulu where TED and Hilma dates differ)
def norm(b): return re.sub(r"[^a-zäöå]", "", b.lower())
def same(a, b):
    ba, bb = norm(a["buyer"]), norm(b["buyer"])
    near = abs((D(a["tender_date"]) - D(b["tender_date"])).days) <= 1
    return near and (ba in bb or bb in ba or ba[:8] == bb[:8])
first = cases + manual + bp_cases
kept_fi = []
dups = []
for f in fi_lab:
    twin = next((c for c in first if same(c, f) and (c["country"] == "FI")), None)
    if twin:
        twin.setdefault("also_in", []).append(f["source_file"]); dups.append((f["id"], twin["id"]))
    else:
        kept_fi.append(f)
cases = first + kept_fi
seen = {}
for c in list(cases):
    k = (norm(c["buyer"]), c["tender_date"], c["title"][:30])
    if k in seen:
        seen[k].setdefault("also_in", []).append(c["source_file"]); cases.remove(c); dups.append((c["id"], seen[k]["id"]))
    else: seen[k] = c
cases += open_cases
for c in cases:
    c["days"] = (D(c["tender_date"]) - D(c["trace_date"])).days
    c["country_name"] = COUNTRY.get(c["country"], c["country"])
    if c["status"] == "hit" and c["days"] <= 0: warnings.append(f"{c['id']}: tender not after trace")
    if not c.get("quote"): warnings.append(f"{c['id']}: no quote")

# 6. Polish hospitals (grouped block)
fm = load("sources/forward_money/results.json")
list_date = "2025-03-10"
hosp = [r for r in fm if r.get("group") == "F" and int(r.get("calls") or 0) > 0]
items = []
for r in sorted(hosp, key=lambda r: int(r["lead_days"])):
    d = (D(r["first_call"]) - D(list_date)).days
    if d != int(r["lead_days"]): warnings.append("hospital " + r["application"] + ": lead mismatch")
    items.append(dict(buyer=r["buyer"], application=r["application"], first_call=r["first_call"], days=d, title=r["first_title"],
                      tender_ref="ted:PL:" + r["first_pub"], tender_url=ted_url("ted:PL:" + r["first_pub"])))
hl = [i["days"] for i in items]
hospitals = dict(id="pl-hospitals", family="money", status="hit", country="PL", country_name="Poland",
    buyer=f"{len(items)} Polish hospital projects", trace_date=list_date, trace_kind="list date",
    tender_date=max(i["first_call"] for i in items), first_tender_date=min(i["first_call"] for i in items),
    days=int(statistics.median(hl)), min_days=min(hl), max_days=max(hl), n=len(items),
    title="First tender after the national funding list of 10 March 2025: medical equipment and building work",
    source_url=items and fm[0]["list_url"], quote="", event="Hospitals named on the national funding list of 10 March 2025 that have published at least one tender since. The bar shows the median; each small tick is one hospital's first tender.",
    source_file="sources/forward_money/results.json", items=items, tender_ref=None, tender_url=None)

# sort by lead time (open forecasts last)
hits = [c for c in cases if c["status"] == "hit"]
opens = [c for c in cases if c["status"] == "open"]
rows = hits + [hospitals]
# order: named flagship cases, then the range a supplier can act on (90 days to 3 years), then longer, then shorter
PIN = ["noodi", "tampere-imaging", "oulu-h2go"]
def band(c):
    if c["id"] in PIN: return (0, PIN.index(c["id"]))
    if c["id"].startswith(("bioparts", "kajaani")): return (1, -c["days"])
    if 90 <= c["days"] <= 1095: return (2, -c["days"])
    return (3, -c["days"]) if c["days"] > 1095 else (4, -c["days"])
rows.sort(key=band)
opens.sort(key=lambda c: -c["days"])
rows += opens

# stats (individual hit cases; hospital block counted separately)
d_all = [c["days"] for c in hits]
fam = {f: sum(1 for c in hits if c["family"] == f) for f in ("money", "change", "expiry")}
countries = sorted({c["country"] for c in hits} | {"PL"})
stats = dict(cases=len(hits), countries=len(countries), country_list=countries, median_days=int(statistics.median(d_all)),
    min_days=min(d_all), max_days=max(d_all), by_family=fam, hospitals=len(items), hospital_median=hospitals["days"],
    open_forecasts=len(opens), median_incl_hospitals=int(statistics.median(d_all + hl)), cases_over_one_year=sum(1 for d in d_all if d >= 365),
    actionable=sum(1 for d in d_all if 90 <= d <= 1095), over_3y=sum(1 for d in d_all if d > 1095), under_90=sum(1 for d in d_all if d < 90))
# quote re-check of today (demos/proof_wall/linkcheck.py writes linkcheck.json): true / false / null per row
lc_path = OUT / "linkcheck.json"
lc = json.load(open(lc_path, encoding="utf-8")) if lc_path.exists() else {}
for c in rows:
    v = lc.get(c["id"])
    c["quote_found_today"] = v.get("found") if v and v.get("checked") == "2026-11-29" else None
    c["quote_check_note"] = (v or {}).get("note", "not checked")
with_quote = [c for c in rows if c.get("quote")]
stats["quote_check"] = dict(date="2026-11-29", ran=bool(lc), rows_with_quote=len(with_quote),
    checked=sum(1 for c in with_quote if c["quote_found_today"] is not None),
    found=sum(1 for c in with_quote if c["quote_found_today"] is True),
    not_found=sum(1 for c in with_quote if c["quote_found_today"] is False),
    not_checkable=sum(1 for c in with_quote if c["quote_found_today"] is None),
    browser=sum(1 for c in with_quote if lc.get(c["id"], {}).get("tier") == 3))
try: rev = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
except Exception: rev = "unknown"
data = dict(built="2026-11-29", revision=rev, stats=stats, rows=rows,
    sources=["sources/results/money_scored.json", "sources/results/visibility/scored.json", "sources/fi_lab/scored.json",
             "sources/fi_grants/bioparts_card.json", "sources/forward_money/results.json", "cases/noodi_summary.md",
             "NIGHT_RESULTS.md", "forecasts/money_finland/GRANTS.md", "sources/fi_grants/BIOPARTS.md"],
    duplicates_dropped=dups, warnings=warnings)
(OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
tpl = (OUT / "page.template.html").read_text(encoding="utf-8")
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
(OUT / "index.html").write_text(tpl.replace("/*DATA*/null", blob), encoding="utf-8")
print(json.dumps(stats, ensure_ascii=False)); print("dups dropped:", dups); print("warnings:", warnings)
