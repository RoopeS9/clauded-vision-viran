#!/usr/bin/env python3
"""ST01-style check for medical equipment (CPV 331*, excluding consumables 3314*): how often does a same-buyer
whole-building construction notice get followed by a medical-equipment call, and with what lag?

Strict buyer rule (the shared matcher is being fixed elsewhere): two notices share a buyer only if they carry the
same business ID, or the same FULL normalised buyer name. An id and a name that appear together on one notice are
treated as the same buyer (union-find), so one buyer seen through two portals is counted once.

Unit: the buyer's FIRST whole-building construction notice (CPV 4521*, 45453*, 45454*; competition or award; notices
that themselves carry a 331 code are dropped, so a combined notice cannot follow itself).
Follow-on: first competition notice with a 331* code (not 3314*, not itself a construction notice) published
1..H days later. Placebo: the same test looking BACKWARD, i.e. a 331 call by the same buyer in the H days before. A buyer
that simply buys medical equipment all the time shows up in the placebo as well as in the forward count.
Maturity: for horizon H a buyer counts only if its first construction notice is at least H before the end of the data.

Run from the dataset folder:  cd <dataset> && python3 <repo>/industries/medical_equipment_st01_check.py
"""
import re, sys, unicodedata
import duckdb, pandas as pd

DATA = "data/notices.parquet"
WB = ("4521", "45453", "45454")
HEALTH_RE = re.compile(r"hospital|sairaala|terveys|health|klinik|clinic|sykehus|sykehjem|sjukhus|vårdcentral|ospedal|hôpital|hopital|"
                       r"ziekenhuis|szpital|spital|krankenhaus|lääkäri|poliklin|centre hospitalier|\bchu\b|\bchr\b|salud|sanit|saude|saúde", re.I)


def norm(s):
    if not isinstance(s, str):
        return None
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split()) or None


def load():
    con = duckdb.connect()
    df = con.execute(f"""select notice_ref, notice_type, published_at, country, title, buyer_name, buyer_id, cpv_codes,
        list_transform(lots, lambda x: x.cpv_codes) as lotcpv from '{DATA}'""").df()
    def allc(r):
        s = set(r.cpv_codes) if hasattr(r.cpv_codes, "__iter__") else set()
        if hasattr(r.lotcpv, "__iter__"):
            for l in r.lotcpv:
                if hasattr(l, "__iter__"):
                    s |= set(l)
        return sorted(s)
    df["cpvs"] = df.apply(allc, axis=1)
    df["pub"] = pd.to_datetime(df.published_at, utc=True).dt.tz_localize(None)
    df["bid"] = df.buyer_id.map(lambda x: "id:" + x.strip().lower() if isinstance(x, str) and x.strip() else None)
    df["bnm"] = df.buyer_name.map(lambda x: "nm:" + norm(x) if norm(x) else None)
    return df


class UF:
    def __init__(self): self.p = {}
    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b): self.p[self.find(a)] = self.find(b)


def main():
    df = load()
    END = df.pub.max()
    has = lambda c, pre: any(x.startswith(pre) for x in c)
    is_cons = df.cpvs.map(lambda c: any(has(c, p) for p in WB)) & ~df.cpvs.map(lambda c: has(c, "331"))
    cons = df[is_cons & df.notice_type.isin(["competition", "award"])].copy()
    med = df[df.cpvs.map(lambda c: any(x.startswith("331") and not x.startswith("3314") for x in c))
             & (df.notice_type == "competition") & ~df.cpvs.map(lambda c: any(has(c, p) for p in WB))].copy()
    print(f"data end {END:%Y-%m-%d}; whole-building notices {len(cons)}; medical-equipment calls {len(med)} "
          f"(of which published before 2025: {(med.pub < '2025-01-01').sum()})")

    uf = UF()
    for _, r in pd.concat([cons, med]).iterrows():
        a = r.bid if isinstance(r.bid, str) else None
        b = r.bnm if isinstance(r.bnm, str) else None
        if a and b: uf.union(a, b)
        elif a: uf.find(a)
        elif b: uf.find(b)
    cluster = lambda r: uf.find(r.bid) if isinstance(r.bid, str) else (uf.find(r.bnm) if isinstance(r.bnm, str) else None)
    cons["bk"] = cons.apply(cluster, axis=1); med["bk"] = med.apply(cluster, axis=1)
    cons = cons[cons.bk.notna()].sort_values("pub"); med = med[med.bk.notna()]
    cons["health"] = cons.cpvs.map(lambda c: has(c, "452151")) | cons.title.fillna("").map(lambda t: bool(HEALTH_RE.search(t)))
    first = cons.groupby("bk").first().reset_index()
    medpub = med.groupby("bk").pub.apply(list).to_dict()

    def fwd(r, H):
        d = [(p - r.pub).days for p in medpub.get(r.bk, []) if 0 < (p - r.pub).days <= H]
        return min(d) if d else None
    def back(r, H):
        d = [(r.pub - p).days for p in medpub.get(r.bk, []) if 0 < (r.pub - p).days <= H]
        return min(d) if d else None

    M = 30.4375
    print("\nfirst whole-building notice per buyer; maturity enforced per horizon")
    for label, sub in (("all buildings   ", first), ("health buildings", first[first.health])):
        for m in (12, 24, 36):
            H = m * M
            s = sub[sub.pub <= END - pd.Timedelta(days=H)]
            a = s.apply(lambda r: fwd(r, H), axis=1); b = s.apply(lambda r: back(r, H), axis=1)
            lag = a.dropna() / M
            q = f" lag median {lag.median():.1f} mo, IQR {lag.quantile(.25):.1f}-{lag.quantile(.75):.1f}" if len(lag) else ""
            print(f"  {label} {m:>2} mo: n={len(s):>3}  followed={a.notna().sum():>2} ({a.notna().mean():.0%})  "
                  f"placebo (same buyer, call in the {m} months BEFORE)={b.notna().sum()} ({b.notna().mean():.0%}){q}")
    print("\nall first notices, no maturity filter (right-censored: lags are biased short, rates are floors)")
    for label, sub in (("all buildings   ", first), ("health buildings", first[first.health])):
        H = 36 * M
        a = sub.apply(lambda r: fwd(r, H), axis=1); b = sub.apply(lambda r: back(r, H), axis=1); lag = a.dropna() / M
        print(f"  {label}: n={len(sub)} followed within 36 mo={a.notna().sum()} ({a.notna().mean():.0%}) "
              f"placebo={b.notna().sum()} ({b.notna().mean():.0%}); lag median {lag.median():.1f} mo, "
              f"IQR {lag.quantile(.25):.1f}-{lag.quantile(.75):.1f}, range {lag.min():.1f}-{lag.max():.1f}")
    h = first[first.health].copy(); h["lag_mo"] = h.apply(lambda r: fwd(r, 36 * M), axis=1) / M
    print("\ncountries of health first notices:", h.country.value_counts().head(6).to_dict())
    print("followed health cases (country, published, buyer, lag months):")
    for _, r in h[h.lag_mo.notna()].sort_values("pub").iterrows():
        print(f"  {r.country} {r.pub:%Y-%m-%d} {str(r.buyer_name)[:45]:<45} {r.lag_mo:5.1f}")


if __name__ == "__main__":
    sys.exit(main())
