#!/usr/bin/env python3
"""Verifier for pre-tender signal case files.

Checks every case file against the schema and the rules in schema/README.md:
references resolve, dates come from evidence, nothing from the future is used,
windows use the registry's frozen lags, outcomes are scored honestly, and
(optionally) matched notices really exist in the Viran dataset.

Usage:
    python verify.py                       # all case files in schema/examples and cases/
    python verify.py cases/foo.json        # specific files
    python verify.py --dataset ../Data/win-before-the-tender-drops/data/notices.parquet

Exit code 1 if any check FAILs.
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import glob
import json
import os
import re
import sys
import unicodedata
import zoneinfo
from dataclasses import dataclass, field
from typing import Any

import jsonschema
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(ROOT, "schema", "signal.schema.json")
REGISTRY_PATH = os.path.join(ROOT, "schema", "signal_types.yaml")
PROFILE_DIR = os.path.join(ROOT, "schema")
DEFAULT_GLOBS = [os.path.join(ROOT, "schema", "examples", "*.json"), os.path.join(ROOT, "cases", "*.json")]

PROOF_DATE_BASES = {"in_document", "archive_snapshot", "official_register"}
STAGE_ORDER = ["L0", "L1", "L2", "L3", "L4", "L5"]
DATE_TOLERANCE_DAYS = 3  # month arithmetic on "end of autumn" style dates


@dataclass
class Finding:
    level: str  # FAIL | WARN | INFO
    code: str
    msg: str

    def __str__(self) -> str:
        return f"  {self.level:4s} {self.code}  {self.msg}"


@dataclass
class Context:
    schema: dict
    registry: dict
    profiles: dict = field(default_factory=dict)
    dataset: Any = None  # duckdb connection or None


# ---------- helpers ----------

# The dataset stores published_at as a UTC instant. National registers publish a calendar date in local time
# (Portugal's BASE: "09/08/2024" is stored as 2024-08-08T23:00Z), so the notice's date is the date in its own
# country's timezone. TED rows are midnight UTC, which is the same calendar day in every zone listed here.
COUNTRY_TZ = {
    "PT": "Europe/Lisbon", "IE": "Europe/Dublin", "GB": "Europe/London", "IS": "Atlantic/Reykjavik",
    "ES": "Europe/Madrid", "FR": "Europe/Paris", "DE": "Europe/Berlin", "AT": "Europe/Vienna", "IT": "Europe/Rome",
    "NL": "Europe/Amsterdam", "BE": "Europe/Brussels", "LU": "Europe/Luxembourg", "DK": "Europe/Copenhagen",
    "SE": "Europe/Stockholm", "NO": "Europe/Oslo", "PL": "Europe/Warsaw", "CZ": "Europe/Prague", "SK": "Europe/Bratislava",
    "HU": "Europe/Budapest", "HR": "Europe/Zagreb", "SI": "Europe/Ljubljana", "CH": "Europe/Zurich",
    "FI": "Europe/Helsinki", "EE": "Europe/Tallinn", "LV": "Europe/Riga", "LT": "Europe/Vilnius",
    "RO": "Europe/Bucharest", "BG": "Europe/Sofia", "GR": "Europe/Athens", "CY": "Asia/Nicosia", "MT": "Europe/Malta",
}


def local_date(ts, country: str | None) -> dt.date:
    """Calendar date of a dataset timestamp in the notice's own country (UTC if the country is unknown)."""
    if isinstance(ts, dt.datetime):
        tz = zoneinfo.ZoneInfo(COUNTRY_TZ.get(country or "", "UTC"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=dt.timezone.utc)
        return ts.astimezone(tz).date()
    return ts


def d(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def add_months(day: dt.date, months: int) -> dt.date:
    y = day.year + (day.month - 1 + months) // 12
    m = (day.month - 1 + months) % 12 + 1
    return dt.date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def months_between(a: dt.date, b: dt.date) -> float:
    return (b - a).days / 30.44


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)


BASIS_RE = re.compile(r"^(ST\d{2}):.*?(\+|minus|plus|-)\s*(\d+)\.\.(\d+)\s*months", re.I)


def parse_basis(basis: str):
    """'ST01: construction call + 13..29 months' -> ('ST01', +1, 13, 29)."""
    m = BASIS_RE.search(basis)
    if not m:
        return None
    sign = -1 if m.group(2).lower() in ("minus", "-") else 1
    return m.group(1), sign, int(m.group(3)), int(m.group(4))


def registry_window(entry: dict, sign: int, country: str | None = None, cpv_division: str | None = None):
    """The frozen lag a window must use, as (lo, hi) months, or None if the registry has no number.

    A `lag.by_country.<CC>` override replaces the default lag only when the buyer's country AND the predicted CPV
    division (`cpv_divisions`) both match (ST02: FI and "39" furniture). Anything else keeps the default.
    """
    lag = entry.get("lag") or {}
    override = (lag.get("by_country") or {}).get(country or "")
    if override and cpv_division is not None and str(cpv_division) in [str(x) for x in override.get("cpv_divisions", [])]:
        lag = override
    if sign > 0 and "iqr_months" in lag:
        return tuple(lag["iqr_months"])
    if sign < 0 and "months_before_completion" in lag:
        return tuple(lag["months_before_completion"])
    rule = str(lag.get("rule", ""))
    m = re.search(r"(\d+)\.\.(\d+)\s*months", rule)
    return (int(m.group(1)), int(m.group(2))) if m else None


def superseded_windows(entry: dict, sign: int, country: str | None = None, cpv_division: str | None = None) -> list[tuple]:
    """Earlier frozen windows of the override that applies (lag.by_country.<CC>.superseded), newest first. A prediction made with one
    of them is history, not an error: C10 warns instead of failing, and the frozen test keeps the window it was run with."""
    if sign >= 0:
        return []
    lag = entry.get("lag") or {}
    override = (lag.get("by_country") or {}).get(country or "")
    if not (override and cpv_division is not None and str(cpv_division) in [str(x) for x in override.get("cpv_divisions", [])]):
        return []
    return [tuple(x["months_before_completion"]) for x in override.get("superseded") or [] if "months_before_completion" in x]


# ---------- registry & profile checks ----------

def check_registry(registry: dict) -> list[Finding]:
    out = []
    for sid, e in registry.items():
        if not re.fullmatch(r"ST\d{2}", sid):
            out.append(Finding("FAIL", "R01", f"registry key {sid!r} is not of the form STnn"))
            continue
        if "name" not in e:
            out.append(Finding("FAIL", "R01", f"{sid} has no name"))
        if e.get("status") not in ("calibrated", "hypothesis"):
            out.append(Finding("FAIL", "R02", f"{sid} status must be calibrated|hypothesis, got {e.get('status')!r}"))
        if e.get("status") == "calibrated":
            has_number = any(k in e for k in ("lag", "likelihood", "effect", "data"))
            src = json.dumps(e.get("lag", {})) + json.dumps(e.get("likelihood", {})) + str(e.get("data", "")) + str(e.get("effect", ""))
            if not has_number or ("source" not in src and "data" not in e and "effect" not in e):
                out.append(Finding("FAIL", "R03", f"{sid} is 'calibrated' but cites no measured source"))
            if "to be calibrated" in json.dumps(e.get("lag", {})):
                out.append(Finding("FAIL", "R03", f"{sid} is 'calibrated' but its lag says 'to be calibrated'"))
        for cc, ov in ((e.get("lag") or {}).get("by_country") or {}).items():
            lohi = ov.get("months_before_completion") or ov.get("iqr_months")
            if not ov.get("source") or not lohi or lohi[0] > lohi[1] or not ov.get("cpv_divisions"):
                out.append(Finding("FAIL", "R04", f"{sid} lag.by_country.{cc} needs a source, cpv_divisions and a lo <= hi window"))
    return out


INDUSTRY_SCHEMA_PATH = os.path.join(ROOT, "schema", "industry.schema.json")
POSITIONS_PATH = os.path.join(ROOT, "industries", "positions.yaml")


def check_industry(ind: dict, registry: dict, positions: dict, schema: dict) -> list[Finding]:
    """Industry playbooks: four families per position, clocks traceable to the registry, the framework loop closes."""
    out = []
    def fail(code, msg): out.append(Finding("FAIL", code, msg))
    def warn(code, msg): out.append(Finding("WARN", code, msg))

    errs = list(jsonschema.Draft202012Validator(schema).iter_errors(ind))
    for e in errs[:10]:
        fail("I01", f"schema: {'/'.join(map(str, e.path)) or '(root)'}: {e.message[:140]}")
    if errs:
        return out
    if ind["status"] == "draft":
        warn("I09", "draft playbook: a person must review it before it serves customers")
    for p in ind["positions"]:
        pid = p["position"]
        if pid not in positions:
            fail("I02", f"position {pid!r} is not in industries/positions.yaml")
        fams = {f["family"]: f for f in p["families"]}
        if sorted(fams) != ["change", "expiry", "intent", "money"] or len(p["families"]) != 4:
            fail("I03", f"{pid}: needs exactly one entry for each of money, change, expiry, intent")
            continue
        for f in p["families"]:
            name = f"{pid}/{f['family']}"
            if f["used"] and (not f["signals"] or not f["clocks"]):
                fail("I04", f"{name} is used but has no signal or no clock: a used family must say when")
            if not f["used"] and (f["signals"] or f["clocks"]):
                fail("I04", f"{name} is marked unused but lists signals or clocks")
            for s in f["signals"]:
                if s not in registry:
                    fail("I05", f"{name} uses {s}, which is not in signal_types.yaml")
            for c in f["clocks"]:
                lo, hi = c["window_months"]
                if c["signal"] not in f["signals"]:
                    fail("I05", f"{name} has a clock for {c['signal']}, which the family doesn't list")
                if lo > hi:
                    fail("I06", f"{name} {c['signal']} window {lo}..{hi} ends before it starts")
                entry = registry.get(c["signal"], {})
                if c["status"] == "calibrated":
                    if entry.get("status") != "calibrated":
                        fail("I07", f"{name} calls its {c['signal']} clock calibrated, but the registry says {entry.get('status')}")
                    lag = entry.get("lag", {})
                    frozen = tuple(lag["iqr_months"]) if "iqr_months" in lag else None
                    if frozen and (lo, hi) != frozen:
                        fail("I07", f"{name} {c['signal']} window {lo}..{hi} differs from the registry's frozen {frozen[0]}..{frozen[1]}")
        for route in ("none", "framework", "dps"):
            if p["buying_route"][route]["loop_to"] == "expiry" and not fams["expiry"]["used"]:
                fail("I08", f"{pid}: the {route} route loops back to expiry, but expiry isn't used, so the loop has nowhere to go")
    if ind["status"] == "draft" and not ind["customer_questions"]:
        fail("I10", "a draft must list the questions to ask the customer")
    return out


def load_profiles(directory: str) -> dict:
    profiles = {}
    for p in glob.glob(os.path.join(directory, "supplier_profile*.yaml")):
        with open(p) as f:
            prof = yaml.safe_load(f)
        profiles[prof["id"]] = prof
    return profiles


# ---------- case checks ----------

def verify_case(case: dict, ctx: Context) -> list[Finding]:
    F: list[Finding] = []

    def fail(code, msg): F.append(Finding("FAIL", code, msg))
    def warn(code, msg): F.append(Finding("WARN", code, msg))

    # C01 schema
    errors = sorted(jsonschema.Draft202012Validator(ctx.schema).iter_errors(case), key=lambda e: list(e.path))
    for e in errors[:10]:
        fail("C01", f"schema: {'/'.join(map(str, e.path)) or '(root)'}: {e.message[:140]}")
    if errors:
        return F  # later checks assume a valid shape

    split = case.get("split")
    if split is None:
        warn("C15", "no 'split' set; the case can't be placed in train/test/worked_example/live")

    ev = {e["id"]: e for e in case["evidence"]}
    sig = {s["id"]: s for s in case["signals"]}
    pre = {p["id"]: p for p in case["predictions"]}

    # C02 unique ids and resolvable references
    all_ids = [e["id"] for e in case["evidence"]] + [s["id"] for s in case["signals"]] + [p["id"] for p in case["predictions"]]
    dupes = {i for i in all_ids if all_ids.count(i) > 1}
    for i in sorted(dupes):
        fail("C02", f"id {i} is used more than once")
    for m in case["project"]["milestones"]:
        for i in m["evidence_ids"]:
            if i not in ev:
                fail("C02", f"milestone {m['stage']} cites unknown evidence {i}")
    for s in case["signals"]:
        for i in s["evidence_ids"]:
            if i not in ev:
                fail("C02", f"signal {s['id']} cites unknown evidence {i}")
    for p in case["predictions"]:
        for i in p["signal_ids"]:
            if i not in sig:
                fail("C02", f"prediction {p['id']} cites unknown signal {i}")
    for o in case.get("outcomes", []):
        if o["prediction_id"] not in pre:
            fail("C02", f"outcome cites unknown prediction {o['prediction_id']}")
    if any(f.code == "C02" for f in F):
        return F

    # C03 signal types exist in the registry
    for s in case["signals"]:
        for t in [s["signal_type"], *s.get("modifiers", [])]:
            if t not in ctx.registry:
                fail("C03", f"signal {s['id']} uses {t}, which is not in signal_types.yaml")

    # C04 knowable_at is the latest cited evidence date
    for s in case["signals"]:
        latest = max(ev[i]["published_at"] for i in s["evidence_ids"])
        if s["knowable_at"] != latest:
            fail("C04", f"signal {s['id']} knowable_at {s['knowable_at']} != latest cited evidence {latest}")

    # C05 evidence was retrieved after it was published; excerpt present
    for e in case["evidence"]:
        if d(e["retrieved_at"]) < d(e["published_at"]):
            fail("C05", f"evidence {e['id']} retrieved {e['retrieved_at']} before it was published {e['published_at']}")
        if len(e["excerpt"].strip()) < 10:
            fail("C05", f"evidence {e['id']} has no usable excerpt")

    for p in case["predictions"]:
        made = d(p["made_as_of"])
        used_sig = [sig[i] for i in p["signal_ids"]]
        used_ev = {i for s in used_sig for i in s["evidence_ids"]}

        # C06 no evidence from the future
        for s in used_sig:
            if d(s["knowable_at"]) > made:
                fail("C06", f"prediction {p['id']} (as of {p['made_as_of']}) uses signal {s['id']} knowable only from {s['knowable_at']}")

        # C07 proof-grade dates for held-out cases
        for i in sorted(used_ev):
            if ev[i]["date_basis"] not in PROOF_DATE_BASES:
                msg = f"prediction {p['id']} relies on {i}, dated by '{ev[i]['date_basis']}' (needs in_document, archive_snapshot or official_register)"
                (fail if split == "test" else warn)("C07", msg)

        # C08 window rule names a signal the prediction actually uses
        parsed = parse_basis(p["window_basis"])
        types_used = {s["signal_type"] for s in used_sig}
        if not parsed:
            fail("C08", f"prediction {p['id']} window_basis {p['window_basis']!r} can't be parsed as 'STnn: ... +/- a..b months'")
        else:
            st, sign, lo, hi = parsed
            if st not in types_used:
                fail("C08", f"prediction {p['id']} window uses {st}, but none of its signals is {st}")
            entry = ctx.registry.get(st, {})
            if entry.get("status") == "hypothesis":
                (fail if split == "test" else warn)("C08", f"prediction {p['id']} window comes from {st}, which is still a hypothesis")
            country = case["project"]["buyer"].get("country")
            cpv = p["expected"]["cpv_division"]
            frozen = registry_window(entry, sign, country, cpv)
            if frozen is None:
                warn("C10", f"registry {st} has no numeric lag; window {lo}..{hi} can't be checked against it")
            elif (lo, hi) != frozen and (lo, hi) in superseded_windows(entry, sign, country, cpv):
                warn("C10", f"prediction {p['id']} uses {lo}..{hi} months, a superseded {st} window (now {frozen[0]}..{frozen[1]}); "
                            "kept as history: its frozen test refers to the window it was made with")
            elif (lo, hi) != frozen:
                fail("C10", f"prediction {p['id']} uses {lo}..{hi} months, but the registry's frozen {st} lag is {frozen[0]}..{frozen[1]}"
                                      + (f" (override for buyers in {country})" if frozen != registry_window(entry, sign) else ""))

            # C10 recompute the window from its anchor
            if sign > 0:
                anchor = max(d(s["knowable_at"]) for s in used_sig if s["signal_type"] == st) if st in types_used else None
                exp = (add_months(anchor, lo), add_months(anchor, hi)) if anchor else None
            else:
                comps = [m for m in case["project"]["milestones"] if m["stage"] == "expected_completion"
                         and all(d(ev[i]["published_at"]) <= made for i in m["evidence_ids"])]
                anchor = d(max(comps, key=lambda m: max(ev[i]["published_at"] for i in m["evidence_ids"]))["date"]) if comps else None
                exp = (add_months(anchor, -hi), add_months(anchor, -lo)) if anchor else None
                if not comps:
                    fail("C10", f"prediction {p['id']} counts back from completion, but no expected_completion milestone was known by {p['made_as_of']}")
            if exp:
                ge, gl = d(p["window"]["earliest"]), d(p["window"]["latest"])
                if abs((ge - exp[0]).days) > DATE_TOLERANCE_DAYS or abs((gl - exp[1]).days) > DATE_TOLERANCE_DAYS:
                    fail("C10", f"prediction {p['id']} window {ge}..{gl} doesn't match its rule ({exp[0]}..{exp[1]})")

        # C09 window sanity
        if d(p["window"]["earliest"]) > d(p["window"]["latest"]):
            fail("C09", f"prediction {p['id']} window ends before it starts")
        if d(p["window"]["latest"]) < made:
            fail("C09", f"prediction {p['id']} window closed before the prediction was made")

        # C14 triage lights follow the rule
        for t in p.get("triage", []):
            prof = ctx.profiles.get(t["supplier_profile"])
            if not prof:
                warn("C14", f"triage on {p['id']} uses unknown supplier profile {t['supplier_profile']}")
                continue
            expected = triage_light(case, p, t, prof)
            if expected != t["light"]:
                fail("C14", f"triage {p['id']} as of {t['as_of']} says {t['light']}, the rule gives {expected}")

    # C11 outcomes scored honestly
    for o in case.get("outcomes", []):
        p = pre[o["prediction_id"]]
        lo_w, hi_w = d(p["window"]["earliest"]), d(p["window"]["latest"])
        status = o["status"]
        if status in ("hit", "hit_outside_window"):
            if "first_published_at" not in o or not o.get("matched_notice_refs"):
                fail("C11", f"outcome {o['prediction_id']} is {status} but names no matched notice or date")
                continue
            fp = d(o["first_published_at"])
            inside = lo_w <= fp <= hi_w
            if status == "hit" and not inside:
                fail("C11", f"outcome {o['prediction_id']} is 'hit' but {fp} is outside the window {lo_w}..{hi_w}")
            if status == "hit_outside_window" and inside:
                fail("C11", f"outcome {o['prediction_id']} is 'hit_outside_window' but {fp} is inside the window")
            if fp < d(p["made_as_of"]):
                fail("C11", f"outcome {o['prediction_id']} matched a tender published before the prediction was made")
            want = (fp - d(p["made_as_of"])).days
            if o.get("lead_days") is not None and o["lead_days"] != want:
                fail("C11", f"outcome {o['prediction_id']} lead_days {o['lead_days']} != {want} (first_published_at - made_as_of)")
        if status == "miss":
            if "checked_at" not in o or d(o["checked_at"]) <= hi_w:
                fail("C11", f"outcome {o['prediction_id']} is 'miss' before its window closed ({hi_w}); use 'open'")
        if status == "open" and "checked_at" in o and d(o["checked_at"]) > hi_w:
            warn("C11", f"outcome {o['prediction_id']} is still 'open' after its window closed ({hi_w})")
        if status == "covered_by_framework" and "ST09" not in {m for s in case["signals"] for m in [s["signal_type"], *s.get("modifiers", [])]}:
            fail("C11", f"outcome {o['prediction_id']} is 'covered_by_framework' but no ST09 signal documents the framework")
        # C13 human check
        if status in ("hit", "hit_outside_window") and not o.get("verified_by_human") and split in ("test", "worked_example"):
            warn("C13", f"outcome {o['prediction_id']} match not yet checked by a person")

    # C16 quotes are really in the source
    F.extend(check_quotes(case, split))

    # C12 dataset cross-check
    if ctx.dataset is not None:
        F.extend(check_against_dataset(case, ctx))
    return F


def _canon(s: str) -> str:
    """Compare text the way a reader would: same characters, any whitespace, typographic quotes and dashes unified."""
    s = unicodedata.normalize("NFC", s)
    s = s.translate(str.maketrans({"“": '"', "”": '"', "„": '"', "’": "'", "‘": "'",
                                   "–": "-", "—": "-", " ": " ", "­": ""}))
    return re.sub(r"\s+", " ", s).strip()


def quote_in(quote: str, source: str) -> bool:
    """Every piece of the quote between '...' ellipses must appear verbatim, in order."""
    pos = 0
    for piece in re.split(r"\s*(?:\.\.\.|…)\s*", _canon(quote)):
        if not piece:
            continue
        i = source.find(piece, pos)
        if i < 0:
            return False
        pos = i + len(piece)
    return True


def check_quotes(case: dict, split) -> list[Finding]:
    F = []
    for e in case["evidence"]:
        if e["retrieved_via"] in ("viran_dataset", "ted_api"):
            continue  # register rows, checked by C12
        snap = e.get("snapshot")
        if not snap:
            F.append(Finding("FAIL" if split == "test" else "WARN", "C16",
                             f"evidence {e['id']} has no saved snapshot, so its quotes can't be checked"))
            continue
        path = snap if os.path.isabs(snap) else os.path.join(ROOT, snap)
        if not os.path.exists(path):
            F.append(Finding("FAIL", "C16", f"evidence {e['id']} snapshot {snap} is missing"))
            continue
        with open(path) as fh:
            source = _canon(fh.read())
        quotes = [("excerpt", e["excerpt"])] + [(f"fact {f['key']}", f["quote"]) for f in e.get("facts", []) if f.get("quote")]
        for label, q in quotes:
            if not quote_in(q, source):
                F.append(Finding("FAIL", "C16", f"evidence {e['id']} {label}: quote not found in source: {q[:90]!r}"))
        # C17 a money value must be stated in its own quote
        for f in e.get("facts", []):
            if f["key"] in ("budget_eur", "funding_eur") and f.get("quote"):
                want = _first_number(str(f["value"]))
                if want and not any(abs(n - want) <= 0.01 * want for n in amounts(f["quote"])):
                    F.append(Finding("WARN", "C17", f"evidence {e['id']} {f['key']} {f['value']}: the number isn't in its quote {f['quote'][:70]!r}"))
    return F


_MULT = {"miljoonaa": 1e6, "milj": 1e6, "million": 1e6, "millionen": 1e6, "milhões": 1e6, "m€": 1e6, "me": 1e6, "meur": 1e6,
         "tuhatta": 1e3, "k€": 1e3, "mrd": 1e9, "miljardia": 1e9}
_WORDS = {"yksi": 1, "kaksi": 2, "kolme": 3, "neljä": 4, "viisi": 5, "kuusi": 6, "seitsemän": 7, "kahdeksan": 8, "yhdeksän": 9, "kymmenen": 10}


def _first_number(s: str):
    m = re.search(r"\d[\d\s.,]*", s)
    if not m:
        return None
    t = re.sub(r"\s", "", m.group())
    t = t.replace(",", ".") if t.count(",") == 1 and t.count(".") == 0 else t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def amounts(text: str) -> list[float]:
    """Money amounts written in a quote: '4,8 miljoonaa', '9,95 Me', '14 815 000 €', 'viisi miljoonaa'."""
    out = []
    for m in re.finditer(r"(\d{1,3}(?:[  .]\d{3})+|\d+(?:[.,]\d+)?|\b(?:%s)\b)\s*(%s)?" % ("|".join(_WORDS), "|".join(map(re.escape, _MULT))),
                         text.lower()):
        raw, mult = m.group(1), m.group(2)
        val = _WORDS.get(raw) or _first_number(re.sub(r"[  .](?=\d{3}\b)", "", raw))
        if val is not None:
            out.append(val * _MULT.get(mult or "", 1))
    return out


def triage_light(case: dict, p: dict, t: dict, prof: dict) -> str:
    as_of = d(t["as_of"])
    nuts = case["project"]["buyer"].get("nuts", case["project"]["buyer"]["country"])
    if p["expected"]["cpv_division"] not in prof["cpv_divisions"]:
        return "red"
    if not any(nuts.startswith(r) for r in prof["regions"]):
        return "red"
    if d(p["window"]["latest"]) < as_of:
        return "red"      # window closed: too late to shape the spec
    rng = prof["runway_months"]
    # Green once the window opens within the runway, and for as long as it stays open: an open window with
    # no call yet is the moment to act, not a reason to give up.
    if (STAGE_ORDER.index(t["stage_level"]) >= STAGE_ORDER.index(prof["min_stage_for_green"])
            and "expected_call" in t
            and months_between(as_of, d(t["expected_call"])) <= rng["max"]):
        return "green"
    return "yellow"


HILMA_REF = re.compile(r"^hilma:FI:(\d+)_(\d{4})(\d{2})(\d{2})$")


def offline_notice(case: dict, ref: str):
    """A matched Hilma notice that is not in the dataset can still be proven from a saved Hilma API snapshot.

    The case must hold an evidence record for it (retrieved_via 'manual', source_type 'procurement_notice', a snapshot
    written from the API's eForms XML). Its notice id, Helsinki publication date and CPV codes are read from the snapshot,
    and the date must equal the ref's date suffix and the evidence's published_at. Returns {date, cpvs, title, snapshot}
    on success, or a string saying what is missing (the caller turns that into a FAIL).
    """
    m = HILMA_REF.match(ref)
    if not m:
        return "only 'hilma:FI:<id>_<yyyymmdd>' refs can be proven from a snapshot"
    nid, ymd = m.group(1), m.group(2) + m.group(3) + m.group(4)
    for e in case["evidence"]:
        snap = e.get("snapshot")
        if e["retrieved_via"] != "manual" or e["source_type"] != "procurement_notice" or not snap:
            continue
        path = snap if os.path.isabs(snap) else os.path.join(ROOT, snap)
        if not os.path.exists(path):
            continue
        with open(path) as fh:
            text = fh.read()
        if not re.search(rf"^Hilma notice id: {nid}$", text, re.M):
            continue
        pm = re.search(r"^Published \(Helsinki date\): (\d{4}-\d{2}-\d{2})$", text, re.M)
        if not pm:
            return f"snapshot {snap} states no publication date"
        if pm.group(1).replace("-", "") != ymd or pm.group(1) != e["published_at"]:
            return f"snapshot {snap} says published {pm.group(1)}, but the ref says {ymd} and the evidence says {e['published_at']}"
        if _canon(e["title"]) not in _canon(text):
            return f"evidence title {e['title']!r} is not in snapshot {snap}"
        cpvs = re.findall(r"^ItemClassificationCode \[cpv\]: (\d{8})$", text, re.M)
        return {"date": d(pm.group(1)), "cpvs": cpvs, "title": e["title"], "snapshot": snap}
    return "no evidence record with a saved Hilma API snapshot proves it"


def check_against_dataset(case: dict, ctx: Context) -> list[Finding]:
    F = []
    con = ctx.dataset
    aliases = [norm(a) for a in case["project"]["aliases"]]
    pre = {p["id"]: p for p in case["predictions"]}

    def lookup(ref):
        return con.execute(
            "select published_at, title, cpv_codes, country from notices where notice_ref = ? and notice_type is not null", [ref]
        ).fetchall()

    for o in case.get("outcomes", []):
        refs = o.get("matched_notice_refs", [])
        if not refs:
            continue
        p = pre[o["prediction_id"]]
        dates, cpv_ok, alias_ok = [], False, False
        for ref in refs:
            rows = lookup(ref)
            if not rows:
                off = offline_notice(case, ref)
                if isinstance(off, str):
                    F.append(Finding("FAIL", "C12", f"outcome {o['prediction_id']}: {ref} is not in the dataset and {off}"))
                    continue
                F.append(Finding("WARN", "C12", f"outcome {o['prediction_id']}: {ref} is not in the dataset (a sample); "
                                 f"date, CPV and title were checked against the saved Hilma API snapshot {off['snapshot']}"))
                dates.append(off["date"])
                cpv_ok = cpv_ok or any(c.startswith(p["expected"]["cpv_division"]) for c in off["cpvs"])
                alias_ok = alias_ok or any(a and a in norm(off["title"]) for a in aliases)
                continue
            ts, title, cpvs, country = rows[0]
            dates.append(local_date(ts, country))
            if any(c.startswith(p["expected"]["cpv_division"]) for c in (cpvs or [])):
                cpv_ok = True
            if any(a and a in norm(title or "") for a in aliases):
                alias_ok = True
        if dates and "first_published_at" in o and min(dates) != d(o["first_published_at"]):
            F.append(Finding("FAIL", "C12", f"outcome {o['prediction_id']}: first_published_at {o['first_published_at']} but earliest matched notice is {min(dates)}"))
        if dates and not cpv_ok:
            F.append(Finding("FAIL", "C12", f"outcome {o['prediction_id']}: no matched notice has CPV division {p['expected']['cpv_division']}"))
        if dates and o.get("match_method") == "alias_in_title" and not alias_ok:
            F.append(Finding("FAIL", "C12", f"outcome {o['prediction_id']}: match_method is alias_in_title but no matched title contains a project alias"))

    for e in case["evidence"]:
        if e["retrieved_via"] != "viran_dataset":
            continue
        m = re.search(r"notice_ref\s+(\S+?),", e["excerpt"])
        if not m:
            F.append(Finding("WARN", "C12", f"evidence {e['id']} comes from the dataset but its excerpt names no notice_ref"))
            continue
        rows = lookup(m.group(1))
        if not rows:
            F.append(Finding("FAIL", "C12", f"evidence {e['id']}: {m.group(1)} is not in the dataset"))
        elif local_date(rows[0][0], rows[0][3]) != d(e["published_at"]):
            F.append(Finding("FAIL", "C12", f"evidence {e['id']}: published_at {e['published_at']} but the dataset says {local_date(rows[0][0], rows[0][3])}"))
    return F


# ---------- scorecard ----------

def scorecard(cases: list[dict]) -> str:
    test = [c for c in cases if c.get("split") == "test"]
    if not test:
        return "Scorecard: no 'test' cases yet. Worked examples and training cases are never scored."
    counts, leads = {}, []
    for c in test:
        for o in c.get("outcomes", []):
            counts[o["status"]] = counts.get(o["status"], 0) + 1
            if o["status"] == "hit" and o.get("lead_days") is not None:
                leads.append(o["lead_days"])
    decided = counts.get("hit", 0) + counts.get("hit_outside_window", 0) + counts.get("miss", 0)
    lines = [f"Scorecard (test split only, {len(test)} cases): " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))]
    if decided:
        lines.append(f"  hit rate {counts.get('hit', 0)}/{decided} decided predictions")
    if leads:
        leads.sort()
        lines.append(f"  median lead time for hits: {leads[len(leads) // 2]} days")
    return "\n".join(lines)


# ---------- main ----------

def build_context(dataset_path: str | None) -> Context:
    with open(SCHEMA_PATH) as f:
        schema = json.load(f)
    with open(REGISTRY_PATH) as f:
        registry = yaml.safe_load(f)
    con = None
    if dataset_path:
        import duckdb
        con = duckdb.connect()
        con.execute(f"create view notices as select * from read_parquet('{dataset_path}')")
    return Context(schema=schema, registry=registry, profiles=load_profiles(PROFILE_DIR), dataset=con)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--dataset", help="path to notices.parquet for the C12 cross-check")
    args = ap.parse_args(argv)

    ctx = build_context(args.dataset)
    files = args.files or sorted(p for g in DEFAULT_GLOBS for p in glob.glob(g))
    total_fail = total_warn = 0

    reg = check_registry(ctx.registry)
    print(f"signal_types.yaml  ({len(ctx.registry)} signal types)")
    for f in reg:
        print(f)
    print("  PASS" if not reg else "")
    total_fail += sum(f.level == "FAIL" for f in reg)
    total_warn += sum(f.level == "WARN" for f in reg)

    with open(INDUSTRY_SCHEMA_PATH) as fh:
        ind_schema = json.load(fh)
    with open(POSITIONS_PATH) as fh:
        positions = yaml.safe_load(fh)
    for path in sorted(glob.glob(os.path.join(ROOT, "industries", "*.yaml"))):
        if path == POSITIONS_PATH:
            continue
        with open(path) as fh:
            ind = yaml.safe_load(fh)
        fs = check_industry(ind, ctx.registry, positions, ind_schema)
        print(f"{os.path.relpath(path, ROOT)}  [{ind.get('status')}]")
        for f in fs:
            print(f)
        if not any(f.level == "FAIL" for f in fs):
            print("  PASS" + (f" ({len(fs)} warnings)" if fs else ""))
        total_fail += sum(f.level == "FAIL" for f in fs)
        total_warn += sum(f.level == "WARN" for f in fs)

    cases = []
    for path in files:
        with open(path) as fh:
            case = json.load(fh)
        if not isinstance(case, dict) or "project" not in case:   # a table of worked cases, not a case file in the checked format
            print(f"{os.path.relpath(path, ROOT)}  [skipped: a table of worked cases, not a case file]")
            continue
        cases.append(case)
        findings = verify_case(case, ctx)
        print(f"{os.path.relpath(path, ROOT)}  [{case.get('split', 'no split')}]")
        for f in findings:
            print(f)
        if not any(f.level == "FAIL" for f in findings):
            print("  PASS" + (f" ({sum(f.level == 'WARN' for f in findings)} warnings)" if findings else ""))
        total_fail += sum(f.level == "FAIL" for f in findings)
        total_warn += sum(f.level == "WARN" for f in findings)

    print()
    print(scorecard(cases))
    print(f"\n{len(files)} case files: {total_fail} failures, {total_warn} warnings")
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
