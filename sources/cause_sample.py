#!/usr/bin/env python3
"""Why was this bought? A hand-read sample that tests the four-family framework on real tenders.

    python -m sources.cause_sample packets --dataset <dir> --out <dir>    # 30 random calls per division, text packets for readers
    python -m sources.cause_sample score   --packets <dir>                # check every quote word for word, tabulate families

Sampling rule (fixed before any reading): calls for tenders (notice_type = competition) that have at least one document with
text, first CPV code in the division, random.Random(29).sample of 30 tender_ids per division, divisions 39 furniture,
38 lab equipment, 33 medical equipment, 34 vehicles (34 has no playbook: it is the "new context" check).
A reader labels the stated cause of each purchase as money / change / expiry / intent, or replacement (an old asset is worn
out or obsolete: kept apart on purpose, to see whether the four families miss it), other, or none_stated, and must quote
the sentence that states it. A label counts only if its quote is found word for word in the packet; otherwise it is none_stated.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIVS = {"39": "furniture", "38": "lab_equipment", "33": "medical_equipment", "34": "vehicles"}
FAMILIES = ["money", "change", "expiry", "intent", "replacement", "other", "none_stated"]
CUES = re.compile(r"(?i)(eu[- ]fund|erdf|efre|feder|eakr|fesr|rrf|grant|subsid|rahoit|förder|finanzi|financ|dotac|projekt|project|"
                  r"new build|neubau|uudisrak|nybygg|nouveau b|renov|sanier|peruskorj|extension|erweiter|laajenn|relocat|umzug|muutt|"
                  r"expire|current contract|existing contract|nykyinen sopimus|sopimuskau|vertrag endet|läuft aus|replac|korva|ersatz|"
                  r"end of life|procurement plan|hankintasuunnitel|market consultation|markkinakartoitus|prior information)")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def packets(dataset: str, out: str) -> None:
    import duckdb
    con = duckdb.connect()
    os.makedirs(out, exist_ok=True)
    for div, name in DIVS.items():
        ids = [r[0] for r in con.sql(f"""
            select distinct n.tender_id::varchar from '{dataset}/notices.parquet' n
            where n.notice_type = 'competition' and n.cpv_codes[1][1:2] = '{div}'
              and exists (select 1 from '{dataset}/documents.parquet' d where d.tender_id = n.tender_id and length(d.text) > 500)
            order by 1""").fetchall()]
        pick = random.Random(29).sample(ids, min(30, len(ids)))
        items = []
        for tid in pick:
            n = con.sql(f"""select notice_ref, published_at, country, title, description, buyer_name, cpv_codes[1], url, lots, ted_fields
                            from '{dataset}/notices.parquet' where tender_id = '{tid}' and notice_type = 'competition'
                            order by published_at limit 1""").fetchall()[0]
            docs = con.sql(f"""select filename, text from '{dataset}/documents.parquet' where tender_id = '{tid}' and length(text) > 500
                               order by length(text) desc limit 6""").fetchall()
            lots = "; ".join(norm((l.get("title") or "") + " " + (l.get("description") or ""))[:300] for l in (n[8] or [])[:4])
            text = f"TITLE: {norm(n[3])}\nDESCRIPTION: {norm(n[4])[:1500]}\nLOTS: {lots}\n"
            for fn, t in docs[:3]:
                t = norm(t)
                text += f"\nDOCUMENT {fn} (start): {t[:1200]}\n"
                seen = 0
                for m in CUES.finditer(t[1200:]):
                    if seen >= 5:
                        break
                    a = 1200 + m.start()
                    text += f"...{t[max(0, a - 250):a + 350]}...\n"
                    seen += 1
            items.append({"tender_id": tid, "notice_ref": n[0], "published": str(n[1])[:10], "country": n[2], "buyer": n[5],
                          "cpv": n[6], "url": n[7], "ted_fields": n[9], "text": text[:9000]})
        json.dump(items, open(os.path.join(out, f"{div}_{name}.json"), "w"), ensure_ascii=False, indent=1)
        print(div, name, "pool", len(ids), "sampled", len(items), "chars", sum(len(i["text"]) for i in items))


def score(packet_dir: str) -> None:
    rows = []
    for div, name in DIVS.items():
        items = {i["tender_id"]: i for i in json.load(open(os.path.join(packet_dir, f"{div}_{name}.json")))}
        lab_path = os.path.join(HERE, "results", "cause_sample", f"{div}_{name}.labels.json")
        if not os.path.exists(lab_path):
            continue
        for lab in json.load(open(lab_path)):
            it = items.get(lab["tender_id"])
            if not it:
                continue
            fams = [f for f in lab.get("families", []) if f in FAMILIES]
            q = norm(lab.get("quote", ""))
            ok = bool(q) and q.lower() in norm(it["text"]).lower()
            if not ok or not fams:
                fams_ok = ["none_stated"]
            else:
                fams_ok = fams
            rows.append({"division": div, "industry": name, "tender_id": lab["tender_id"], "notice_ref": it["notice_ref"],
                         "country": it["country"], "labelled": fams, "counted": fams_ok, "quote_verified": ok, "quote": q[:300],
                         "cause": lab.get("cause", "")[:200]})
    json.dump(rows, open(os.path.join(HERE, "results", "cause_sample", "scored.json"), "w"), ensure_ascii=False, indent=1)
    print("| Industry | n | Money | Change | Expiry | Intent | Replacement | Other | None stated | quotes verified |\n|---|---|---|---|---|---|---|---|---|---|")
    for div, name in DIVS.items():
        r = [x for x in rows if x["division"] == div]
        if not r:
            continue
        c = collections.Counter(f for x in r for f in set(x["counted"]))
        stated = [x for x in r if x["labelled"] and x["labelled"] != ["none_stated"]]
        print(f"| {name} ({div}) | {len(r)} | {c['money']} | {c['change']} | {c['expiry']} | {c['intent']} | {c['replacement']} | {c['other']} | {c['none_stated']} | "
              f"{sum(x['quote_verified'] for x in stated)}/{len(stated)} |")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "packets":
        packets(a[a.index("--dataset") + 1], a[a.index("--out") + 1])
    elif a and a[0] == "score":
        score(a[a.index("--packets") + 1])
