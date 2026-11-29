#!/usr/bin/env python3
"""One grant, traced step by step. Reads data.json, writes index.html (and explainer_grant.png with --png)."""
import datetime as dt, html, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
W = 1600
X0, GAP, COLW = 37, 10, 246
def esc(s): return html.escape(str(s), quote=True)
def wrap(text, fs, width, k=0.5):
    maxc = max(8, int(width / (fs * k))); out, line = [], ""
    for w in str(text).split():
        if len(line) + len(w) + (1 if line else 0) > maxc: out.append(line); line = w
        else: line = f"{line} {w}" if line else w
    if line: out.append(line)
    return out
def tb(x, y, text, fs=12, lh=15.5, width=COLW-20, cls="t", q=None):
    lines = wrap(text, fs, width, 0.5 if not q else 0.5)
    s = "".join(f'<text x="{x}" y="{y+i*lh:.1f}" class="{cls}" font-size="{fs}">{esc(l)}</text>' for i, l in enumerate(lines))
    return s, y + len(lines) * lh
def dx(d, a, b, x1, x2):
    return x1 + (x2 - x1) * (dt.date.fromisoformat(d) - a).days / (b - a).days
def lamp(cx, cy, c): return f'<circle cx="{cx}" cy="{cy}" r="7" class="{c}"/>'
def build(d):
    s = []
    s.append(f'<text x="{X0}" y="58" class="h1">{esc(d["title"])}</text>')
    s.append(f'<text x="{X0}" y="92" class="sub">{esc(d["subtitle"])}</text>')
    # traffic light
    lx, ly = W - X0 - 330, 24
    s.append(f'<rect x="{lx}" y="{ly}" width="34" height="96" rx="8" class="ln" fill="var(--paper)"/>'
             f'<circle cx="{lx+17}" cy="{ly+20}" r="10" class="lamp-off"/><circle cx="{lx+17}" cy="{ly+48}" r="10" class="lamp-wait"/><circle cx="{lx+17}" cy="{ly+76}" r="10" class="hit"/>'
             f'<text x="{lx+48}" y="{ly+52}" class="lt">3 still open</text><text x="{lx+48}" y="{ly+80}" class="lt">4 came true</text>')
    y0 = 146
    ends, cols = [], []
    for i, st in enumerate(d["steps"]):
        x = X0 + i * (COLW + GAP)
        s.append(f'<circle cx="{x+24}" cy="{y0+26}" r="15" class="bubble"/><text x="{x+24}" y="{y0+31}" class="bl" text-anchor="middle">{st["letter"]}</text>')
        s.append(f'<text x="{x+48}" y="{y0+33}" class="h3">{esc(st["name"])}</text>')
        mark = (f'<rect x="{x+10}" y="{y0+54}" width="9" height="9" class="chip-model"/>' if st["who"] == "model" else f'<rect x="{x+10}" y="{y0+54}" width="9" height="9" class="chip-code"/>')
        s.append(mark + f'<text x="{x+25}" y="{y0+63}" class="who {st["who"]}">{esc(st["whotext"])}</text>')
        y = y0 + 84
        s.append(f'<path d="M{x+10} {y-10} h{COLW-20}" class="ln2"/>')
        def sec(label, text, cls="t", y=None, fs=12):
            nonlocal s
            s.append(f'<text x="{x+10}" y="{y+12}" class="k">{esc(label)}</text>')
            t, y2 = tb(x+10, y+28, text, fs=fs, cls=cls)
            s.append(t); return y2 + 8
        y = sec("Rule", st["rule"], y=y)
        s.append(f'<text x="{x+10}" y="{y+12}" class="k">Evidence</text>')
        t, y2 = tb(x+10, y+28, "“" + st["quote"] + "”", fs=12, cls="t quote")
        s.append(t)
        t, y2 = tb(x+10, y2+3, st["date"], fs=11.5, cls="t date"); s.append(t); y = y2 + 4
        for extra in ("gloss", "scoring"):
            if st.get(extra):
                t, y = tb(x+10, y+4, st[extra], fs=11.5, cls="t"); s.append(t); y += 4
        y += 2
        s.append(f'<text x="{x+10}" y="{y+12}" class="k">Why</text>')
        t, y = tb(x+10, y+28, st["why"], fs=12, cls="t"); s.append(t)
        ends.append(y + 8)
        if st.get("verdict"): cols.append((x, st["verdict"]))
    fh = max(ends) - y0 + 30
    for i in range(6):
        s.append(f'<rect x="{X0+i*(COLW+GAP)}" y="{y0}" width="{COLW}" height="{fh:.0f}" class="frame"/>')
    for x, v in cols:
        s.append(lamp(x+18, y0+fh-18, "hit") + f'<text x="{x+30}" y="{y0+fh-13:.0f}" class="t" font-size="12">{v[0]["t"]}</text>'
                 + lamp(x+128, y0+fh-18, "lamp-wait") + f'<text x="{x+140}" y="{y0+fh-13:.0f}" class="t" font-size="12">{v[1]["t"]}</text>')
    # timeline
    tl = d["timeline"]; a, b = dt.date.fromisoformat(tl["from"]), dt.date.fromisoformat(tl["to"])
    yt = y0 + fh + 44
    x1, x2 = X0 + 20, W - X0 - 20
    ya = yt + 250
    s.append(f'<text x="{X0}" y="{yt}" class="h3">Seven items on one time line, from the launch news to the end of the project</text>')
    s.append(f'<path d="M{x1} {ya} H{x2}" class="ln"/>')
    for yr in range(a.year, b.year + 1):
        for m in (1, 7):
            dd = dt.date(yr, m, 1)
            if a <= dd <= b:
                xx = dx(dd.isoformat(), a, b, x1, x2)
                s.append(f'<path d="M{xx:.1f} {ya} v{10 if m==1 else 5}" class="ln2"/>')
                if m == 1: s.append(f'<text x="{xx:.1f}" y="{ya+26}" class="num" text-anchor="middle">{yr}</text>')
    lx0 = dx(tl["launch"]["date"], a, b, x1, x2)
    s.append(f'<path d="M{lx0:.1f} {ya} V{ya-230}" class="ln"/><rect x="{lx0-4:.1f}" y="{ya-8}" width="8" height="8" class="ink-fill"/>'
             f'<text x="{lx0+8:.1f}" y="{ya-222}" class="lbl">{esc(tl["launch"]["label"])}</text>')
    for ev in tl["done"]:
        xx = dx(ev["date"], a, b, x1, x2)
        s.append(f'<path d="M{xx:.1f} {ya} V{ya-ev["up"]}" class="ln2"/><circle cx="{xx:.1f}" cy="{ya}" r="5.5" class="hit"/>'
                 f'<text x="{xx+6:.1f}" y="{ya-ev["up"]+4}" class="lbl">{esc(ev["label"])}</text>'
                 f'<text x="{xx+6:.1f}" y="{ya-ev["up"]+24}" class="dim2">{ev["days"]} days after the launch news</text>')
    # dimension line launch -> last tick
    last = dx(tl["done"][-1]["date"], a, b, x1, x2)
    yd = ya + 52
    s.append(f'<path d="M{lx0:.1f} {ya+4} V{yd+6} M{last:.1f} {ya+4} V{yd+6}" class="ln2"/>'
             f'<path d="M{lx0:.1f} {yd} H{last:.1f}" class="ln" marker-start="url(#tick)" marker-end="url(#tick)"/>'
             f'<rect x="{(lx0+last)/2-80:.1f}" y="{yd-13}" width="160" height="24" fill="var(--paper)"/>'
             f'<text x="{(lx0+last)/2:.1f}" y="{yd+6}" class="dim" text-anchor="middle">351 days</text>')
    # open spans
    tx = dx(tl["today"], a, b, x1, x2); ex = dx("2027-12-31", a, b, x1, x2)
    s.append(f'<path d="M{tx:.1f} {ya-20} V{ya+130}" class="ln" stroke-dasharray="5 4"/><text x="{tx+8:.1f}" y="{ya-10}" class="lbl">today, 29 Nov 2026</text>')
    for j, name in enumerate(tl["open"]):
        yy = ya + 40 + j * 28
        s.append(f'<rect x="{tx:.1f}" y="{yy}" width="{ex-tx:.1f}" height="22" fill="url(#hatchw)" class="ln-wait"/>'
                 f'<text x="{tx+8:.1f}" y="{yy+15}" class="lbl wait bg">{esc(name)}: not out yet</text>')
    s.append(f'<path d="M{ex:.1f} {ya-110} V{ya+130}" class="ln"/><text x="{ex-6:.1f}" y="{ya-96}" class="lbl" text-anchor="end">{esc(tl["deadline_label"])}</text>')
    s.append(f'<text x="{tx+8:.1f}" y="{ya-70}" class="t" font-size="12">Yellow, hatched: the forecast window for each open item, from today to the deadline.</text>')
    s.append(f'<text x="{tx+8:.1f}" y="{ya-52}" class="t" font-size="12">Green: first tender naming the project, already published.</text>')
    # small print + title block
    ys = ya + 150
    s.append(f'<text x="{X0}" y="{ys}" class="small">{esc(d["smallprint"])}</text>')
    t = d["titleblock"]; yb = ys + 22
    s.append(f'<rect x="{X0}" y="{yb}" width="{W-2*X0}" height="64" class="frame"/>'
             f'<text x="{X0+14}" y="{yb+28}" class="k">{esc(t["project"])}</text>'
             f'<text x="{X0+14}" y="{yb+50}" class="t" font-size="12">{esc(t["sources"])}</text>'
             f'<text x="{W-X0-14}" y="{yb+28}" class="num" text-anchor="end">{esc(t["revision"])}</text>'
             f'<text x="{W-X0-14}" y="{yb+50}" class="t" font-size="12" text-anchor="end">{esc(t["date"])}</text>')
    hh = yb + 84
    defs = ('<defs><pattern id="hatchw" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="var(--paper)"/>'
            '<path d="M0 0 V8" stroke="var(--wait)" stroke-width="2"/></pattern>'
            '<marker id="tick" viewBox="-6 -6 12 12" markerWidth="12" markerHeight="12"><path d="M-4 4 L4 -4" stroke="var(--ink)" stroke-width="1.5"/></marker></defs>')
    return (f'<svg viewBox="0 0 {W} {hh:.0f}" role="img" aria-label="{esc(d["aria"])}" xmlns="http://www.w3.org/2000/svg">{defs}<rect width="{W}" height="{hh:.0f}" fill="var(--paper)"/>{"".join(s)}</svg>')
CSS = """
:root{--paper:#FFFFFF;--ink:#17202C;--line:#C8D0DB;--wash:#F2F5F9;--draft:#1F4FA3;--go:#1F8A4C;--wait:#A86A0A;--stop:#B4372B;
--sans:"Archivo",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#0E2442;--ink:#E9EFF8;--line:#3D5A82;--wash:#14305A;--draft:#8CB6FF;--go:#5FD39A;--wait:#F0B54D;--stop:#FF8A7A;color-scheme:dark}}
:root[data-theme="dark"]{--paper:#0E2442;--ink:#E9EFF8;--line:#3D5A82;--wash:#14305A;--draft:#8CB6FF;--go:#5FD39A;--wait:#F0B54D;--stop:#FF8A7A;color-scheme:dark}
body{background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:17px;line-height:1.55;margin:0;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:24px}
main{max-width:1600px;margin:0 auto}
.scroll{overflow-x:auto}
figure{margin:0}
svg{display:block;width:100%;min-width:980px;height:auto;font-family:var(--sans);color:var(--ink)}
figcaption,.notes{max-width:72ch;font-size:15px}
.notes h2{font-size:21px;font-variation-settings:"wdth" 112;margin:32px 0 8px}
.notes li{margin:4px 0}
a{color:var(--draft)}
svg .h1{font-size:38px;font-weight:700;font-variation-settings:"wdth" 112;fill:var(--ink)}
svg .sub{font-size:19px;fill:var(--ink)}
svg .h3{font-size:20px;font-weight:700;font-variation-settings:"wdth" 112;fill:var(--ink)}
svg .t{fill:var(--ink)}
svg .quote{font-style:italic;fill:var(--draft)}
svg .date{fill:var(--ink);opacity:.8;font-variation-settings:"wdth" 75;font-weight:600}
svg .k{font-size:12px;font-weight:700;fill:var(--ink)}
svg .who{font-size:13px;font-weight:700;font-variation-settings:"wdth" 75}
svg .who.model{fill:var(--draft)} svg .who.code{fill:var(--ink)}
svg .chip-model{fill:none;stroke:var(--draft);stroke-width:1.5}
svg .chip-code{fill:var(--ink)}
svg .lbl{font-size:13px;fill:var(--ink);font-variation-settings:"wdth" 75;font-weight:600}
svg .lbl.wait{fill:var(--wait)}
svg .lbl.bg{paint-order:stroke;stroke:var(--paper);stroke-width:5px}
svg .dim2{font-size:12px;fill:var(--go);font-variation-settings:"wdth" 75;font-weight:700}
svg .lt{font-size:15px;font-weight:600;fill:var(--ink)}
svg .num{font-size:13px;fill:var(--ink);font-variation-settings:"wdth" 75;font-weight:600;font-variant-numeric:tabular-nums}
svg .dim{font-size:24px;fill:var(--ink);font-variation-settings:"wdth" 75;font-weight:800}
svg .small{font-size:13px;fill:var(--ink);opacity:.8}
svg .bl{font-size:15px;font-weight:700;fill:var(--ink)}
svg .frame{fill:none;stroke:var(--line);stroke-width:1}
svg .bubble{fill:var(--paper);stroke:var(--ink);stroke-width:1.5}
svg .ln{fill:none;stroke:var(--ink);stroke-width:1.5}
svg .ln2{fill:none;stroke:var(--line);stroke-width:1.2}
svg .ln-wait{stroke:var(--wait);stroke-width:1.5}
svg .lamp-off{fill:var(--wash);stroke:var(--line)} svg .lamp-wait{fill:var(--wait)}
svg .hit{fill:var(--go)}
svg .ink-fill{fill:var(--ink)}
"""
def page(d):
    notes = "".join(f'<li>{esc(n["text"])} <a href="{esc(n["url"])}">{esc(n["src"])}</a></li>' if n.get("url") else f'<li>{esc(n["text"])} {esc(n["src"])}</li>' for n in d["sources"])
    return f"""<title>One Grant Traced</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<style>{CSS}</style>
<main>
<div class="scroll"><figure id="picture">{build(d)}
<figcaption>{esc(d["caption"])}</figcaption></figure></div>
<section class="notes"><h2>Sources for every fact in the picture</h2><ul>{notes}</ul>
<p>{esc(d["footnote"])}</p></section>
</main>"""
if __name__ == "__main__":
    d = json.load(open(os.path.join(HERE, "data.json")))
    open(os.path.join(HERE, "index.html"), "w").write(page(d)); print("wrote index.html")
