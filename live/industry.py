"""Industry playbooks as the live page needs them: industries/<id>.yaml -> a small, validated config.

The page reads two blocks of the yaml (both optional in schema/industry.schema.json, required by onboard_industry.py):

  live:            what the pipeline needs to run for this industry
    label                    noun used in the page text ("furniture", "lab equipment")
    title                    name in the selector
    status                   optional: overrides the playbook's status on the page (a playbook can be 'reviewed' while its
                             live use has not been)
    predicted_cpv_division   CPV division passed to verify.registry_window and the light rule ("39")
    route_cpv                CPV prefix handed to buying_route.check ("39")
    buyer_country            ISO country: picks the registry's lag.by_country override (only if its cpv_divisions match)
    completion_signal        registry entry whose lag times a completion/opening anchor (ST02)
    construction_signal      registry entry whose lag times a construction notice (ST01)
    profile_path | profile   the supplier profile the light rule (verify.triage_light) reads, as a repo path or inline
    draft_notice             optional text for the banner of a draft playbook
  product_match:   the product filter (same keys as eval_v3.pipeline.industry_match): cpv_prefixes, cpv_is_enough,
                   exclude_cpv_prefixes, title_words, exclude_title_words

The window itself is never in the yaml: the lag comes from the frozen registry (schema/signal_types.yaml), so a playbook
cannot move a window that verify.py checks. A draft industry only changes which registry lag, CPV and profile are used,
and shows a notice; it never touches the furniture path.

TODO: eval_v3/pipeline.py has product_match(n, industry) reading a `match:` block of the same yaml, for the route-v2 evaluation
(indoor loose furniture). The live page keeps buying_route.is_product's rule for furniture (CPV 391* or a furniture word), which
is a different filter, so it reads `product_match:` here. Merge the two blocks once the evaluation's rule is frozen.
"""
from __future__ import annotations

import functools
import os
import re

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INDUSTRY_DIR = os.path.join(ROOT, "industries")
DEFAULT_INDUSTRY = "furniture"
DRAFT_NOTICE = ("Draft playbook: hypothesis clocks. A person has not reviewed this industry yet, so its windows are starting points "
                "to check, not calibrated predictions.")

# every field the page and pipeline read; onboard_industry.py validates a new yaml against this list
LIVE_REQUIRED = ("label", "title", "predicted_cpv_division", "route_cpv", "buyer_country", "completion_signal", "construction_signal")
PROFILE_REQUIRED = ("id", "name", "cpv_divisions", "regions", "runway_months", "min_stage_for_green")
PRODUCT_MATCH_KEYS = ("cpv_prefixes", "cpv_is_enough", "exclude_cpv_prefixes", "title_words", "exclude_title_words")


class UnknownIndustry(ValueError):
    pass


def _path(industry: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]*", industry or ""):
        raise UnknownIndustry(f"bad industry id {industry!r}")
    return os.path.join(INDUSTRY_DIR, f"{industry}.yaml")


@functools.lru_cache(maxsize=None)
def _load(industry: str) -> dict:
    path = _path(industry)
    if not os.path.exists(path):
        raise UnknownIndustry(f"no industries/{industry}.yaml")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_industry(industry: str | dict) -> dict:
    """The whole playbook yaml (a dict passes through, so tests and onboarding can validate an unsaved draft)."""
    return industry if isinstance(industry, dict) else _load(industry)


def missing_live_fields(ind: dict) -> list[str]:
    """What the live page needs that this playbook lacks (empty list = ready). Used by the page's industry list and by onboarding."""
    out = []
    live = ind.get("live")
    if not isinstance(live, dict):
        return ["live"]
    out += [f"live.{k}" for k in LIVE_REQUIRED if not live.get(k)]
    if not (live.get("profile_path") or live.get("profile")):
        out.append("live.profile_path or live.profile")
    elif live.get("profile"):
        out += [f"live.profile.{k}" for k in PROFILE_REQUIRED if live["profile"].get(k) in (None, "", [])]
    pm = ind.get("product_match")
    if not isinstance(pm, dict):
        out.append("product_match")
    else:
        if not (pm.get("cpv_prefixes") or pm.get("title_words")):
            out.append("product_match.cpv_prefixes or product_match.title_words")
        out += [f"product_match.{k}" for k in pm if k not in PRODUCT_MATCH_KEYS]
    return out


def live_config(industry: str | dict) -> dict:
    ind = load_industry(industry)
    miss = missing_live_fields(ind)
    if miss:
        raise UnknownIndustry(f"industry {ind.get('id')!r} is not ready for the live page; missing: " + ", ".join(miss))
    cfg = dict(ind["live"])
    cfg["id"] = ind["id"]
    cfg["name"] = ind["name"]
    cfg["status"] = cfg.get("status") or ind["status"]
    return cfg


def load_profile(industry: str | dict) -> dict:
    cfg = live_config(industry)
    if cfg.get("profile"):
        return dict(cfg["profile"])
    with open(os.path.join(ROOT, cfg["profile_path"]), encoding="utf-8") as f:
        return yaml.safe_load(f)


def public_info(industry: str | dict) -> dict:
    """The small block the result carries so the page can say which playbook it used."""
    cfg = live_config(industry)
    draft = cfg["status"] != "reviewed"
    out = {"id": cfg["id"], "name": cfg["name"], "title": cfg["title"], "label": cfg["label"], "status": cfg["status"],
           "cpv": cfg["predicted_cpv_division"]}
    if draft:
        out["notice"] = cfg.get("draft_notice") or DRAFT_NOTICE
    return out


def list_industries() -> list[dict]:
    """Industries the page can offer: those whose yaml has everything it needs, furniture first."""
    out = []
    for name in sorted(os.listdir(INDUSTRY_DIR)):
        if not name.endswith(".yaml"):
            continue
        iid = name[:-5]
        try:
            ind = _load(iid)
        except Exception:
            continue
        if not isinstance(ind, dict) or ind.get("id") != iid or missing_live_fields(ind):
            continue
        out.append(public_info(iid))
    out.sort(key=lambda i: (i["id"] != DEFAULT_INDUSTRY, i["status"] != "reviewed", i["title"]))
    return out


# ---------- the product filter ----------

@functools.lru_cache(maxsize=None)
def _compiled(industry: str) -> dict:
    m = _load(industry).get("product_match") or {}
    rx = lambda words: re.compile("|".join(words), re.I) if words else None   # noqa: E731
    return {"cpv": tuple(str(c) for c in m.get("cpv_prefixes") or ()), "cpv_is_enough": bool(m.get("cpv_is_enough", True)),
            "xcpv": tuple(str(c) for c in m.get("exclude_cpv_prefixes") or ()),
            "title": rx(m.get("title_words")), "xtitle": rx(m.get("exclude_title_words"))}


def product_match(n: dict, industry: str = DEFAULT_INDUSTRY) -> bool:
    """Is this Hilma notice about the industry's product? An excluded title word or CPV prefix says no; otherwise a title word
    or (when cpv_is_enough) a CPV code under cpv_prefixes says yes. For furniture this is exactly buying_route.is_product."""
    m = _compiled(industry)
    title = n.get("titleFi") or ""
    codes = str(n.get("cpvCodes") or "").split()
    if m["xtitle"] is not None and m["xtitle"].search(title):
        return False
    if m["xcpv"] and any(c.startswith(m["xcpv"]) for c in codes):
        return False
    if m["title"] is not None and m["title"].search(title):
        return True
    return bool(m["cpv_is_enough"] and m["cpv"] and any(c.startswith(m["cpv"]) for c in codes))
