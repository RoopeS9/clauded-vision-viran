#!/usr/bin/env python3
"""Re-tender timing (eval_v3/PROTOCOL.md, "Re-tender timing", frozen with v3): when will a buyer's own furniture framework / DPS
be re-tendered?

  predict_window(rt_unit) -> {retender_id, window_start, window_end, predicted_class, lag_basis, end, end_is_assumed}
  retender_window(rt_unit) -> the same plus point estimate and the lag quantiles used
  calibrate(units)        -> lag statistics measured on TRAIN re-tender units only (python eval_v3/retender_rules.py calibrate)
  next_call(rt_unit)      -> the buyer's next own furniture framework/DPS call after the set-up (used for calibration and,
                             after the freeze, for scoring; never called by predict_window)

Lag = framework end - publication date of the buyer's next own furniture framework/DPS call (days; positive = the call came
before the end). Predicted call window = [end - LAG_P90, end - LAG_P10], point = end - LAG_P50. predict_window uses only the
unit's own fields (end, end_is_assumed, title, kind) and the frozen constants below; it does no Hilma lookup.

A next call (calibration) is a ContractNotices notice by the same business ID, furniture by pipeline.product_match, with the
framework or DPS flag or framework words in the title, not cancelled, in a different procedure than the set-up, published from
set-up + 180 days up to end + 730 days, and not a call-off (pipeline.classify_notice kind framework_setup). The first such notice
is the re-tender call.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, os.path.join(ROOT, "route_test")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ---------- frozen constants (from calibrate() on train re-tender units; see eval_v3/TRAIN.md) ----------
# calibrate() 2026-11-29 01:3x: 114 train re-tender units, 18 eligible, 10 with an observed next own call (all 18 eligible have
# an assumed end = publication + 4 years; no eligible train unit has an end stated in eForms). Lag = end - next call (days).
LAG_P10, LAG_P50, LAG_P90 = -46, 106, 462
LAG_N = 10
LAG_BASIS = ("train re-tender lag (end - next own furniture framework call), n=10 of 18 eligible train units (114 total), "
             "p10=-46 p50=106 p90=462 days; all calibration ends assumed (publication + 4 y)")

CANCELLED = re.compile(r"keskeyt|peruutus|peruttu|cancel", re.I)
# not indoor loose furniture although the frozen product filter lets it through (playgrounds/parks, kitchen equipment)
NOT_INDOOR = re.compile(r"leikkikent|puisto|pihakalust|pihan |ulkokalust|ulkotil|keittiölait|rst-kalust|kylmälait", re.I)
TODAY = "2026-11-28"


def _d(s) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def is_furniture_unit(rt: dict) -> bool:
    from eval_v3 import pipeline as P
    return P.product_match({"titleFi": rt.get("title") or "", "cpvCodes": ""})


# a call-off under a central DPS/framework, published by the buyer with the system's name in the title:
# "Tulli - Luokka 1: Toimitilakalusteet 2021–2025 (DPS) - ...", "... - Päiväkoti- ja koulukalusteet 2021–2025 (DPS) - ..."
CENTRAL_SYSTEM_TITLE = re.compile(r"(toimitilakalusteet|päiväkoti- ja koulu(tila)?kalusteet|toimistokalusteet)\s+20\d\d\s*[–-]\s*20\d\d\s*\(dps\)|"
                                  r"\bluokka\s+\d|hansel|\(dps\)\s*-\s*\S", re.I)


def _setup_notice(rt: dict) -> dict | None:
    """The unit's own set-up notice (framework_notice) from Hilma, as published (no later notice is read)."""
    from eval_v3 import rules as R
    nid = rt.get("framework_notice")
    return R._notice_by_id(nid) if nid else None


def eligible(rt: dict, lookup: bool = True) -> tuple[bool, str]:
    """Is this re-tender unit the buyer's OWN furniture framework/DPS? (a) furniture by pipeline.product_match on the title (the
    frozen product filter: a furniture word, no excluded kind); (b) not a cancellation notice; (c) not a call-off under a central /
    joint system: no central-system name in the title (CENTRAL_SYSTEM_TITLE, buyer prefix/suffix around "Toimitilakalusteet
    2021–2025 (DPS)" etc.), and, with lookup, pipeline.classify_notice on the set-up notice (as of its own publication date) is not
    call_off and its linked parent family is neither a DPS of another buyer nor shared with other buyers."""
    from eval_v3 import pipeline as P
    from eval_v3 import coverage as C
    title = rt.get("title") or ""
    if not is_furniture_unit(rt):
        return False, "not furniture by the product filter (pipeline.product_match on the title)"
    if NOT_INDOOR.search(title):
        return False, f"not indoor loose furniture ('{NOT_INDOOR.search(title).group(0)}' in the title)"
    if CANCELLED.search(title):
        return False, "cancellation notice (KESKEYTYS)"
    if CENTRAL_SYSTEM_TITLE.search(title):
        return False, f"call-off under a central system (title names it: '{CENTRAL_SYSTEM_TITLE.search(title).group(0)}')"
    if C.CENTRAL_NAMES.search(rt.get("buyer_name") or "") or rt.get("buyer_id") in C.CENTRAL_IDS:
        return False, "the buyer is a central purchasing body"
    if lookup:
        n = _setup_notice(rt)
        if n:
            a = (n.get("datePublished") or "")[:10] or None
            k = P.classify_notice(n, as_of=a)
            if k["kind"] == "call_off":
                return False, f"call-off by classify_notice: {k['why'][:120]}"
            if P.parent_ids(n):
                par = P.resolve_parent(n, a)
                if par["other_buyers"] or any(f.get("organisationNationalRegistrationNumber") in C.CENTRAL_IDS for f in par["family"]):
                    return False, f"linked parent {par['first_parent']} belongs to a central/joint system ({len(par['other_buyers'])} other buyers)"
    return True, "own furniture framework/DPS"


def retender_window(rt: dict, lookup: bool = True) -> dict:
    """Predicted call window for one re-tender unit, from its own fields and the frozen lags."""
    end = rt.get("end")
    out = {"retender_id": rt.get("retender_id"), "end": end, "end_is_assumed": bool(rt.get("end_is_assumed")),
           "window_start": None, "window_end": None, "point": None, "lag_p10": LAG_P10, "lag_p50": LAG_P50, "lag_p90": LAG_P90,
           "lag_n": LAG_N, "lag_basis": LAG_BASIS}
    ok, reason = eligible(rt, lookup)
    out["eligible"], out["eligible_reason"] = ok, reason
    if not ok:
        out["predicted_class"] = "NOT_ELIGIBLE"
        out["why"] = reason
        out["note"] = None
        out["lag_basis"] = f"not eligible: {reason}"
        return out
    if not end or LAG_P10 is None:
        out["predicted_class"] = "NO_PREDICTION"
        out["why"] = "no end date" if not end else "lags not calibrated"
        out["note"] = None
        return out
    e = _d(end)
    out["window_start"] = (e - dt.timedelta(days=LAG_P90)).isoformat()
    out["window_end"] = (e - dt.timedelta(days=LAG_P10)).isoformat()
    out["point"] = (e - dt.timedelta(days=LAG_P50)).isoformat()
    title = rt.get("title") or ""
    out["predicted_class"] = "RETENDER_IN_WINDOW_ASSUMED_END" if out["end_is_assumed"] else "RETENDER_IN_WINDOW"
    out["why"] = f"window = {'assumed' if out['end_is_assumed'] else 'stated'} end {end} - lag p90..p10 ({LAG_P90}..{LAG_P10} days)"
    out["note"] = None
    return out


def predict_window(rt_unit: dict) -> dict:
    """Entry point for run_test: {retender_id, window_start, window_end, predicted_class, lag_basis, end, end_is_assumed}."""
    w = retender_window(rt_unit)
    return {k: w[k] for k in ("retender_id", "window_start", "window_end", "predicted_class", "lag_basis", "end", "end_is_assumed")}


# ---------- calibration (train only) and scoring helper ----------
def next_call(rt: dict, until: str = TODAY) -> dict | None:
    """The buyer's first own furniture framework/DPS call after the set-up (see module docstring), published by `until`."""
    from eval_v3 import pipeline as P
    from eval_v3 import coverage as C
    pub = _d(rt["published"]); end = _d(rt["end"])
    lo = pub + dt.timedelta(days=180)
    hi = min(end + dt.timedelta(days=730), _d(until))
    setup_proc = None
    notes = P.buyer_notices(rt["buyer_id"], hi.isoformat())
    for n in notes:
        if n.get("id") == rt.get("framework_notice"):
            setup_proc = P._proc(n.get("procedureId"))
    cands = []
    for n in notes:
        d = _d(n["datePublished"])
        if not (lo <= d <= hi) or n.get("mainType") != "ContractNotices" or n.get("isPlan") or n.get("isCancelled"):
            continue
        if setup_proc and P._proc(n.get("procedureId")) == setup_proc:
            continue
        if not P.product_match(n) or CANCELLED.search(n.get("titleFi") or ""):
            continue
        if not (C._system_flag(n) or P.SETUP_WORDS.search(n.get("titleFi") or "")):
            continue
        if P.classify_notice(n, as_of=n["datePublished"][:10])["kind"] != "framework_setup":
            continue
        if not same_line(rt.get("title"), n.get("titleFi")):
            continue
        cands.append(n)
    if not cands:
        return None
    n = min(cands, key=lambda n: n["datePublished"])
    return {"notice": n["id"], "date": n["datePublished"][:10], "title": n.get("titleFi"), "url": P.notice_url(n),
            "kind": "DPS" if n.get("includesDynamicPurcharingSystem") else "framework"}


GENERIC = re.compile(r"^(hankin\w*|puite\w*|puitej\w*|kalust\w*|irtokalust\w*|möbler|furniture|sekä|muut|kaupun\w*|kunna\w*|"
                     r"jälki\w*|korjaus\w*|tietopyyntö|liittyvät|tuotteet|20\d\d|\d+)$", re.I)


def same_line(a: str | None, b: str | None) -> bool:
    """Same product line: the set-up title's content words (not hankinta / kalusteet / puitejärjestely / years ...) share a
    5-letter stem with the call's title; a set-up title with no content words ('Kalusteet') matches any furniture call."""
    def words(t):
        return {w[:5] for w in re.findall(r"[a-zåäö]{4,}", (t or "").lower()) if not GENERIC.match(w)}
    wa = words(a)
    return not wa or bool(wa & words(b))


def _q(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo))


def calibrate(units: list[dict] | None = None, verbose: bool = True) -> dict:
    """Lag statistics on ELIGIBLE TRAIN re-tender units (split == 'train'; any other split is skipped; eligible())."""
    if units is None:
        units = json.load(open(os.path.join(HERE, "retender_units.json")))
    rows = []
    for rt in units:
        if rt.get("split") != "train":
            continue
        ok, why = eligible(rt)
        if not ok:
            rows.append({"retender_id": rt["retender_id"], "status": "not eligible", "reason": why, "title": rt.get("title"),
                         "buyer": rt.get("buyer_name")}); continue
        nc = next_call(rt)
        r = {"retender_id": rt["retender_id"], "buyer": rt.get("buyer_name"), "title": rt.get("title"), "end": rt["end"],
             "end_is_assumed": rt.get("end_is_assumed"), "kind": rt.get("kind"), "next_call": nc}
        if nc:
            r["lag_days"] = (_d(rt["end"]) - _d(nc["date"])).days; r["status"] = "re-tendered"
        else:
            r["status"] = "no next call found by 2026-11-28"
        rows.append(r)
        if verbose:
            print(r["retender_id"], r["status"], r.get("lag_days"), (rt.get("title") or "")[:60], flush=True)
    lag = [r["lag_days"] for r in rows if "lag_days" in r]
    lag_stated = [r["lag_days"] for r in rows if "lag_days" in r and not r["end_is_assumed"]]
    stats = {"n_train_units": sum(1 for _ in rows), "n_eligible": sum(1 for r in rows if r["status"] != "not eligible"),
             "not_eligible_reasons": dict(__import__("collections").Counter(re.sub(r"[:(].*", "", r["reason"]).strip() for r in rows if r["status"] == "not eligible")),
             "n_retendered": len(lag), "n_no_call": sum(r["status"].startswith("no next") for r in rows),
             "all": {"n": len(lag), "p10": _q(lag, .1), "p50": _q(lag, .5), "p90": _q(lag, .9)},
             "stated_end": {"n": len(lag_stated), "p10": _q(lag_stated, .1), "p50": _q(lag_stated, .5), "p90": _q(lag_stated, .9)}}
    return {"stats": stats, "rows": rows}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "calibrate":
        res = calibrate()
        out = os.path.join(HERE, ".cache", "retender_calibration.json")
        json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
        print(json.dumps(res["stats"], indent=1))
