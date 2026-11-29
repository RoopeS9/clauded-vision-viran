#!/usr/bin/env python3
"""Post hoc (not part of the protocol): do funded rows without a TED call appear on Poland's national portal (BZP)?

    python -m sources.forward_money.bzp_posthoc

For each funded row of the 10 March 2025 list that has no TED call naming its application number, find the hospital's notices on
ezamowienia.gov.pl (API /mo-board/api/v1/notice, filter OrganizationName = the first words of the list row), published
11 Mar 2025 .. 28 Nov 2026, and look for the row's application number in the notice text. Exact number match, as in the main test.
Written after the main result was known; reported next to it, never instead of it.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://ezamowienia.gov.pl/mo-board/api/v1/notice"
UA = "Mozilla/5.0 (X11; Linux x86_64) research-client"
NUM = re.compile(r"KPOD\.07\.02-IP\.10-(\d{4})/(\d{2})")
X = dt.date(2025, 3, 10)


def get(params: dict) -> list:
    url = API + "?" + urllib.parse.urlencode(params)
    r = subprocess.run(["curl", "-sS", "-m", "120", "--retry", "4", "--retry-all-errors", "--retry-delay", "3", "-A", UA, "-H", "Accept: application/json", url],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        return d if isinstance(d, list) else []
    except Exception:  # noqa: BLE001
        return []


def org_prefix(row_text: str) -> tuple[str, int]:
    words = row_text.split()
    for k in (9, 7, 6, 5, 4, 3):
        p = " ".join(words[:k])
        d = get({"NoticeType": "ContractNotice", "PublicationDateFrom": "2025-03-11", "PublicationDateTo": "2026-11-28", "PageSize": 5, "PageNumber": 1, "OrganizationName": p})
        if d:
            return p, k
    return "", 0


def main() -> None:
    res = json.load(open(os.path.join(HERE, "results.json")))
    miss = [r for r in res if r["group"] == "F" and not r["calls"]]
    out = []
    for i, r in enumerate(miss):
        p, k = org_prefix(r["row_text"])
        rec = {"application": r["application"], "org_prefix": p, "notices": 0, "first_bzp_call": None, "bzp_calls_naming_number": 0, "orgs": []}
        if p:
            page, hits, orgs = 1, [], set()
            while page <= 12:
                d = get({"NoticeType": "ContractNotice", "PublicationDateFrom": "2025-03-11", "PublicationDateTo": "2026-11-28", "PageSize": 100, "PageNumber": page, "OrganizationName": p})
                for n in d:
                    rec["notices"] += 1
                    orgs.add(n.get("organizationName", "")[:60])
                    if any(m.group(0) == r["application"] for m in NUM.finditer(n.get("htmlBody") or "")):
                        hits.append((n["publicationDate"][:10], n.get("noticeNumber"), (n.get("orderObject") or "")[:120].replace("\n", " "), (n.get("cpvCode") or "")[:10]))
                if len(d) < 100:
                    break
                page += 1
            hits.sort()
            rec.update(orgs=sorted(orgs)[:4], bzp_calls_naming_number=len(hits), first_bzp_call=hits[0][0] if hits else None,
                       first_title=hits[0][2] if hits else None, first_notice=hits[0][1] if hits else None, first_cpv=hits[0][3] if hits else None)
        out.append(rec)
        print(i + 1, len(miss), r["application"], "| prefix words", k, "| notices", rec["notices"], "| naming number", rec["bzp_calls_naming_number"], rec["first_bzp_call"] or "", flush=True)
        json.dump(out, open(os.path.join(HERE, "bzp_posthoc.json"), "w"), ensure_ascii=False, indent=1)
    found = [o for o in out if o["bzp_calls_naming_number"]]
    print("rows checked", len(out), "| hospital found on BZP", sum(bool(o["org_prefix"]) for o in out), "| with a BZP call naming the number", len(found))


if __name__ == "__main__":
    main()
