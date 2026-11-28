#!/usr/bin/env python3
"""Fetch a public page, save a text snapshot, and extract one Evidence record with Claude.

The model only *reads*: it returns verbatim quotes and the facts they support.
Timing, triage and scoring stay in code. verify.py (check C16) later confirms
every quote really appears in the saved snapshot.

Usage:
    python extract_evidence.py URL --project "Valkean ruusun koulun laajennus" --buyer "Ikaalisten kaupunki" \
        --id ev_ika_city_page [--out cases/evidence/ev_ika_city_page.json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser

import anthropic
import jsonschema

ROOT = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT_DIR = os.path.join(ROOT, "cases", "sources")
MODEL = "claude-opus-5-5"
UA = "Mozilla/5.0 (compatible; pre-tender-research-prototype)"
MAX_CHARS = 60000  # long pages: we warn instead of silently cutting

# ---------- fetch & snapshot ----------

class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}
    BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "br", "tr", "section", "article", "time"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")
        if tag == "meta":
            a = dict(attrs)
            if a.get("property") in ("article:published_time", "og:updated_time") or a.get("name") in ("date", "pubdate"):
                self.parts.append(f"\n[meta {a.get('property') or a.get('name')}: {a.get('content')}]\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def page_text(raw: str) -> str:
    p = _Text()
    p.feed(raw)
    text = html.unescape("".join(p.parts))
    text = re.sub(r"[ \t ]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def fetch(url: str) -> tuple[str, str]:
    """Return (final_url, plain text). Handles HTML pages and PDFs (e.g. CloudNC council decisions)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fi,sv,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body, ctype, final = r.read(), r.headers.get_content_type(), r.geturl()
        charset = r.headers.get_content_charset() or "utf-8"
    if ctype == "application/pdf" or body[:5] == b"%PDF-":
        import io
        import pypdf
        pages = pypdf.PdfReader(io.BytesIO(body)).pages
        return final, "\n\n".join(f"--- page {i + 1} ---\n{p.extract_text() or ''}" for i, p in enumerate(pages))
    return final, page_text(body.decode(charset, errors="replace"))


def load_env() -> None:
    """Read KEY=value lines from .env next to this script (git-ignored), without overriding the environment."""
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def save_snapshot(url: str, text: str, retrieved: str) -> str:
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    name = hashlib.sha1(url.encode()).hexdigest()[:12] + ".txt"
    path = os.path.join(SNAPSHOT_DIR, name)
    with open(path, "w") as f:
        f.write(f"# url: {url}\n# retrieved_at: {retrieved}\n\n{text}\n")
    return os.path.relpath(path, ROOT)


# ---------- extraction ----------

FACT_KEYS = ["decision_date", "budget_eur", "funding_eur", "funding_program", "scope_item",
             "expected_completion", "contract_end", "stage_reached", "supplier", "other"]
STAGES = ["needs_identified", "political_decision", "project_release", "funding_secured", "design_contract",
          "permit", "construction_call", "construction_award", "groundbreaking", "topping_out",
          "expected_completion", "opening"]
SOURCE_TYPES = ["needs_assessment", "council_decision", "council_minutes", "budget_document", "eu_funding_record",
                "zoning_or_permit", "municipal_news", "local_news", "procurement_notice", "procurement_document",
                "award_decision_list", "other"]

OUTPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["about_project", "source_type", "title", "publisher", "language", "published_at",
                 "published_at_quote", "excerpt", "excerpt_en", "facts", "milestones"],
    "properties": {
        "about_project": {"type": "boolean"},
        "source_type": {"type": "string", "enum": SOURCE_TYPES},
        "title": {"type": "string"},
        "publisher": {"type": "string"},
        "language": {"type": "string"},
        "published_at": {"type": ["string", "null"]},
        "published_at_quote": {"type": ["string", "null"]},
        "excerpt": {"type": "string"},
        "excerpt_en": {"type": "string"},
        "facts": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["key", "value", "quote"],
            "properties": {"key": {"type": "string", "enum": FACT_KEYS}, "value": {"type": "string"}, "quote": {"type": "string"}}}},
        "milestones": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["stage", "date", "date_is_forecast", "quote"],
            "properties": {"stage": {"type": "string", "enum": STAGES}, "date": {"type": "string"},
                           "date_is_forecast": {"type": "boolean"}, "quote": {"type": "string"}}}},
    },
}

SYSTEM = """You read public documents about public building projects (schools, hospitals, fire stations and similar) \
and record what they say, for a system that predicts future public tenders. You never guess.

Rules:
- Every quote must be copied character for character from the document, in its original language. \
Copy a single sentence or clause; do not join pieces, translate, fix typos or change punctuation.
- Record only facts the document states. If something isn't stated, leave it out.
- published_at is the date the document itself was published, and only if the document shows it \
(a dateline, a "published" label, or a meta date). Give YYYY-MM-DD and quote where it appears. Otherwise null.
- Milestone dates: give YYYY-MM-DD. For a season or vague period, use the last day it could mean \
("syksyllä 2026" / "autumn 2026" -> 2026-11-30, "end of 2026" -> 2026-12-31, "spring 2027" -> 2027-05-31). \
Set date_is_forecast true when the document describes a plan rather than something that happened.
- excerpt is the one sentence that matters most for timing (usually the completion or start date).
- about_project is false if the document is not about the named project; then return empty facts and milestones."""


def extract(text: str, url: str, project: str, buyer: str) -> dict:
    client = anthropic.Anthropic()
    user = (f"Project: {project}\nBuyer: {buyer}\nSource URL: {url}\n\n"
            f"<document>\n{text}\n</document>\n\nExtract the evidence record.")
    resp = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"model declined: {resp.stop_details}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("output hit max_tokens; record incomplete")
    out = json.loads(next(b.text for b in resp.content if b.type == "text"))
    jsonschema.validate(out, OUTPUT_SCHEMA)
    return out


def to_evidence(ev_id: str, url: str, out: dict, snapshot: str, retrieved: str) -> dict:
    """Map the model's output onto the case-file Evidence shape. Dates the document doesn't show become 'inferred'."""
    published, basis = out["published_at"], "in_document"
    if not published or not out.get("published_at_quote"):
        published, basis = retrieved, "inferred"  # unknown: flagged so verify.py won't accept it as proof
    rec = {
        "id": ev_id,
        "source_type": out["source_type"],
        "url": url,
        "title": out["title"],
        "publisher": out["publisher"],
        "language": out["language"][:2].lower(),
        "published_at": published,
        "date_basis": basis,
        "retrieved_at": retrieved,
        "retrieved_via": "manual",
        "snapshot": snapshot,
        "excerpt": out["excerpt"],
        "excerpt_en": out["excerpt_en"],
        "facts": [{"key": f["key"], "value": f["value"], "quote": f["quote"]} for f in out["facts"]],
    }
    if out.get("published_at_quote"):
        rec["facts"].append({"key": "other", "value": f"published {published}", "quote": out["published_at_quote"]})
    return {"evidence": rec, "milestones": out["milestones"], "about_project": out["about_project"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--project", required=True)
    ap.add_argument("--buyer", required=True)
    ap.add_argument("--id", required=True, help="evidence id, e.g. ev_ika_city_page")
    ap.add_argument("--via", default="manual", choices=["parallel", "context_dev", "oxylabs", "manual"])
    ap.add_argument("--out")
    args = ap.parse_args(argv)

    load_env()
    retrieved = dt.date.today().isoformat()
    final_url, text = fetch(args.url)
    if len(text) > MAX_CHARS:
        print(f"WARNING: page text is {len(text)} chars; sending the first {MAX_CHARS}. Check nothing relevant was cut.", file=sys.stderr)
    snapshot = save_snapshot(final_url, text, retrieved)
    out = extract(text[:MAX_CHARS], final_url, args.project, args.buyer)
    result = to_evidence(args.id, final_url, out, snapshot, retrieved)
    result["evidence"]["retrieved_via"] = args.via

    js = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            f.write(js + "\n")
    print(js)
    return 0


if __name__ == "__main__":
    sys.exit(main())
