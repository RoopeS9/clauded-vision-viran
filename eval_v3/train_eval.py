#!/usr/bin/env python3
"""Train evaluation of the route predictors (eval_v3/PROTOCOL.md, Metrics 1, 2, 5, 6) on TRAIN units with a truth label.

  python eval_v3/train_eval.py [--ids-plus] [--order inside,own_system,...] [--past-mode any|last] [--out PATH] [--md]

Units: eval_v3/units.json, split == "train" ONLY (a unit with any other split is never run). Truth: every file in
eval_v3/truth/train/ that exists when this runs: known_<slug>.json (earlier work), r0_<slug>.json (supersedes known_ for the same
building), rt_<unit_id>.json (new research on population units; supersedes both). A held-out truth slug maps to the unit
heldout_<tN>_<slug>. Truth buildings that are not in units.json (Kamppi, Noodi, Ikaalinen: forced-train case files) use the
FALLBACK units below (same format, completion from the case file).

For every unit: v3 (rules.predict_v3), v2 (pipeline.predict_route) and always-OPEN, as of the unit's prediction_date
(completion - 12 months), with the truth purchase's own procedures / notices excluded (outcome_exclusions).
--ids-plus adds the owner/user IDs verified in truth/train/r0_log.md (sensitivity run, not the main score).
"""
from __future__ import annotations

import argparse
import calendar
import collections
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, os.path.join(ROOT, "route_test")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from eval_v3 import rules as R  # noqa: E402

ROUTES = ["OPEN", "DPS", "FRAMEWORK_CALL_OFF", "INSIDE_CONSTRUCTION_CONTRACT", "LEASE_OR_LIFECYCLE"]
NOT_SCORED = {"UNKNOWN", "NOT_YET"}

# forced-train buildings with a truth file but no unit in units.json (case files): same unit format
FALLBACK = {
    "helsinki_kamppi_thk": {"name": "Kampin terveys- ja hyvinvointikeskus", "building_type": "hospital_health", "owner_ids": ["0201256-6"],
                            "user_ids": [], "buyer_names": ["Helsingin kaupunki"], "aliases": ["kampin terveys", "kampin hyvinvointi"],
                            "completion": "2026-09-15", "basis": "cases/live/kampin_thk.json: building completed 2026-09-15"},
    "noodi_research_hub": {"name": "Noodi (Research Hub), Hervanta", "building_type": "school", "owner_ids": ["2844561-8"], "user_ids": [],
                           "buyer_names": ["Tampereen korkeakoulusäätiö sr"], "aliases": ["noodi", "research hub"],
                           "completion": "2026-08-31", "basis": "cases/noodi_research_hub.json expected_completion"},
    "ikaalinen_valkean_ruusun": {"name": "Valkean ruusun koulun laajennus", "building_type": "school", "owner_ids": ["0203797-4"], "user_ids": [],
                                 "buyer_names": ["Ikaalisten kaupunki"], "aliases": ["valkean ruusun"],
                                 "completion": "2026-11-30", "basis": "cases/ikaalinen_school.json expected_completion"},
}
# construction notices of the fallback units (CPV 45 notices by the owner naming the building; found 2026-11-29 on train)
FALLBACK_CONSTRUCTION = {
    "ikaalinen_valkean_ruusun": [{"id": "EF-23379", "date": "2025-04-16", "title": "Valkean ruusun koulun laajennus kvr-urakkana"},
                                 {"id": "EF-29350", "date": "2025-09-06", "title": "Valkean ruusun koulun laajennus kvr-urakkana"}],
}
# owner/user IDs verified in truth/train/r0_log.md and the case notes (sensitivity run --ids-plus only)
IDS_PLUS = {
    "heldout_t4_karhula_paloasema": ["3144631-2"],          # Kymen Tuki, builder/owner (r0_log)
    "heldout_t2_liminga_koulukoti": ["1503388-4"],          # Senaatti-kiinteistöt, developer (case other_parties)
    "heldout_t1_ylojarvi_valo": ["2605630-1", "2863261-6", "0211675-2"],  # Tredu-Kiinteistöt, Tampereen Tilapalvelut, Tampere/Tredu (r0_log)
    "heldout_t1_tampere_lamminpaa": ["2863261-6"],          # Tampereen Tilapalvelut, developer
    "heldout_t2_tampere_virastotalo": ["2863261-6"],
    "heldout_t4_ahtari_kampus": ["0184622-7"],              # Ähtärin kaupunki (the lukio part)
    "noodi_research_hub": ["2268637-3"],                    # Suomen Yliopistokiinteistöt (owner)
}


# hand-checked building names of the held-out train units, used only to find their construction notices (enrich_construction):
# units.json lists few construction notices for the held-out cases, while population units come with theirs.
HELDOUT_ALIASES = {
    "ahtari_kampus": ["ähtärin kampus"], "astra_abo": ["astra"], "hamina_neuvotonkoulu": ["neuvottoman koulu"],
    "janakkala_tervakoski": ["tervakosken koulu"], "karhula_paloasema": ["karhulan paloasem"], "kirkkonummi_gesterby": ["gesterbyn koulukesk"],
    "kokkola_piispanmaki": ["piispanmäen monitoimitalo", "piispanmäen koulu"], "kouvola_inkeroinen": ["inkeroisten monitoimitalo", "inkeroisten yhtenäiskoulu"],
    "lappeenranta_paakirjasto": ["pääkirjasto"], "lempaala_saaksjarvi": ["sääksjärven koulukesk", "sääksjärven koulun", "sääskjärven koulun"],
    "lieto_keskuskoulu": ["liedon keskuskoulu"], "liminga_koulukoti": ["limingan koulu"], "loviisa_pelastusasema": ["loviisan pelastusasema"],
    "nurmijarvi_lepsama": ["lepsämän koulu", "lepsämän päiväko"], "oulu_saari": ["pääkirjasto"], "oulu_tuira": ["tuiran monitoimitalo"],
    "oys_f": ["f-rakennu"], "pori_itaporin_paivakoti": ["itä-porin päiväko"], "rovaniemi_vaaranlampi": ["vaaranlammen monitoimitalo"],
    "siilinjarvi_ahmo": ["ahmon koulukesk"], "tampere_lamminpaa": ["lamminpään koulu 2", "lamminpään koulu, 2"],
    "tampere_virastotalo": ["virastotalo"], "toholampi_paloasema": ["toholammin paloasem"], "turku_paihde": ["päihdehuollon monipalvelukeskus"],
    "tuusula_riihikallio": ["riihikallion monitoimikampu", "riihikallion kampu"], "uusikaupunki_kirjasto": ["pääkirjasto"],
    "vanha_vaasan_sairaala": ["vanhan vaasan sairaalan uudisrakennus"], "ylojarvi_kuru": ["kurun yhtenäiskoulu"],
    "ylojarvi_valo": ["koulutuskeskus valo"],
}
CONS_EXCL = re.compile(r"purku|väistö|siirtokelpo|ikkuna|valaistus|piha|kenttä|katu|tie\b|liittymä|kaava-alue|energiansäästö|lämmitys", re.I)


def enrich_construction(u: dict, ids_extra=()) -> None:
    """Add the held-out unit's CPV 45 construction notices that name the building (HELDOUT_ALIASES) by any of its IDs, published
    by the completion date; excludes demolition, temporary premises and outdoor/trade side works. Population units are left as is."""
    m = re.match(r"^heldout_t\d_(.+)$", u["unit_id"])
    al = HELDOUT_ALIASES.get(m.group(1)) if m else None
    if not al:
        return
    have = {c["id"] for c in u.get("construction_notices") or []}
    end = u["completion"]["date"]
    for bid in list(dict.fromkeys(list(u.get("owner_ids") or []) + list(u.get("user_ids") or []) + list(ids_extra))):
        for skip in (0, 100, 200, 300):
            v = R.br.search({"search": "45*", "searchFields": "cpvCodes", "queryType": "full", "select": R.P.SEL, "orderby": "datePublished desc",
                             "filter": f"organisationNationalRegistrationNumber eq '{bid}' and datePublished le {end}T23:59:59Z", "top": 100, "skip": skip})
            for n in v:
                t = (n.get("titleFi") or "").lower()
                if n["id"] in have or not any(a in t for a in al) or CONS_EXCL.search(t) or (n.get("datePublished") or "")[:10] > end:
                    continue
                have.add(n["id"])
                u.setdefault("construction_notices", []).append({"id": n["id"], "date": n["datePublished"][:10], "title": n.get("titleFi"),
                                                                 "url": R.P.notice_url(n), "type": n.get("mainType"), "role": "added_by_train_eval"})
            if len(v) < 100:
                break


def _minus_year(d: dt.date) -> dt.date:
    return dt.date(d.year - 1, d.month, min(d.day, calendar.monthrange(d.year - 1, d.month)[1]))


def truth_files() -> dict[str, dict]:
    """building key -> truth dict (key = slug for known_/r0_, unit_id for rt_). Precedence rt_ > r0_ > known_."""
    out: dict[str, dict] = {}
    for pref in ("known_", "r0_", "rt_"):
        for fn in sorted(glob.glob(os.path.join(HERE, "truth", "train", f"{pref}*.json"))):
            try:
                d = json.load(open(fn))
            except (OSError, ValueError):
                continue
            key = re.sub(r"^(known_|r0_|rt_)", "", str(d.get("unit_id") or os.path.basename(fn)[len(pref):-5]))
            out[key] = dict(d, _file=os.path.basename(fn), _key=key)
    return out


def outcome_exclusions(truth: dict) -> tuple[list[int], list[str]]:
    """Procedures (from Hilma URLs) and notice ids (EF-/OLD- anywhere) of the truth purchase: the predictor must not see them."""
    txt = json.dumps({k: v for k, v in truth.items() if not k.startswith("_")}, ensure_ascii=False)
    procs = sorted({int(p) for p in re.findall(r"procedure/(\d+)/", txt) if int(p)})
    notes = sorted(set(re.findall(r"\b(?:EF|OLD)-\d+\b", txt)))
    return procs, notes


def load_units() -> list[dict]:
    path = os.path.join(HERE, "units.json")
    units = json.load(open(path)) if os.path.exists(path) else []
    return units if isinstance(units, list) else units.get("units", [])


def train_pairs(ids_plus: bool = False) -> tuple[list[tuple[dict, dict]], list[str]]:
    """(unit, truth) for every truth file that maps to a TRAIN unit. Truth keys that map to no train unit are returned too."""
    units = load_units()
    by_id = {u["unit_id"]: u for u in units}
    by_slug = {}
    for u in units:
        m = re.match(r"^heldout_t\d_(.+)$", u["unit_id"])
        if m:
            by_slug[m.group(1)] = u
    pairs, missing = [], []
    for key, t in sorted(truth_files().items()):
        u = by_id.get(key) or by_slug.get(key)
        if u is None and key in FALLBACK:
            f = FALLBACK[key]; c = dt.date.fromisoformat(f["completion"])
            u = {"unit_id": key, "name": f["name"], "aliases": f["aliases"], "building_type": f["building_type"], "municipality": "",
                 "owner_ids": f["owner_ids"], "user_ids": f["user_ids"], "buyer_names": f["buyer_names"], "primary_buyer_id": f["owner_ids"][0],
                 "construction_notices": FALLBACK_CONSTRUCTION.get(key, []), "completion": {"date": c.isoformat(), "basis": f["basis"]},
                 "prediction_date": _minus_year(c).isoformat(), "split": "train", "split_reason": "forced-train case file (fallback unit)"}
        if u is None:
            missing.append(key); continue
        if u.get("split") != "train":
            continue  # never run on a test unit
        u = json.loads(json.dumps(u))
        enrich_construction(u, IDS_PLUS.get(u["unit_id"], ()))
        if ids_plus and IDS_PLUS.get(u["unit_id"]):
            u["user_ids"] = list(dict.fromkeys(list(u.get("user_ids") or []) + IDS_PLUS[u["unit_id"]]))
        pairs.append((u, t))
    return pairs, missing


def truth_label(t: dict) -> str:
    lab = str(t.get("label") or "UNKNOWN").split()[0].strip()
    return lab if lab in set(ROUTES) | NOT_SCORED | {"USER_BOUGHT", "SMALL_DIRECT"} else "UNKNOWN"


def run(ids_plus=False, order=None, past_mode=None, verbose=True, shard=None) -> list[dict]:
    pairs, missing = train_pairs(ids_plus)
    if shard:
        k, n = map(int, shard.split("/"))
        pairs = pairs[::-1][k::n]  # cache warm-up / parallel shards (reverse order)
    rows = []
    for u, t in pairs:
        procs, notes = outcome_exclusions(t)
        p = R.predict_v3(u, u["prediction_date"], exclude_procedure=procs or None, exclude_notices=notes, order=order, past_mode=past_mode)
        row = {"unit_id": u["unit_id"], "name": u.get("name"), "as_of": u["prediction_date"], "truth": truth_label(t), "truth_file": t["_file"],
               "v3": p["route"], "v3_rule": p["rule"], "v3_why": p["why"], "v2": p["v2_route"], "open": "OPEN", "steps": p["steps"],
               "covered": p["coverage"]["covered"], "coverage_why": p["coverage"]["why"],
               "silent": truth_label(t) != "OPEN", "excluded": {"procedures": procs, "notices": notes},
               "evidence": p["evidence"][:3], "construction_notices_read": len(p["construction_notices_read"]),
               "coverage_systems": [f"{s['scope']}:{s['owner']}:{s['kind']}:{s['title'][:50]}:{s['end']}:{'+'.join(s['evidence_of_use']) or '-'}" for s in p["coverage"]["systems"]]}
        rows.append(row)
        if verbose:
            print(f"{u['unit_id'][:40]:40s} {u['prediction_date']} truth={row['truth']:28s} v3={row['v3']:28s} ({row['v3_rule']}) v2={row['v2']:18s} cov={row['covered']}", flush=True)
    if missing and verbose:
        print("truth files without a train unit:", missing)
    return rows


def scores(rows: list[dict]) -> dict:
    out = {}
    scored = [r for r in rows if r["truth"] not in NOT_SCORED]
    for pred in ("v3", "v2", "open"):
        per = {}
        for c in ROUTES:
            said = [r for r in scored if r[pred] == c]
            per[c] = {"predicted": len(said), "right": sum(r["truth"] == c for r in said),
                      "truth_n": sum(r["truth"] == c for r in scored), "caught": sum(r["truth"] == c and r[pred] == c for r in scored)}
        committed = [r for r in rows if r[pred] != "UNKNOWN"]
        sil = [r for r in scored if r["silent"]]
        out[pred] = {"per_class": per, "accuracy_scored": f"{sum(r[pred] == r['truth'] for r in scored)}/{len(scored)}",
                     "committed": f"{len(committed)}/{len(rows)}", "unknown_share": f"{sum(r[pred] == 'UNKNOWN' for r in rows)}/{len(rows)}",
                     "committed_scored": f"{sum(r[pred] != 'UNKNOWN' for r in scored)}/{len(scored)}",
                     "silent_explained": f"{sum(r[pred] == r['truth'] for r in sil)}/{len(sil)}",
                     "on_truth_unknown": dict(collections.Counter(r[pred] for r in rows if r["truth"] in NOT_SCORED))}
    out["n"] = {"units": len(rows), "scored": len(scored), "truth_unknown_or_not_yet": len(rows) - len(scored),
                "truth_counts": dict(collections.Counter(r["truth"] for r in rows))}
    cov = collections.Counter((r["covered"], r["truth"]) for r in rows)
    out["coverage_vs_truth"] = {f"{k[0]}|{k[1]}": v for k, v in sorted(cov.items())}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids-plus", action="store_true")
    ap.add_argument("--order", default=None)
    ap.add_argument("--past-mode", default=None)
    ap.add_argument("--shard", default=None, help="k/n: run every n-th unit from the end (parallel cache warm-up)")
    ap.add_argument("--out", default=os.path.join(HERE, ".cache", "train_eval_rows.json"))
    a = ap.parse_args(argv)
    rows = run(a.ids_plus, a.order.split(",") if a.order else None, a.past_mode, shard=a.shard)
    s = scores(rows)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump({"rows": rows, "scores": s, "order": a.order or ",".join(R.ORDER), "past_mode": a.past_mode or R.PAST_MODE, "ids_plus": a.ids_plus},
              open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(s, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
