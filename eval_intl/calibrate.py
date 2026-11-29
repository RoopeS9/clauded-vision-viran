"""Calibrate the timing window from PRACTICE countries only (fixed formula, no hand-set numbers).

Per family, from practice named calls (frozen matcher: MATCH_FIELD) (anchor-call pairs, lag = months from the anchor's award-notice
publication to the call's publication, inside the protocol outcome window -12 .. +72):
  quantiles p10/p25/p50/p75/p90 (linear interpolation) with n;
  primary window W = [p10, p90]; secondary W50 = [p25, p75];
  placebo windows = W shifted by -24 and +24 months (the same width, on the same units).
Rules fixed here and used by run_exam.py:
  - The truth for an anchor is its named calls in the outcome window [-12, +72] months (capped at 2026-11-28). Placebo
    windows are intersected with that outcome window like W; their effective width is recorded.
  - Anchor-level metric: an anchor counts only if W ends before the data cap (anchor + W_end <= 2026-11-28), so a
    missing call cannot be an unobserved one. Call-level metrics use every named call of every exam anchor.
Usage: python -m eval_intl.calibrate   (writes eval_intl/windows.json)
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = "2026-11-28"
OUTCOME_WINDOW = (-12.0, 72.0)
PLACEBO_SHIFT = 24.0
QS = (0.10, 0.25, 0.50, 0.75, 0.90)
MATCH_FIELD = "named_readable"   # the frozen matcher's flag in outcomes_*.json (strict failed the precision gate)
TOKEN_FIELD = "matched_token_readable"


def quantile(xs, q):
    """Linear-interpolation quantile (numpy 'linear', R type 7)."""
    xs = sorted(xs)
    if not xs:
        raise ValueError("no data")
    k = (len(xs) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def clip(w, lo=OUTCOME_WINDOW[0], hi=OUTCOME_WINDOW[1]):
    a, b = max(w[0], lo), min(w[1], hi)
    return [round(a, 2), round(b, 2)] if a < b else None


def windows_from_lags(lags):
    qs = {f"p{int(q * 100)}": round(quantile(lags, q), 2) for q in QS}
    W = [qs["p10"], qs["p90"]]
    W50 = [qs["p25"], qs["p75"]]
    placebo = {"minus24": [round(W[0] - PLACEBO_SHIFT, 2), round(W[1] - PLACEBO_SHIFT, 2)],
               "plus24": [round(W[0] + PLACEBO_SHIFT, 2), round(W[1] + PLACEBO_SHIFT, 2)]}
    placebo50 = {"minus24": [round(W50[0] - PLACEBO_SHIFT, 2), round(W50[1] - PLACEBO_SHIFT, 2)],
                 "plus24": [round(W50[0] + PLACEBO_SHIFT, 2), round(W50[1] + PLACEBO_SHIFT, 2)]}
    eff = {k: clip(v) for k, v in placebo.items()}
    return {"n": len(lags), "quantiles": qs, "W": W, "W50": W50, "placebo": placebo, "placebo_W50": placebo50,
            "placebo_effective": eff, "placebo_W50_effective": {k: clip(v) for k, v in placebo50.items()},
            "W_effective": clip(W)}


def calibrate(anchors, outcomes, field=MATCH_FIELD):
    fam_of = {a["anchor_id"]: a["family"] for a in anchors if a["split"] == "practice"}
    out = {"rule": __doc__.strip().split("Usage:")[0].strip(), "match_field": field, "token_field": TOKEN_FIELD, "cap": CAP,
           "outcome_window": list(OUTCOME_WINDOW), "families": {}}
    for fam in ("health", "lab"):
        lags = [o["lag_months"] for o in outcomes
                if o.get(field) and fam_of.get(o["anchor_id"]) == fam
                and OUTCOME_WINDOW[0] <= o["lag_months"] <= OUTCOME_WINDOW[1]]
        n_anchors = sum(1 for a in anchors if a["split"] == "practice" and a["family"] == fam)
        exam_anchors = sum(1 for a in anchors if a["split"] == "exam" and a["family"] == fam)
        d = {"practice_anchors": n_anchors, "exam_anchors": exam_anchors, "named_calls": len(lags)}
        if len(lags) >= 5:
            d.update(windows_from_lags(lags))
        rate = len(lags) / max(1, n_anchors)
        d["expected_exam_named_calls"] = round(exam_anchors * rate, 1)
        d["powered"] = d["expected_exam_named_calls"] >= 30
        out["families"][fam] = d
    return out


def main():
    anchors = json.load(open(os.path.join(HERE, "anchors.json")))
    outcomes = json.load(open(os.path.join(HERE, "outcomes_practice.json")))
    w = calibrate(anchors, outcomes)
    with open(os.path.join(HERE, "windows.json"), "w") as f:
        json.dump(w, f, indent=1)
    for fam, d in w["families"].items():
        print(fam, {k: d.get(k) for k in ("named_calls", "quantiles", "W", "W50", "expected_exam_named_calls", "powered")})


if __name__ == "__main__":
    sys.exit(main())
