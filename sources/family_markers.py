#!/usr/bin/env python3
"""Which of the four families shows up in each industry? Counted from fields the buyer fills in on the notice itself.

    python -m sources.family_markers --dataset <dir with notices.parquet>

Unit: one call for tenders published on TED (eForms) in Viran's dataset, first CPV code's division. Markers (each is a rule a
reader can check on the notice; a call can carry several; absence of a marker is not absence of the cause, so shares are floors):
  Money   eu-fund-lot = "eu-funds"                      (BT-60: the buyer says EU funds pay for it)
          ... and names the grant                       (BT-5010 financing identifier present)
  Expiry  recurrence-lot = true                         (BT-94: the buyer says this purchase will recur)
          framework agreement or DPS being set up       (BT-765 / BT-766: a club that is re-tendered when it ends)
  Intent  a prior-information notice of the same procedure published 30+ days before the call
  Change  no structured field exists; measured by the hand-read sample (sources/cause_sample.py)
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {"39": "Furniture", "38": "Lab equipment", "33": "Medical equipment", "34": "Vehicles", "30": "IT hardware",
         "48": "Software", "72": "IT services", "45": "Construction works", "32": "AV and telecom", "31": "Electrical equipment",
         "42": "Industrial machinery", "71": "Engineering services", "50": "Repair and maintenance", "90": "Waste and cleaning",
         "79": "Business services", "60": "Transport services", "85": "Health and social services", "09": "Fuel and energy"}


def main(dataset: str) -> None:
    import duckdb
    con = duckdb.connect()
    pins = dict(con.sql(f"""select tender_id::varchar, min(published_at) from '{dataset}/notices.parquet'
                            where notice_type = 'prior_info' group by 1""").fetchall())
    rows = con.sql(f"""select tender_id::varchar, min(published_at) pub, arg_min(cpv_codes[1], published_at), arg_min(raw, published_at)
                       from '{dataset}/notices.parquet' where source like 'ted%' and notice_type = 'competition' group by 1""").fetchall()
    c: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for tid, pub, cpv, raw in rows:
        div = (cpv or "")[:2]
        d = json.loads(raw)
        k = c[div]
        k["n"] += 1
        money = "eu-funds" in (d.get("eu-fund-lot") or [])
        named = money and any(len((f or "").strip()) >= 6 for f in (d.get("eu-funds-financing-id-lot") or []))
        recur = any(x is True or x == "true" for x in (d.get("recurrence-lot") or []))
        fa = any(str(x).startswith("fa-") for x in (d.get("framework-agreement-lot") or [])) or any(
            str(x).startswith("dps-") for x in (d.get("dps-usage-lot") or []))
        intent = tid in pins and (pub - pins[tid]).days >= 30
        k["money"] += money; k["money_named"] += named; k["recur"] += recur; k["club"] += fa
        k["expiry"] += (recur or fa); k["intent"] += intent; k["any"] += (money or recur or fa or intent)
    out = {"unit": "TED calls for tenders in Viran's dataset (first notice per procedure)", "divisions": {}}
    lines = ["| Industry (CPV division) | Calls | Money: EU funds | of which grant named | Expiry: recurring or club | Intent: plan notice 30+ days before | Any marker |",
             "|---|---|---|---|---|---|---|"]
    pct = lambda a, n: f"{a} ({100 * a / n:.0f}%)"
    for div, k in sorted(c.items(), key=lambda kv: -kv[1]["n"]):
        if k["n"] < 60 or div not in NAMES:
            continue
        n = k["n"]
        out["divisions"][div] = dict(k)
        lines.append(f"| {NAMES[div]} ({div}) | {n} | {pct(k['money'], n)} | {k['money_named']} | {pct(k['expiry'], n)} | {pct(k['intent'], n)} | {pct(k['any'], n)} |")
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "family_markers.json"), "w"), indent=1)
    open(os.path.join(HERE, "results", "family_markers.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--dataset") + 1])
