"""Same-day 'not out yet' check for the Polish money forecasts: per hospital, TED calls since its list date (by buyer name),
those mentioning KPOD.07.02, and the cached 29 Nov programme calls (sources/forward_money/ted_calls.json) by buyer name."""
import datetime as dt, json, os, re, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
HOSP = [  # row Lp in its list, alternative buyer-name word sets (TED matches whole words: use the inflected forms), short name
    ("OK I", 46, [["Bonifraterskie"], ["Bonifraterskim"], ["BONIFRATERSKIE"]], "Bonifraterskie Centrum Medyczne"),
    ("OK I", 58, [["Wrocławiu", "Wewnętrznych"], ["Wrocławiu", "MSWiA"]], "SP ZOZ MSWiA we Wrocławiu"),
    ("OK I", 108, [["Gajda"], ["GAJDA-MED"], ["Pułtusku"]], "Szpital Powiatowy Gajda-Med (Pułtusk)"),
    ("OK I", 126, [["Brzeskie"], ["Brzegu", "Centrum"]], "Brzeskie Centrum Medyczne (Brzeg)"),
    ("OK I", 127, [["Płońsku"]], "SP ZZOZ w Płońsku"),
    ("OK I", 192, [["Rypin"], ["Rypinie"]], "SP ZOZ w Rypinie"),
    ("OK II", 46, [["Rzeszowie", "Wewnętrznych"], ["Rzeszowie", "MSWiA"]], "SP ZOZ MSWiA w Rzeszowie"),
    ("OK II", 89, [["Bielsku-Białej", "Wojewódzki"], ["Bielsku-Białej", "Szpital"]], "Szpital Wojewódzki w Bielsku-Białej"),
    ("OK II", 94, [["5", "Wojskowy", "Szpital"]], "5 Wojskowy Szpital Kliniczny z Polikliniką (Kraków)"),
    ("OK III", 23, [["Gorzowie", "Wielospecjalistyczny"], ["Gorzowie", "Szpital"]], "Wielospecjalistyczny Szpital Wojewódzki w Gorzowie Wlkp."),
    ("OK III", 24, [["Mazowiecki", "Specjalistyczny"]], "Mazowiecki Szpital Specjalistyczny (Radom)"),
]


def ted(q):
    body = {"query": q, "fields": ["publication-number", "publication-date", "notice-title", "buyer-name", "notice-type"], "limit": 50}
    for i in range(4):
        try:
            req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=json.dumps(body).encode(), method="POST",
                                         headers={"Content-Type": "application/json"})
            return json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
        except Exception as e:  # noqa: BLE001
            err = str(e); time.sleep(3 * (i + 1))
    return {"error": err}


def main():
    rows = json.load(open(os.path.join(HERE, "new_funded_rows.json")))
    cached = json.load(open(os.path.join(ROOT, "sources", "forward_money", "ted_calls.json")))
    out = []
    for lvl, lp, alts, short in HOSP:
        r = next(x for x in rows if x["level"] == lvl and x["row"].startswith(f"{lp} "))
        since = r["list_date"].replace("-", "")
        def hits(d):
            return [{"pub": n.get("publication-number"), "date": (n.get("publication-date") or "")[:10],
                     "buyer": json.dumps(n.get("buyer-name"), ensure_ascii=False)[:120],
                     "title": json.dumps(n.get("notice-title"), ensure_ascii=False)[:160]} for n in d.get("notices") or []]
        rec = {"level": lvl, "lp": lp, "hospital": short, "list_date": r["list_date"], "row": r["row"],
               "checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "queries": []}
        prog, med, ever = {}, {}, 0
        for words in alts:
            name_q = " AND ".join(f'buyer-name ~ "{w}"' for w in words)
            for kind, q in (("programme", f'{name_q} AND FT ~ ("KPOD.07.02") AND publication-date >= {since}'),
                            ("medical", f'{name_q} AND classification-cpv IN (33000000) AND publication-date >= {since}'),
                            ("ever", f'{name_q}')):
                d = ted(q)
                rec["queries"].append({"kind": kind, "query": q, "n": d.get("totalNoticeCount"), "error": d.get("error")})
                if kind == "programme":
                    prog.update({h["pub"]: h for h in hits(d)})
                elif kind == "medical":
                    med.update({h["pub"]: h for h in hits(d)})
                else:
                    ever = max(ever, d.get("totalNoticeCount") or 0)
        c = [x for x in cached if any(all(w.lower() in (x.get("buyer") or "").lower() for w in ws) for ws in alts) and x["date"] >= r["list_date"]]
        rec.update({"ted_programme_hits": list(prog.values())[:10], "ted_programme_n": len(prog), "ted_medical_n": len(med),
                    "ted_medical_hits": list(med.values())[:10], "buyer_ever_on_ted": ever,
                    "cached_programme_calls": [{"pub": x["pub"], "date": x["date"], "title": x["title"][:120]} for x in c],
                    "already_published": bool(prog or c)})
        out.append(rec)
        a = {"totalNoticeCount": len(prog)}; b = {"totalNoticeCount": len(med)}
        print(f"{lvl:6s} {lp:4d} {short[:40]:40s} list {r['list_date']} KPOD-calls {a.get('totalNoticeCount')} med-calls {b.get('totalNoticeCount')} cached {len(c)} ever {out[-1]['buyer_ever_on_ted']} -> already={out[-1]['already_published']}", flush=True)
    json.dump(out, open(os.path.join(HERE, f"check_{dt.date.today()}.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
