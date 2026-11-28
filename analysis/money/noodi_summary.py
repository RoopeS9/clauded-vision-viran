"""Item 1d: group the Noodi notices into packages (call + award sharing a contractFolderId) and print a markdown table + totals."""
import json, collections
d = json.load(open("noodi_notices.json"))
g = collections.OrderedDict()
for r in d:
    if r.get("legacy"): continue
    g.setdefault(r["contract_folder"], []).append(r)
rows, tot_award, tot_lot, n_aw = [], 0.0, 0.0, 0
for f, rs in g.items():
    call = next((r for r in rs if r["type"] == "call"), None); aw = next((r for r in rs if r["type"] == "award"), None)
    title = (aw or call)["title"]
    lots_val = sum(aw["lot_awards"]) if aw and aw["lot_awards"] else None
    atot = float(aw["award_total"]) if aw and aw["award_total"] else None
    bids = [b[1] for b in aw["bids"]] if aw else []
    codes = sorted({c for b in (aw["bids"] if aw else []) for c in b[2]})
    est = (call["est_text"][0].strip()[:90] if call and call.get("est_text") else "")
    rows.append((call["date"] if call else "", call["id"] if call else "", aw["date"] if aw else "", aw["id"] if aw else "", title, (call or aw)["cpv"], (call or aw).get("lots"), atot, lots_val, bids, codes))
    if atot: tot_award += atot; n_aw += 1
    if atot: tot_lot += lots_val if lots_val else atot
print("| Call (date, id) | Award (date, id) | Title | CPV | Lots | Awarded EUR (notice total) | Bids per lot |")
print("|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r[0]} {r[1]} | {r[2]} {r[3]} | {r[4]} | {r[5]} | {r[6]} | {('{:,.0f}'.format(r[7])) if r[7] else 'no award notice found'} | {r[9] if r[9] else ''} {('['+','.join(r[10])+']') if r[10] else ''} |")
print(f"\npackages {len(rows)}, awarded {n_aw}, sum of notice totals {tot_award:,.0f}, sum using lot amounts where available {tot_lot:,.2f}")
