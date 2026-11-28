#!/usr/bin/env python3
"""Train/test split for eval_v3, fixed before any test-building outcome is read.

Rule: a buyer business ID (normalised 1234567-8) is TEST iff int(sha1(id).hexdigest(), 16) % 3 == 0 and the ID is not
forced-train (already studied in earlier work); otherwise TRAIN. A building unit is TEST iff its primary buyer is TEST
and none of its other IDs (owners, users) is forced-train. Units whose IDs straddle splits are logged in split.json.

  python eval_v3/split.py forced      # (re)build eval_v3/forced_train.json from the recorded cases
  python eval_v3/split.py units       # assign split to eval_v3/units.json, write eval_v3/split.json
"""
from __future__ import annotations
import glob, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)


def norm_id(s: str) -> str:
    d = re.sub(r"\D", "", str(s or ""))
    if len(d) == 7: d = "0" + d  # leading zero lost
    return f"{d[:7]}-{d[7]}" if len(d) == 8 else str(s or "").strip()


def is_test_id(bid: str) -> bool:
    return int(hashlib.sha1(norm_id(bid).encode()).hexdigest(), 16) % 3 == 0


def build_forced() -> dict:
    f: dict[str, dict] = {}

    def add(bid, name, why):
        if not bid: return
        bid = norm_id(bid); e = f.setdefault(bid, {"id": bid, "name": name, "why": []})
        if name and not e["name"]: e["name"] = name
        if why not in e["why"]: e["why"].append(why)

    for fn in sorted(glob.glob(f"{ROOT}/cases/heldout/raw/*.json") + glob.glob(f"{ROOT}/cases/heldout/r2/raw/*.json")):
        d = json.load(open(fn)); cid = os.path.basename(fn)[:-5]
        add(d["buyer_business_id"], d.get("buyer"), f"owner/buyer of held-out building {cid}")
    add("0244688-2", "Vanhan Vaasan sairaala (user, Senaatti building)", "user of held-out building t4_vanha_vaasan_sairaala (route_test/building_check.py USERS)")
    # framework_check.md buildings: Pori, Helsinki Kamppi, Tampere Lamminpaa, Oulu Tuira, Lempaala, Hamina, Kirkkonummi, Varha, Tampere virasto.
    # All but Helsinki Kamppi are held-out buildings above; Kamppi's buyer is Helsinki (resolved: 0201256-6, cases/live/kampin_thk.json).
    add("0201256-6", "Helsingin kaupunki", "framework_check.md building Helsinki Kampin terveys- ja hyvinvointikeskus; live case kampin_thk")
    for fn in sorted(glob.glob(f"{ROOT}/route_test/results_*.json")):
        for r in json.load(open(fn))["rows"]:
            add(r["buyer_id"], r["buyer"], f"buyer of route-test purchase ({os.path.basename(fn)[8:-5]}): {r['notice']}")
    for fn in sorted(glob.glob(f"{ROOT}/cases/live/*.json")):
        d = json.load(open(fn)); b = d["buyer"]
        add(b.get("business_id"), b.get("name"), f"live/replay project {os.path.basename(fn)} ({str(d['project'])[:50]})")
    for fn in sorted(glob.glob(f"{ROOT}/cases/live/routes/route_v2_*.json")):
        d = json.load(open(fn))
        add(d["business_id"], d["buyer"], f"route replay {os.path.basename(fn)}")
        for u in d.get("user_ids") or []: add(u, "", f"user id in {os.path.basename(fn)}")
    d = json.load(open(f"{ROOT}/cases/noodi_research_hub.json"))["project"]["buyer"]
    add(d["buyer_id"], d["name"], "cases/noodi_research_hub.json (Noodi, Tampere university campus)")
    # Ikaalinen school case has no business ID in the file; the live route replay (route_v2_ikaalinen_valkea_ruusu.json) carries 0203797-4.
    add("0203797-4", "Ikaalisten kaupunki", "cases/ikaalinen_school.json (Valkean ruusun koulu), ID from route_v2_ikaalinen_valkea_ruusu.json")
    add("0126541-4", "Järvenpään kaupunki", "Mankala school renovation project (Järvenpää), cases/live/routes/route_v2_jarvenpaa_mankala.json")
    out = {"n": len(f), "ids": sorted(f.values(), key=lambda e: e["id"])}
    json.dump(out, open(f"{HERE}/forced_train.json", "w"), ensure_ascii=False, indent=1)
    return out


def forced_ids() -> set[str]:
    return {e["id"] for e in json.load(open(f"{HERE}/forced_train.json"))["ids"]}


def buyer_split(bid: str, forced: set[str]) -> str:
    bid = norm_id(bid)
    return "train" if bid in forced or not is_test_id(bid) else "test"


def unit_split(u: dict, forced: set[str]) -> tuple[str, str, bool]:
    prim = norm_id(u["primary_buyer_id"]); others = [norm_id(i) for i in (u.get("owner_ids") or []) + (u.get("user_ids") or []) if norm_id(i) != prim]
    ps = buyer_split(prim, forced)
    if prim in forced: why = "primary buyer forced-train"
    elif ps == "train": why = "primary buyer hash%3 != 0"
    else: why = "primary buyer hash%3 == 0"
    straddle = False
    if ps == "test":
        bad = [o for o in others if o in forced]
        if bad: ps, why, straddle = "train", f"primary buyer test by hash, but other ID forced-train: {bad}", True
    if others:
        if any(buyer_split(o, forced) != buyer_split(prim, forced) for o in others) and not straddle:
            straddle = True
    return ps, why, straddle


def main() -> int:
    if sys.argv[1] == "forced":
        o = build_forced(); print("forced-train IDs:", o["n"]); return 0
    forced = forced_ids(); units = json.load(open(f"{HERE}/units.json"))
    res, strad = {}, []
    for u in units:
        s, why, st = unit_split(u, forced); u["split"], u["split_reason"] = s, why; res[u["unit_id"]] = {"split": s, "reason": why}
        if st: strad.append({"unit_id": u["unit_id"], "ids": [u["primary_buyer_id"]] + (u.get("owner_ids") or []) + (u.get("user_ids") or []), "assigned": s})
    json.dump(units, open(f"{HERE}/units.json", "w"), ensure_ascii=False, indent=1)
    json.dump({"rule": "test iff int(sha1(norm_id).hexdigest(),16)%3==0 and not forced-train; unit test iff primary buyer test and no other ID forced-train",
               "n_train": sum(v["split"] == "train" for v in res.values()), "n_test": sum(v["split"] == "test" for v in res.values()),
               "straddling_units": strad, "units": res}, open(f"{HERE}/split.json", "w"), ensure_ascii=False, indent=1)
    print({"train": sum(v["split"] == "train" for v in res.values()), "test": sum(v["split"] == "test" for v in res.values()), "straddle": len(strad)}); return 0


if __name__ == "__main__":
    sys.exit(main())
