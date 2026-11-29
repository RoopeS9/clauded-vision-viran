"""Render cases/shopping_list_cases.md from cases/shopping_list_cases.json (rows hand-read on 29 Nov; see the md header)."""
import collections, datetime as dt, json, os, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "shopping_list_cases.json"))); rows = d["rows"]
fm = lambda s: dt.date.fromisoformat(s).strftime("%b %Y")
by = collections.defaultdict(list)
for r in rows:
    by[r["group"]].append(r)
L = ["# What a new building buys, in its own name (worked cases)", "",
     "**Worked cases (development); every row hand-read; most buildings publish no named goods call.** No rate is claimed and nothing is frozen.",
     "Rows: (1) the census of all 37 goods calls that the shopping-list run matched to a building by name (`eval_v3/shopping_list.md`): 32 confirmed, "
     "5 rejected (" + "; ".join(d["rejected_in_census"].values()) + "); (2) the Finnish hospital cases (`cases/hospital_equipment_cases.json`), "
     "kept only where the call's title names the building and it falls 36 months before to 12 months after opening (first equipping, not later "
     "replacements); duplicates removed. Data: `cases/shopping_list_cases.json`.", "",
     f"{len(rows)} calls for {len({r['building'] for r in rows})} buildings.", "",
     "| Product group | Buildings | Calls | When, relative to opening (+ = before) |", "|---|---|---|---|"]
for g, rs in sorted(by.items(), key=lambda x: -len(x[1])):
    ms = sorted(r["months_before_opening"] for r in rs if r["months_before_opening"] is not None)
    when = (f"median {statistics.median(ms):.1f} months before (middle half {ms[len(ms)//4]:.1f} .. {ms[(3*len(ms))//4]:.1f})" if len(ms) >= 5
            else "; ".join(f"{fm(r['date'])} ({r['months_before_opening']:+.0f} mo)" for r in rs if r["months_before_opening"] is not None))
    L.append(f"| {g} | {len({r['building'] for r in rs})} | {len(rs)} | {when} |")
def timeline(prefix, title):
    rs = sorted([r for r in rows if r["building"].lower().startswith(prefix)], key=lambda r: r["date"])
    if not rs:
        return []
    items = "; ".join(f"{fm(r['date'])} {r['title'][:55].rstrip()}" for r in rs[:9])
    return [f"### {title}", f"- **Saw → happened:** {items}{' …' if len(rs) > 9 else ''}.",
            f"- **Opened:** {fm(rs[0]['opened'])} ({rs[0]['opened_basis']}). {len(rs)} named calls.", ""]
L += ["", "## Four buildings, step by step", ""]
for p, t in (("piispanm", "Piispanmäki school and daycare, Kokkola"), ("ähtärin", "Ähtäri campus (Sedu)"),
             ("hus silt", "Siltasairaala, HUS, Helsinki"), ("sairaala nova", "Sairaala Nova, Jyväskylä")):
    L += timeline(p, t)
L += ["Reading: a new building's purchases name it across product groups (furniture, kitchen, AV and telecom, sports, music, teaching "
      "supplies, lab, medical), mostly in the year before it opens. This is the basis for \"which kind of supplier\" today: these cases and the "
      "playbook map (`industries/*.yaml`), not a tested rate."]
open(os.path.join(HERE, "shopping_list_cases.md"), "w").write("\n".join(L) + "\n")
