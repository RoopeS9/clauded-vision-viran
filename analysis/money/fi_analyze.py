"""Item 2c: yearly count and stated value of Finnish fit-out tenders (Hilma), 2024 and 2025, by main-CPV group,
plus the share tied to a building project. Input: scratchpad/fi_fitout_raw.json (fi_pull.py), fi_construction_raw.json (fi_construction_pull.py).
Rules (all printed in money_line.md):
  call  = mainType ContractNotices, not cancelled, not corrigendum, not plan; one per contractFolderId (earliest)
  award = mainType ContractAwardNotices, not cancelled; one per contractFolderId (latest)
  group = first (main) CPV code's first 2 digits, except '39 furniture' = any CPV 391* in the list, or main CPV 39* with a furniture word in the title (as buying_route.is_product); other main-39 = 'cleaning etc.'
  value = call: estimatedValue, else overallMaximumFrameworkContractsAmount (flagged ceiling); award: noticeResultTotalAmount
  ceiling = notice includes framework agreement or DPS -> value is a ceiling/estimate, not a contract value
  outlier = stated value > EUR 50M (a Finnish single fit-out contract that size is a typo/umbrella) or value <= 0 -> dropped from sums, counted separately
"""
import json, re, collections, datetime as dt, statistics
from hilma import SCR
OUT = {}
rows = json.load(open(SCR + "fi_fitout_raw.json"))
FURN = re.compile(r"kaluste|kalustu|huonekalu|irtokalust|möbler|möbel|furniture|sisustu|tuoli|pöyt", re.I)
def grp(r):
    c = (r["cpvCodes"] or "").split()
    if not c: return None
    title = (r.get("titleFi") or "") + " " + (r.get("titleEn") or "")
    if any(x.startswith("391") for x in c) or (c[0].startswith("39") and FURN.search(title)): return "39 furniture"
    if c[0].startswith("39"): return "39 other (cleaning etc.)"
    return c[0][:2]
def year(r): return r["datePublished"][:4]
sel = [r for r in rows if r["mainType"] in ("ContractNotices", "ContractAwardNotices") and not r.get("isCancelled") and not r.get("isCorrigendum")]
by_folder = collections.defaultdict(list)
for r in sel: by_folder[(r["mainType"], r["contractFolderId"] or r["id"])].append(r)
uniq = []
for (mt, f), rs in by_folder.items():
    rs.sort(key=lambda r: r["datePublished"])
    uniq.append(rs[0] if mt == "ContractNotices" else rs[-1])
LIM = 50_000_000
def val(r):
    if r["mainType"] == "ContractAwardNotices":
        return r.get("noticeResultTotalAmount")
    return r.get("estimatedValue") or r.get("overallMaximumFrameworkContractsAmount")
def ceiling(r): return bool(r.get("includesFrameworkAgreement") or r.get("includesDynamicPurcharingSystem") or r.get("overallMaximumFrameworkContractsAmount"))
# --- building link ---
BUILD_STRICT = re.compile(r"koulu|päiväkod|sairaala|terveysasema|hyvinvointikeskus|kirjasto|uudisrakennu|peruskorja|saneera|laajennu|kampus|hoivakoti|asuntola|"
                          r"monitoimitalo|koulukeskus|lukio|oppilaitos|varuskunta|paloasema|uima|urheilu|kulttuuri|talo\b|talon|taloon|rakennuks|"
                          r"school|hospital|building|campus|library|daycare|skola|sjukhus|byggnad|dagis", re.I)
PROJ = re.compile(r"uudisrakennu|ensikalust|ensikertais|peruskorja|saneera|laajennu|väistötila|uusi |uuden |uuteen |uudet |new |nybygg|kampus|valmistu", re.I)
def named(r):
    t = r.get("titleFi") or r.get("titleEn") or ""
    t2 = re.sub(r"toimitilakaluste\w*|päiväkoti- ja koulukaluste\w*|koulu- ja toimistotarvik\w*|[\w-]*tarvikkeet", "", t, flags=re.I)
    return bool(BUILD_STRICT.search(t2))
def projword(r): return bool(PROJ.search(r.get("titleFi") or r.get("titleEn") or ""))
try:
    con = json.load(open(SCR + "fi_construction_raw.json"))
except FileNotFoundError:
    con = []
con_by_buyer = collections.defaultdict(list)
for c in con:
    if c.get("organisationNationalRegistrationNumber") and not c.get("isCancelled") and not c.get("isPlan"):
        con_by_buyer[c["organisationNationalRegistrationNumber"]].append(c["datePublished"][:10])
for v in con_by_buyer.values(): v.sort()
BUILD_CON = re.compile(r"koulu|päiväkod|sairaala|terveysasema|hyvinvointikeskus|kirjasto|uudisrakennu|peruskorja|saneera|laajennu|kampus|hoivakoti|asuntola|toimitila|monitoimitalo|lukio|oppilaitos|paloasema|uimahalli|urheilu|kulttuuri|hall[ii]n?\b|talo\b|rakennuks|school|hospital|campus|skola|sjukhus", re.I)
con_b = collections.defaultdict(list)
for c in con:
    if c.get("organisationNationalRegistrationNumber") and not c.get("isCancelled") and not c.get("isPlan") and BUILD_CON.search(c.get("titleFi") or ""):
        con_b[c["organisationNationalRegistrationNumber"]].append(c["datePublished"][:10])
def had_con(r, months=36):
    ds = con_by_buyer.get(r.get("organisationNationalRegistrationNumber"), [])
    d = r["datePublished"][:10]
    lo = (dt.date.fromisoformat(d) - dt.timedelta(days=int(months * 30.44))).isoformat()
    return any(lo <= x < d for x in ds)
def had_bcon(r, months=36):
    ds = con_b.get(r.get("organisationNationalRegistrationNumber"), []); d = r["datePublished"][:10]
    lo = (dt.date.fromisoformat(d) - dt.timedelta(days=int(months * 30.44))).isoformat()
    return any(lo <= x < d for x in ds)
def pct(a, b): return f"{100*a/b:.0f}%" if b else "n/a"
tab = []
for kind, mt in (("call", "ContractNotices"), ("award", "ContractAwardNotices")):
    for y in ("2024", "2025"):
        for g in ["39 furniture", "39 other (cleaning etc.)", "30", "32", "38", "33", "44", "37"]:
            rs = [r for r in uniq if r["mainType"] == mt and year(r) == y and grp(r) == g]
            v_all = [(r, val(r)) for r in rs if val(r)]
            outl = [(r, v) for r, v in v_all if v > LIM or v <= 0]
            ok = [(r, v) for r, v in v_all if 0 < v <= LIM]
            contract = [(r, v) for r, v in ok if not ceiling(r)]
            ceil = [(r, v) for r, v in ok if ceiling(r)]
            tab.append({"kind": kind, "year": y, "group": g, "n": len(rs), "n_with_value": len(v_all), "n_outliers": len(outl),
                        "eur_contract": sum(v for _, v in contract), "n_contract": len(contract),
                        "eur_ceiling": sum(v for _, v in ceil), "n_ceiling": len(ceil),
                        "named_building_n": sum(named(r) for r in rs), "prior_con_n": sum(had_con(r) for r in rs) if con else None,
                        "named_or_prior_n": sum(named(r) or had_con(r) for r in rs) if con else None,
                        "bcon_n": sum(had_bcon(r) for r in rs), "proj_n": sum(projword(r) for r in rs), "named_or_bcon_n": sum(named(r) or had_bcon(r) for r in rs),
                        "named_or_bcon_eur": sum(v for r, v in contract + ceil if named(r) or had_bcon(r)), "all_eur": sum(v for r, v in contract + ceil),
                        "named_eur": sum(v for r, v in contract if named(r)),
                        "named_or_prior_eur": sum(v for r, v in contract if named(r) or (con and had_con(r)))})
outliers = [{"id": r["id"], "date": r["datePublished"][:10], "type": r["mainType"], "buyer": r["organisationNameFi"], "title": (r["titleFi"] or "")[:80],
             "value": val(r), "framework": ceiling(r)} for r in uniq if val(r) and (val(r) > LIM or val(r) <= 0) and grp(r) in ("39 furniture", "39 other (cleaning etc.)", "30", "32", "38", "33", "44", "37")]
json.dump({"table": tab, "outliers": outliers, "construction_notices": len(con), "uniq": len(uniq)}, open("fi_fitout_summary.json", "w"), indent=1, ensure_ascii=False)
print("uniq notices", len(uniq), "construction notices", len(con))
import random
random.seed(1)
fn = [r for r in uniq if grp(r) == "39 furniture" and named(r)]
print("SAMPLE named furniture titles:"); [print("  ", (r.get("titleFi") or r.get("titleEn"))[:100]) for r in random.sample(fn, min(25, len(fn)))]
fx = [r for r in uniq if grp(r) == "39 furniture" and not named(r) and had_bcon(r)]
print("SAMPLE building-con-link only (not named):"); [print("  ", r["organisationNameFi"][:30], "|", (r.get("titleFi") or r.get("titleEn"))[:80]) for r in random.sample(fx, min(15, len(fx)))]
print(f'{"kind":6}{"yr":5}{"group":26}{"n":>6}{"w/val":>6}{"outl":>5}{"EUR contract":>15}{"EUR ceiling":>15}{"named%":>8}{"prior36%":>9}{"either%":>8}{"bcon%":>8}{"nm|bc%":>8}{"proj%":>7}')
for t in tab:
    print(f'{t["kind"]:6}{t["year"]:5}{t["group"]:26}{t["n"]:6}{t["n_with_value"]:6}{t["n_outliers"]:5}{t["eur_contract"]:15,.0f}{t["eur_ceiling"]:15,.0f}{pct(t["named_building_n"],t["n"]):>8}{pct(t["prior_con_n"],t["n"]) if con else "-":>9}{pct(t["named_or_prior_n"],t["n"]) if con else "-":>8}{pct(t["bcon_n"],t["n"]):>8}{pct(t["named_or_bcon_n"],t["n"]):>8}{pct(t["proj_n"],t["n"]):>7}')
print("outliers:"); [print(o) for o in sorted(outliers, key=lambda o: -(o["value"] or 0))[:12]]
