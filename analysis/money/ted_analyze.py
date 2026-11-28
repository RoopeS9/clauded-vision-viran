"""Item 2d: EU cut of CPV 39* from TED: notices and stated total-value by year (EUR only), award notices (can-standard) vs contract notices (cn-standard).
Rule: values > EUR 50M per notice dropped as outliers/ceilings; non-EUR ignored."""
import json
from hilma import SCR
d = json.load(open(SCR + "ted_39.json"))
for k, rows in d.items():
    vals, drop, nov, noneur = [], [], 0, 0
    for r in rows:
        v = r.get("total-value"); cur = r.get("total-value-cur")
        if v in (None, "", []): nov += 1; continue
        v = float(v[0] if isinstance(v, list) else v); cur = cur[0] if isinstance(cur, list) and cur else cur
        if cur != "EUR": noneur += 1; continue
        (drop if v > 50e6 or v <= 0 else vals).append(v)
    fin = sum(1 for r in rows if "FIN" in (r.get("buyer-country") or []))
    print(k, "notices", len(rows), "with EUR value", len(vals), "EUR sum %.0f" % sum(vals), "dropped>50M", len(drop), "(%.0f)" % sum(drop), "no value", nov, "non-EUR", noneur, "FIN", fin)
