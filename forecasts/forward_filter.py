#!/usr/bin/env python3
"""A filter for the forward list's opening quotes, fitted on one hand-checked sample and tested on another.

Fixed here, committed before the test sample was labelled:
  Rule: drop a card when its opening quote is a contract period, a trade-work deadline or a duration, i.e. matches
        CONTRACT (below), case-insensitive. Fitted on the 30-card development sample (forecasts/FORWARD.md, "Read by hand"):
        it drops the 5 misses that are of this kind and none of the 24 right ones.
  Samples: forecasts/forward_cards.json shuffled with random.Random(29); development = cards 1-30 (already labelled),
        test = cards 31-50.
  Labels: forecasts/forward_handcheck.json, written by hand from the quote and its page: "right" if the quote states when this
        building opens, is completed or is taken into use; else "wrong". Test labels are committed before this script's test run.
  Report: precision (right / kept) before and after the filter on the test sample, and right cards dropped.

    python -m forecasts.forward_filter sample     # prints the test sample to label
    python -m forecasts.forward_filter test       # one run, after the labels are committed
"""
from __future__ import annotations

import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONTRACT = re.compile(r"sopimuskau|duration|start date|lvi-|sähkötyö|urakka-aika|valmistumisaika on \w+ kuukau", re.I)


def shuffled() -> list[dict]:
    d = json.load(open(os.path.join(HERE, "forward_cards.json")))
    random.Random(29).shuffle(d)
    return d


def keep(c: dict) -> bool:
    return not CONTRACT.search(c.get("quote") or "")


def main() -> int:
    d = shuffled()
    if sys.argv[1:] == ["sample"]:
        for i, c in enumerate(d[30:50], 31):
            print(i, c["unit_id"], "|", c["building"], "|", c["completion"], "|", c.get("quote"), "|", c.get("source_url"))
        return 0
    labels = json.load(open(os.path.join(HERE, "forward_handcheck.json")))
    out = {}
    for name, part in (("development", d[:30]), ("test", d[30:50])):
        lab = [(c, labels[c["unit_id"]]) for c in part]
        kept = [(c, l) for c, l in lab if keep(c)]
        out[name] = {"n": len(lab), "right_before": sum(l == "right" for _, l in lab), "kept": len(kept),
                     "right_after": sum(l == "right" for _, l in kept),
                     "right_dropped": [c["building"] for c, l in lab if l == "right" and not keep(c)],
                     "wrong_kept": [c["building"] for c, l in kept if l == "wrong"]}
    allkept = sum(keep(c) for c in d)
    out["whole_list"] = {"cards": len(d), "kept": allkept, "open_forecasts_kept": sum(keep(c) and c["status"].startswith("open") for c in d)}
    json.dump(out, open(os.path.join(HERE, "forward_filter_result.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
