#!/usr/bin/env python3
"""One-picture explainer: how the system decides, walked through one real building (Noodi, Tampere University).

Reads demos/explainer/data.json (facts with sources; the route and coverage panels come from the frozen eval_v3 rules,
the results line from eval_v3/RESULTS.md) and writes:
  demos/explainer/index.html   the page (one SVG picture + sources)
  demos/explainer/explainer.png (with --png; Playwright, 2x)
Every number and quote in the picture comes from data.json; nothing is typed into the drawing by hand.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1600, 1290
X0, COLW, GAP = 37, 246, 10


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def wrap(text: str, fs: float, width: float, k: float = 0.5) -> list[str]:
    """Greedy wrap by an estimated glyph width (Archivo ~0.5 em average)."""
    maxc = max(8, int(width / (fs * k)))
    out, line = [], ""
    for w in str(text).split():
        if len(line) + len(w) + (1 if line else 0) > maxc:
            out.append(line); line = w
        else:
            line = f"{line} {w}" if line else w
    if line:
        out.append(line)
    return out


def text_block(x, y, text, fs=12, lh=None, width=COLW - 16, cls="t", maxlines=None) -> tuple[str, float]:
    lh = lh or fs * 1.3
    lines = wrap(text, fs, width)
    if maxlines and len(lines) > maxlines:
        lines = lines[:maxlines]; lines[-1] = lines[-1].rstrip(".,;") + " …"
    s = "".join(f'<text x="{x}" y="{y + i * lh:.1f}" class="{cls}" font-size="{fs}">{esc(l)}</text>' for i, l in enumerate(lines))
    return s, y + len(lines) * lh


# ---------- small drawings (one per step), drawn in a 120x110 box at (cx-60, y) ----------
def icon(kind: str, cx: float, y: float, pick: str = "") -> str:
    x = cx - 60
    if kind == "find":      # a notice sheet with a building on it
        return (f'<rect x="{x+18}" y="{y+4}" width="84" height="104" class="ln" fill="var(--paper)"/>'
                f'<path d="M{x+30} {y+62} h60 M{x+30} {y+72} h46 M{x+30} {y+82} h54 M{x+30} {y+92} h38" class="ln2"/>'
                f'<path d="M{x+34} {y+52} v-22 l13 -9 l13 9 v22 z M{x+60} {y+52} v-30 h26 v30" class="ln"/>'
                f'<text x="{x+60}" y="{y+18}" class="lbl" text-anchor="middle">CPV 45</text>')
    if kind == "read":      # crane + calendar page
        return (f'<path d="M{x+22} {y+108} v-96 M{x+14} {y+12} h80 M{x+22} {y+24} l12 -12 M{x+82} {y+12} v34" class="ln"/>'
                f'<rect x="{x+74}" y="{y+46}" width="16" height="12" class="ln" fill="var(--paper)"/>'
                f'<path d="M{x+14} {y+108} h20" class="ln"/>'
                f'<rect x="{x+48}" y="{y+66}" width="62" height="42" class="ln" fill="var(--paper)"/>'
                f'<rect x="{x+48}" y="{y+66}" width="62" height="11" class="fill-draft"/>'
                f'<text x="{x+79}" y="{y+97}" class="lbl" text-anchor="middle">kesä 2026</text>')
    if kind == "count":     # a ruler with a hatched band
        ticks = "".join(f'<path d="M{x+8+i*13} {y+70} v{8 if i % 3 else 14}" class="ln2"/>' for i in range(9))
        return (f'<path d="M{x+6} {y+70} h110" class="ln"/>{ticks}'
                f'<rect x="{x+21}" y="{y+40}" width="52" height="24" fill="url(#hatch)" class="ln-draft"/>'
                f'<path d="M{x+112} {y+30} v48" class="ln"/><text x="{x+112}" y="{y+24}" class="lbl" text-anchor="middle">opens</text>'
                f'<text x="{x+47}" y="{y+34}" class="lbl draft" text-anchor="middle">−17 … −8 mo</text>'
                f'<text x="{x+60}" y="{y+100}" class="lbl" text-anchor="middle">months before opening</text>')
    if kind == "door":      # three doors: open call, club, inside the building contract
        def door(dx, lab, hi=False):
            c = "ln-draft" if hi else "ln"
            return (f'<rect x="{x+dx}" y="{y+22}" width="30" height="62" class="{c}" fill="var(--paper)"/>'
                    f'<circle cx="{x+dx+24}" cy="{y+56}" r="2" class="dot{"-draft" if hi else ""}"/>'
                    f'<text x="{x+dx+15}" y="{y+100}" class="lbl{" draft" if hi else ""}" text-anchor="middle">{lab}</text>')
        return door(4, "open", pick == "open") + door(45, "club", pick == "club") + door(86, "inside", pick == "inside")
    if kind == "club":      # a ring of shops with a tag
        dots = "".join(f'<rect x="{cx-6+38*__import__("math").cos(a)-0:.1f}" y="{y+52+34*__import__("math").sin(a)-6:.1f}" width="12" height="12" class="ln" fill="var(--paper)"/>'
                       for a in [i * 6.2832 / 6 for i in range(6)])
        return (f'<ellipse cx="{cx}" cy="{y+52}" rx="38" ry="34" class="ln-draft" fill="none" stroke-dasharray="4 3"/>{dots}'
                f'<path d="M{cx+44} {y+86} l10 8 h32 v-16 h-32 z" class="ln" fill="var(--paper)"/>'
                f'<text x="{cx+71}" y="{y+98}" class="lbl" text-anchor="middle">ends</text>')
    if kind == "light":
        return (f'<rect x="{cx-17}" y="{y+2}" width="34" height="94" rx="8" class="ln" fill="var(--paper)"/>'
                f'<circle cx="{cx}" cy="{y+20}" r="10" class="lamp-off"/><circle cx="{cx}" cy="{y+49}" r="10" class="lamp-wait"/>'
                f'<circle cx="{cx}" cy="{y+78}" r="10" class="lamp-off"/><path d="M{cx} {y+96} v14" class="ln"/>')
    return ""


def daysx(d: str, a: dt.date, b: dt.date, x1: float, x2: float) -> float:
    t = dt.date.fromisoformat(d)
    return x1 + (x2 - x1) * (t - a).days / (b - a).days


def build(data: dict) -> str:
    s = []
    # title
    s.append(f'<text x="{X0}" y="58" class="h1">{esc(data["title"])}</text>')
    s.append(f'<text x="{X0}" y="92" class="sub">{esc(data["subtitle"])}</text>')
    s.append(f'<text x="{X0}" y="124" class="legend">Each step: what it does, said simply · the rule the code runs · what it found for {esc(data["building"]["short"])} · why we chose it.</text>')

    y0 = 150
    col_end, verdicts = [], []
    for i, st in enumerate(data["steps"]):
        x = X0 + i * (COLW + GAP)
        cx = x + COLW / 2
        s.append(f'<circle cx="{x+24}" cy="{y0+26}" r="15" class="bubble"/><text x="{x+24}" y="{y0+31}" class="bl" text-anchor="middle">{esc(st["letter"])}</text>')
        s.append(f'<text x="{x+48}" y="{y0+33}" class="h3">{esc(st["verb"])}</text>')
        s.append(icon(st["icon"], cx, y0 + 52, st.get("pick", "")))
        t, y = text_block(x + 10, y0 + 196, st["child"], fs=16, lh=21, width=COLW - 20, cls="child")
        s.append(t)
        y = max(y, y0 + 300)
        s.append(f'<path d="M{x+10} {y-6} h{COLW-20}" class="ln2"/>')
        for lab, key, cls in (("Rule", "rule", "t"), (data["building"]["short"], "found", "t found"), ("Why this choice", "why", "t")):
            s.append(f'<text x="{x+10}" y="{y+12}" class="k">{esc(lab)}</text>')
            t, y = text_block(x + 10, y + 28, st[key], fs=12, lh=15.5, width=COLW - 20, cls=cls, maxlines=10)
            s.append(t)
            y += 8
        col_end.append(y)
        if st.get("verdict"):
            verdicts.append((x, st["verdict"]))
    fh = max(col_end) - y0 + 34
    for i in range(len(data["steps"])):
        s.append(f'<rect x="{X0 + i * (COLW + GAP)}" y="{y0}" width="{COLW}" height="{fh:.0f}" class="frame"/>')
    for x, v in verdicts:
        s.append(f'<circle cx="{x+18}" cy="{y0+fh-18:.0f}" r="6" class="{ "hit" if v["ok"] else "miss"}"/>'
                 f'<text x="{x+30}" y="{y0+fh-14:.0f}" class="t" font-size="12">{esc(v["text"])}</text>')
    ytl = y0 + fh + 46

    # timeline (dimension line)
    tl = data["timeline"]
    a, b = dt.date.fromisoformat(tl["from"]), dt.date.fromisoformat(tl["to"])
    x1, x2, ya = X0 + 20, W - X0 - 20, ytl + 118
    s.append(f'<text x="{X0}" y="{ytl}" class="h3">The same building on a time line</text>')
    s.append(f'<path d="M{x1} {ya} H{x2}" class="ln"/>')
    for yr in range(a.year, b.year + 1):
        for m in (1, 7):
            d = dt.date(yr, m, 1)
            if a <= d <= b:
                xx = daysx(d.isoformat(), a, b, x1, x2)
                s.append(f'<path d="M{xx:.1f} {ya} v{10 if m == 1 else 5}" class="ln2"/>')
                if m == 1:
                    s.append(f'<text x="{xx:.1f}" y="{ya+26}" class="num" text-anchor="middle">{yr}</text>')
    w0, w1 = (daysx(tl["window"][0], a, b, x1, x2), daysx(tl["window"][1], a, b, x1, x2))
    s.append(f'<rect x="{w0:.1f}" y="{ya-34}" width="{w1-w0:.1f}" height="30" fill="url(#hatch)" class="ln-draft"/>')
    s.append(f'<text x="{(w0+w1)/2:.1f}" y="{ya-42}" class="lbl draft" text-anchor="middle">{esc(tl["window_label"])}</text>')
    gx = daysx(tl["green_from"], a, b, x1, x2)
    s.append(f'<path d="M{gx:.1f} {ya-4} H{w1:.1f}" class="go-line"/>')
    s.append(f'<circle cx="{gx:.1f}" cy="{ya-4}" r="5" class="hit"/><text x="{gx:.1f}" y="{ya+44}" class="lbl" text-anchor="middle">{esc(tl["green_label"])}</text>')
    for ev in tl["events"]:
        xx = daysx(ev["date"], a, b, x1, x2)
        up = ev.get("up", 64)
        s.append(f'<path d="M{xx:.1f} {ya} V{ya-up}" class="{"ln" if ev.get("solid") else "ln2"}"/>')
        if ev.get("solid"):
            s.append(f'<rect x="{xx-4:.1f}" y="{ya-8}" width="8" height="8" class="ink-fill"/>')
        if ev.get("bubble"):
            s.append(f'<circle cx="{xx:.1f}" cy="{ya-up-12}" r="10" class="bubble"/><text x="{xx:.1f}" y="{ya-up-8}" class="bl small" text-anchor="middle">{esc(ev["bubble"])}</text>')
            s.append(f'<text x="{xx+14:.1f}" y="{ya-up-8}" class="lbl">{esc(ev["label"])}</text>')
        else:
            s.append(f'<text x="{xx+6:.1f}" y="{ya-up+4}" class="lbl">{esc(ev["label"])}</text>')
    d0, d1 = (daysx(tl["dimension"][0], a, b, x1, x2), daysx(tl["dimension"][1], a, b, x1, x2))
    yd = ya + 64
    s.append(f'<path d="M{d0:.1f} {ya+6} V{yd+6} M{d1:.1f} {ya+6} V{yd+6}" class="ln2"/>'
             f'<path d="M{d0:.1f} {yd} H{d1:.1f}" class="ln" marker-start="url(#tick)" marker-end="url(#tick)"/>'
             f'<rect x="{(d0+d1)/2-120:.1f}" y="{yd-13}" width="240" height="24" fill="var(--paper)"/>'
             f'<text x="{(d0+d1)/2:.1f}" y="{yd+6}" class="dim" text-anchor="middle">{esc(tl["dimension_label"])}</text>')

    # honesty band
    yh = yd + 70
    s.append(f'<text x="{X0}" y="{yh}" class="h3">How we check we are not fooling ourselves</text>')
    n = len(data["honesty"])
    bw = (W - 2 * X0 - (n - 1) * GAP) / n
    for i, hstep in enumerate(data["honesty"]):
        x = X0 + i * (bw + GAP)
        s.append(f'<rect x="{x:.1f}" y="{yh+14}" width="{bw:.1f}" height="170" class="frame"/>')
        s.append(f'<text x="{x+12:.1f}" y="{yh+40}" class="h4">{esc(hstep["title"])}</text>')
        t, y = text_block(x + 12, yh + 62, hstep["child"], fs=14, lh=18, width=bw - 24, cls="child2")
        s.append(t)
        t, _ = text_block(x + 12, y + 6, hstep["detail"], fs=11.5, lh=15, width=bw - 24, cls="t", maxlines=5)
        s.append(t)

    # title block
    tb = data["titleblock"]
    yt = yh + 14 + 170 + 20
    s.append(f'<rect x="{X0}" y="{yt}" width="{W-2*X0}" height="64" class="frame"/>')
    s.append(f'<text x="{X0+14}" y="{yt+28}" class="k">{esc(tb["project"])}</text>')
    s.append(f'<text x="{X0+14}" y="{yt+50}" class="t" font-size="12">{esc(tb["sources"])}</text>')
    s.append(f'<text x="{W-X0-14}" y="{yt+28}" class="num" text-anchor="end">{esc(tb["revision"])}</text>')
    s.append(f'<text x="{W-X0-14}" y="{yt+50}" class="t" font-size="12" text-anchor="end">{esc(tb["date"])}</text>')
    hh = yt + 84

    defs = ('<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="8" height="8" fill="var(--paper)"/><path d="M0 0 V8" stroke="var(--draft)" stroke-width="2"/></pattern>'
            '<marker id="tick" viewBox="-6 -6 12 12" markerWidth="12" markerHeight="12"><path d="M-4 4 L4 -4" stroke="var(--ink)" stroke-width="1.5"/></marker></defs>')
    return (f'<svg viewBox="0 0 {W} {hh:.0f}" role="img" aria-label="{esc(data["aria"])}" xmlns="http://www.w3.org/2000/svg">'
            f'{defs}<rect width="{W}" height="{hh:.0f}" fill="var(--paper)"/>{"".join(s)}</svg>')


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
svg .sub{font-size:20px;fill:var(--ink)}
svg .legend{font-size:13px;fill:var(--ink);opacity:.75}
svg .h3{font-size:20px;font-weight:700;font-variation-settings:"wdth" 112;fill:var(--ink)}
svg .h4{font-size:16px;font-weight:700;fill:var(--ink)}
svg .child{fill:var(--ink);font-weight:500}
svg .child2{fill:var(--ink);font-weight:500}
svg .t{fill:var(--ink)}
svg .found{font-style:italic;fill:var(--draft)}
svg .k{font-size:12px;font-weight:700;fill:var(--ink)}
svg .lbl{font-size:12px;fill:var(--ink);font-variation-settings:"wdth" 75;font-weight:600}
svg .lbl.draft{fill:var(--draft)}
svg .num{font-size:13px;fill:var(--ink);font-variation-settings:"wdth" 75;font-weight:600;font-variant-numeric:tabular-nums}
svg .dim{font-size:20px;fill:var(--ink);font-variation-settings:"wdth" 75;font-weight:800}
svg .bl{font-size:15px;font-weight:700;fill:var(--ink)}
svg .bl.small{font-size:11px}
svg .frame{fill:none;stroke:var(--line);stroke-width:1}
svg .bubble{fill:var(--paper);stroke:var(--ink);stroke-width:1.5}
svg .ln{fill:none;stroke:var(--ink);stroke-width:1.5}
svg rect.ln,svg path.ln[fill]{stroke:var(--ink)}
svg .ln2{fill:none;stroke:var(--line);stroke-width:1.2}
svg .ln-draft{stroke:var(--draft);stroke-width:1.5}
svg .fill-draft{fill:var(--draft)}
svg .dot{fill:var(--ink)} svg .dot-draft{fill:var(--draft)}
svg .lamp-off{fill:var(--wash);stroke:var(--line)} svg .lamp-wait{fill:var(--wait)}
svg .hit{fill:var(--go)} svg .miss{fill:var(--stop)}
svg .go-line{stroke:var(--go);stroke-width:4;fill:none}
svg .ink-fill{fill:var(--ink)}
@media (prefers-reduced-motion:no-preference){}
"""


def page(data: dict) -> str:
    notes = "".join(f'<li>{esc(n["text"])} <a href="{esc(n["url"])}">{esc(n["src"])}</a></li>' if n.get("url") else f'<li>{esc(n["text"])} {esc(n.get("src", ""))}</li>'
                    for n in data["sources"])
    return f"""<title>One building, six decisions</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<style>{CSS}</style>
<main>
<div class="scroll"><figure id="picture">{build(data)}
<figcaption>{esc(data["caption"])}</figcaption></figure></div>
<section class="notes"><h2>Sources for every fact in the picture</h2><ul>{notes}</ul>
<p>{esc(data["footnote"])}</p></section>
</main>"""


def main(argv) -> int:
    data = json.load(open(os.path.join(HERE, "data.json")))
    out = os.path.join(HERE, "index.html")
    open(out, "w").write(page(data))
    print("wrote", out)
    if "--png" in argv:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1640, "height": 1400}, device_scale_factor=2)
            pg.goto("file://" + out)
            pg.wait_for_timeout(1500)
            pg.locator("#picture svg").screenshot(path=os.path.join(HERE, "explainer.png"))
            b.close()
        print("wrote", os.path.join(HERE, "explainer.png"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
