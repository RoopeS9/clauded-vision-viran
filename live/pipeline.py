"""The live pipeline: find -> read -> check -> predict -> decide, as a generator of step events.

Everything that decides something is reused from the repo (extract_evidence.py, verify.py, buying_route.py,
schema/signal_types.yaml, schema/supplier_profile.*.yaml). This file only wires them together and narrates each step.
The three I/O parts (finder, reader, router) are injected, so the same code runs live, in tests and in build_cache.py.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Iterator

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import yaml  # noqa: E402

import verify as vf  # noqa: E402

import industry as ind_mod  # noqa: E402  (live/industry.py: industries/<id>.yaml -> what the page needs)

DEFAULT_INDUSTRY = ind_mod.DEFAULT_INDUSTRY
PROFILE_PATH = os.path.join(ROOT, "schema", "supplier_profile.fi_furniture.yaml")   # the furniture profile; other industries name theirs in their yaml
REGISTRY = vf.REGISTRY_PATH
MAX_SOURCES = 4
FIND_MODEL = "claude-opus-5-5"
COMPLETION_STAGES = ("expected_completion", "opening")
CONSTRUCTION_STAGES = ("construction_award", "construction_call")
PROOF = vf.PROOF_DATE_BASES
PREDICTED_CPV = "39"   # furniture (default industry); other industries set live.predicted_cpv_division in their yaml
BUYER_COUNTRY = "FI"   # the live page serves Finnish buyers (supplier profile region FI); picks the ST02 by_country override


# Route fields a later step may add to buying_route.check(); passed to the page as they are, absent when the route has none.
OPTIONAL_ROUTE_FIELDS = ("coverage", "retender")


def step(name, status, title, detail="", data=None, sources=None) -> dict:
    return {"step": name, "status": status, "title": title, "detail": detail, "data": data or {}, "sources": sources or []}


def load_registry() -> dict:
    with open(REGISTRY) as f:
        return yaml.safe_load(f)


def load_profile(industry: str | dict | None = None) -> dict:
    """The supplier profile the light rule uses: the industry's (live.profile_path or inline live.profile); furniture by default."""
    if industry is None:
        with open(PROFILE_PATH) as f:
            return yaml.safe_load(f)
    return ind_mod.load_profile(industry)


def d(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def src_of(ev: dict) -> dict:
    return {"url": ev["url"], "title": ev["title"], "published_at": ev["published_at"], "date_basis": ev["date_basis"]}


# ---------- check: every quote against its snapshot (verify.py C16) ----------

def snapshot_text(ev: dict) -> str | None:
    snap = ev.get("snapshot")
    if not snap:
        return None
    path = snap if os.path.isabs(snap) else os.path.join(ROOT, snap)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return vf._canon(fh.read())


def check_quotes(records: list[dict]) -> list[dict]:
    """One row per quote: where it came from, and whether verify.py's quote_in finds it in the saved snapshot."""
    rows = []
    for rec in records:
        ev, src = rec["evidence"], None
        src = snapshot_text(ev)
        items = [("excerpt", ev["excerpt"], ev.get("excerpt_en"))]
        items += [(f"fact:{f['key']}", f["quote"], None) for f in ev.get("facts", []) if f.get("quote")]
        items += [(f"milestone:{m['stage']}", m["quote"], None) for m in rec.get("milestones", []) if m.get("quote")]
        for label, text, en in items:
            rows.append({"evidence_id": ev["id"], "label": label, "text": text, "text_en": en, "url": ev["url"],
                         "verified": bool(src is not None and vf.quote_in(text, src))})
    return rows


# ---------- predict: window from the registry ----------

def pick_anchor(records: list[dict], made_as_of: dt.date, stages: tuple):
    """Latest-published known evidence with a milestone in `stages` (proof-grade dates first; ties -> earliest date).
    Returns (record, milestone, disagreement_note) or None."""
    cands = []
    for rec in records:
        ev = rec["evidence"]
        if d(ev["published_at"]) > made_as_of:
            continue
        ms = [m for m in rec["milestones"] if m["stage"] in stages]
        if ms:
            cands.append((rec, max(ms, key=lambda m: m["date"])))
    if not cands:
        return None
    key = lambda c: (c[0]["evidence"]["date_basis"] in PROOF, c[0]["evidence"]["published_at"])
    best = max(key(c) for c in cands)
    top = sorted((c for c in cands if key(c) == best), key=lambda c: c[1]["date"])
    note = None
    dates = sorted({c[1]["date"] for c in cands})
    if len(dates) > 1:
        note = ("Sources disagree on the date (" + ", ".join(dates) + "); using " + top[0][1]["date"] +
                " from the latest-published proof-grade source (earliest if tied).")
    return top[0][0], top[0][1], note


def predict_window(records: list[dict], made_as_of: dt.date, registry: dict, country: str = BUYER_COUNTRY, cpv_division: str = PREDICTED_CPV,
                   completion_signal: str = "ST02", construction_signal: str = "ST01") -> dict | None:
    st02 = pick_anchor(records, made_as_of, COMPLETION_STAGES)
    if st02:
        rec, m, note = st02
        lo, hi = vf.registry_window(registry[completion_signal], -1, country, cpv_division)
        anchor = d(m["date"])
        w = (vf.add_months(anchor, -hi), vf.add_months(anchor, -lo))
        return {"signal": completion_signal, "anchor": anchor, "anchor_stage": m["stage"], "record": rec, "milestone": m, "note": note,
                "lag": (lo, hi), "window": w, "stage_level": "L4",
                "basis": f"{completion_signal}: expected {'opening' if m['stage'] == 'opening' else 'completion'} {anchor} minus {lo}..{hi} months"
                         + (f" ({country} window)" if vf.registry_window(registry[completion_signal], -1) != (lo, hi) else "")}
    st01 = pick_anchor(records, made_as_of, CONSTRUCTION_STAGES)
    if st01:
        rec, m, note = st01
        lo, hi = vf.registry_window(registry[construction_signal], +1, country, cpv_division)
        anchor = d(rec["evidence"]["published_at"])
        w = (vf.add_months(anchor, lo), vf.add_months(anchor, hi))
        return {"signal": construction_signal, "anchor": anchor, "anchor_stage": m["stage"], "record": rec, "milestone": m, "note": note,
                "lag": (lo, hi), "window": w, "stage_level": "L3",
                "basis": f"{construction_signal}: construction notice {anchor} plus {lo}..{hi} months"}
    return None


# ---------- decide: traffic light (verify.py C14) ----------

def light_reason(light: str, as_of: dt.date, window: tuple, stage_level: str, prof: dict) -> str:
    rng, e, l = prof["runway_months"], window[0], window[1]
    months = vf.months_between(as_of, e)
    if light == "red":
        if l < as_of:
            return f"The window closed on {l}. Check Hilma: the tender is probably already out."
        return "Outside this supplier profile (product or region)."
    if light == "green" and e <= as_of:
        return (f"The window opened on {e} and stays open until {l}. No call yet: act now, "
                "and check Hilma daily for the call.")
    if light == "green":
        return (f"Window opens in {months:.1f} months, inside this supplier's {rng['max']} month runway, "
                f"and the stage ({stage_level}) is at least {prof['min_stage_for_green']}.")
    if vf.STAGE_ORDER.index(stage_level) < vf.STAGE_ORDER.index(prof["min_stage_for_green"]):
        return f"Stage {stage_level} is below {prof['min_stage_for_green']}: the evidence is too early to act on."
    if months > rng["max"]:
        return (f"Window opens in {months:.1f} months: too early to act. Turns green on "
                f"{vf.add_months(e, -rng['max'])} (when it is {rng['max']} months away).")
    return f"Window opens in {months:.1f} months."


def decide_light(pred: dict, as_of: dt.date, prof: dict, route: dict | None, cfg: dict | None = None) -> tuple[str, str, list[str]]:
    cfg = cfg or ind_mod.live_config(DEFAULT_INDUSTRY)
    case = {"project": {"buyer": {"country": cfg["buyer_country"], "nuts": cfg["buyer_country"]}}}
    p = {"expected": {"cpv_division": cfg["predicted_cpv_division"]},
         "window": {"earliest": pred["window"][0].isoformat(), "latest": pred["window"][1].isoformat()}}
    t = {"as_of": as_of.isoformat(), "stage_level": pred["stage_level"], "expected_call": pred["window"][0].isoformat()}
    light = vf.triage_light(case, p, t, prof)
    reason = light_reason(light, as_of, pred["window"], pred["stage_level"], prof)
    mods = []
    if route and route.get("verdict") in ("FRAMEWORK", "DPS") and (route.get("own_frameworks_or_dps") or route.get("joint_frameworks_naming_buyer")):
        mods.append("ST09")
        if light == "green":
            light = "yellow"
            reason += (f" But the buyer has its own {route['verdict']} for {cfg['label']} (ST09): outside it, the light is yellow at most. "
                       "Get into the " + ("DPS" if route["verdict"] == "DPS" else "framework (partner with a holder)") + ".")
    return light, reason, mods


def route_evidence(route: dict) -> list[dict]:
    out = []
    for key, label in [("last_purchase", "evidence behind the verdict"), ("own_frameworks_or_dps", "own framework/DPS"), ("joint_frameworks_naming_buyer", "joint framework naming the buyer"),
                       ("procurement_plans", "procurement plan"), ("past_open_calls", "past open call"),
                       ("central_routes_available", "central route the buyer could use")]:
        for n in route.get(key, [])[:5]:
            out.append({"group": label, "date": n.get("date"), "kind": n.get("kind"), "buyer": n.get("buyer"), "title": n.get("title"),
                        "notice": n.get("notice"), "url": n.get("url"), "period": n.get("period")})
    return out


def supplier_action(light: str, buyer: str, window: tuple, route: dict | None, label: str = "furniture") -> str:
    e, l = window
    if light == "green":
        head = f"Act now: contact {buyer or 'the buyer'} about {label} for this building. The tender is expected {e} to {l}."
    elif light == "yellow":
        head = f"Not yet: put {buyer or 'the buyer'} on the watch list. The tender is expected {e} to {l}."
    elif light == "red":
        head = "Check Hilma today: the expected window has started or passed, so a call may already be out."
    else:
        head = "No dated signal found: keep watching the sources."
    return head + (" " + route["action"] if route and route.get("action") else "")


# ---------- the pipeline ----------

def run_pipeline(project: str, buyer: str, url: str | None, made_as_of: dt.date, *, finder: Callable, reader: Callable,
                 router: Callable, hindsight: dict | None = None, industry: str = DEFAULT_INDUSTRY) -> Iterator[dict]:
    """Yield step events, then one {'result': ...} dict. Raises nothing the caller must handle except PipelineError.
    `industry` names industries/<industry>.yaml: CPV and window rule, supplier profile, label, status (see live/industry.py)."""
    registry = load_registry()
    cfg = ind_mod.live_config(industry)
    prof = ind_mod.load_profile(industry)
    # find
    yield step("find", "running", "Finding public sources", f"Searching for public pages about {project}")
    buyer, sources = finder(project, buyer, url)
    if not sources:
        yield step("find", "error", "No public sources found", "Try a more specific project name, or paste a URL.")
        return
    yield step("find", "done", f"Found {len(sources)} candidate source{'s' if len(sources) != 1 else ''}",
               "; ".join(s["title"] or s["url"] for s in sources)[:300], {"buyer": buyer}, sources)

    # read
    yield step("read", "running", "Reading and saving snapshots", f"{len(sources)} pages: fetch, save text, extract quotes and dates")
    records = []
    with ThreadPoolExecutor(max_workers=MAX_SOURCES) as pool:
        futs = {pool.submit(reader, s, project, buyer): s for s in sources}
        for fut in as_completed(futs):
            s = futs[fut]
            try:
                rec = fut.result()
            except Exception as exc:  # one bad page must not kill the run
                yield step("read", "running", f"Could not read {s['title'] or s['url']}", f"{type(exc).__name__}: {exc}"[:200], sources=[s])
                continue
            if not rec.get("about_project", True):
                yield step("read", "running", "Skipped: not about this project", rec["evidence"]["title"], sources=[src_of(rec["evidence"])])
                continue
            records.append(rec)
            ev = rec["evidence"]
            yield step("read", "running", f"Read: {ev['title']}", ev["excerpt_en"] or ev["excerpt"],
                       {"facts": len(ev.get("facts", [])), "milestones": len(rec["milestones"])}, [src_of(ev)])
    if not records:
        yield step("read", "error", "No readable source about this project", "")
        return
    records.sort(key=lambda r: r["evidence"]["published_at"])
    yield step("read", "done", f"Read {len(records)} source{'s' if len(records) != 1 else ''}", "",
               {"sources": len(records)}, [src_of(r["evidence"]) for r in records])

    # check
    yield step("check", "running", "Checking every quote word for word against its saved snapshot")
    rows = check_quotes(records)
    ok = sum(r["verified"] for r in rows)
    bad = [r for r in rows if not r["verified"]]
    yield step("check", "done", f"{ok} of {len(rows)} quotes found verbatim in their snapshot",
               "" if not bad else f"{len(bad)} not found, shown as unverified: " + "; ".join(r["text"][:60] for r in bad[:3]),
               {"verified": ok, "total": len(rows)})

    # predict
    yield step("predict", "running", "Predicting the tender window from the signal registry")
    known = [r for r in records if d(r["evidence"]["published_at"]) <= made_as_of]
    late = [r["evidence"]["title"] for r in records if d(r["evidence"]["published_at"]) > made_as_of]
    pred = predict_window(known, made_as_of, registry, cfg["buyer_country"], cfg["predicted_cpv_division"],
                          cfg["completion_signal"], cfg["construction_signal"])
    caveats = []
    if late:
        caveats.append(f"Excluded as published after {made_as_of} (C06): " + "; ".join(late))
    if not pred:
        yield step("predict", "error", "No dated completion or construction signal in the sources",
                   "Without a date there is nothing to count from, so no window is given.")
        return
    sig_status = registry[pred["signal"]]["status"]
    ev = pred["record"]["evidence"]
    if sig_status == "hypothesis" and f"({cfg['buyer_country']} window)" in pred["basis"]:
        caveats.append(f"{pred['signal']} is a hypothesis in the registry (the Finnish window was fitted on 17 + 2 cases and passed a small held-out round, 3/4; not yet calibrated).")
    elif sig_status == "hypothesis":
        caveats.append(f"{pred['signal']} is a hypothesis in the registry: the default window was set on worked examples only and is not calibrated. "
                       f"The Finnish window was fitted on furniture calls and does not apply to {cfg['label']}.")
    if ev["date_basis"] not in PROOF:
        caveats.append(f"The anchoring page's date is '{ev['date_basis']}', not proof-grade (C07): the page shows no publication date.")
    if pred["note"]:
        caveats.append(pred["note"])
    e, l = pred["window"]
    yield step("predict", "done", f"Tender window {e} to {l}",
               f"{pred['basis']}. Source says: \"{pred['milestone']['quote'][:140]}\"",
               {"signal": pred["signal"], "earliest": e.isoformat(), "latest": l.isoformat()}, [src_of(ev)])

    # decide
    yield step("decide", "running", "Checking the buying route on Hilma and the supplier rules")
    route, route_note = None, None
    if buyer:
        try:
            route = router(buyer, made_as_of)
        except BaseException as exc:  # includes SystemExit from buying_route.resolve_buyer
            route_note = f"Hilma lookup failed: {exc}"[:200]
    else:
        route_note = "No buyer name, so the buying route was not checked."
    light, reason, mods = decide_light(pred, made_as_of, prof, route, cfg)
    if route and route.get("as_of") and d(route["as_of"]) > made_as_of:
        caveats.append(f"Buying-route lookup is as of {route['as_of']}, later than the prediction date {made_as_of}.")
    action = supplier_action(light, buyer, pred["window"], route, cfg["label"])
    sig_entry = registry[pred["signal"]]
    signals = [{"id": pred["signal"], "name": sig_entry["name"], "status": sig_status, "knowable_at": ev["published_at"],
                "evidence_url": ev["url"], "rule_trace": [pred["basis"], f"Anchor: {pred['milestone']['quote'][:160]}"]}]
    for m in mods:
        signals.append({"id": m, "name": registry[m]["name"], "status": registry[m]["status"], "knowable_at": made_as_of.isoformat(),
                        "evidence_url": None, "rule_trace": [f"Buying route {route['verdict']}: {route['action']}"]})
    shown = select_quotes(rows, known, pred)
    result = {
        "project": project, "buyer": buyer, "made_as_of": made_as_of.isoformat(), "signals": signals,
        "window": {"earliest": e.isoformat(), "latest": l.isoformat(), "basis": pred["basis"]},
        "light": light, "light_reason": reason,
        "buying_route": {"route": route["verdict"] if route else "UNKNOWN",
                         "evidence": route_evidence(route) if route else [],
                         "action": route["action"] if route else (route_note or ""),
                         "as_of": route.get("as_of") if route else None,
                         **{k: route[k] for k in OPTIONAL_ROUTE_FIELDS if route and route.get(k) is not None}},
        "supplier_action": action, "quotes": shown,
        "quote_check": {"verified": ok, "total": len(rows)}, "caveats": caveats,
        "profile": prof["id"],
        "industry": ind_mod.public_info(industry),
    }
    if hindsight:
        result["hindsight"] = hindsight
    yield step("decide", "done", f"Light: {light.upper()}; route: {result['buying_route']['route']}", reason,
               {"light": light, "route": result["buying_route"]["route"]})
    yield {"result": result}


def select_quotes(rows: list[dict], known: list[dict], pred: dict) -> list[dict]:
    """The quotes worth showing: each source's key sentence, the anchoring quote, and stated budgets. All come with their check result."""
    known_ids = {r["evidence"]["id"] for r in known}
    ev_by_id = {r["evidence"]["id"]: r["evidence"] for r in known}
    anchor_q = pred["milestone"]["quote"]
    out, seen = [], set()
    for r in rows:
        if r["evidence_id"] not in known_ids:
            continue
        want = r["label"] == "excerpt" or r["label"] == "fact:budget_eur" or r["text"] == anchor_q
        if not want or r["text"] in seen:
            continue
        seen.add(r["text"])
        ev = ev_by_id[r["evidence_id"]]
        out.append({"text": r["text"], "text_en": r["text_en"], "url": r["url"], "title": ev["title"],
                    "published_at": ev["published_at"], "label": r["label"], "verified": r["verified"]})
    return out
