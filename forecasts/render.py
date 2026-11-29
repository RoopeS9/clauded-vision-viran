"""Render forecasts/forecasts_<date>.json as forecasts/FORECASTS.md (saw / said / will happen cards)."""
import datetime as dt
import glob
import re
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTE_WORDS = {"DPS": "a call-off under a DPS (a club anyone can join)", "FRAMEWORK_CALL_OFF": "an order inside a framework club",
               "OPEN": "the buyer's own open call", "UNCLEAR": "unclear", "UNKNOWN": "unknown"}


def later(c):
    import re as _re
    m = _re.search(r"completion (\d{4}-\d{2}-\d{2})", c["arithmetic"])
    d = dt.date.fromisoformat(m.group(1))
    a, b = d - dt.timedelta(days=round(12 * 30.44)), d
    return f"{a.strftime('%-d %b %Y')} to {b.strftime('%-d %b %Y')}"


DOOR_PLAIN = {"DPS": "an order inside a DPS (a club anyone can join)", "FRAMEWORK_CALL_OFF": "an order inside a framework club",
              "OPEN": "the buyer's own open call"}
SEE = {"DPS": "a call-off notice inside the DPS, in Hilma (Kokkola's 2023 furniture call-off was published there).",
       "FRAMEWORK_CALL_OFF": "probably no public call. The visible event is the order decision in the buyer's minutes. A supplier outside "
                             "the club acts now: partner with a holder, or ask the buyer about its own call.",
       "OPEN": "an open call in Hilma."}
MONETRA_NOTE = (" Its first term ends 30 Nov 2026, but the notice allows two one-year options to 30 Nov 2028 (\"Sopimusta on oikeus jatkaa "
                "kahdelle erilliselle yhden (1) vuoden mittaiselle optiokaudelle ajalle 1.12.2026 - 30.11.2027 sekä 1.12.2027 - 30.11.2028.\", Hilma EF-12969).")


def load_terms():
    ps = sorted(glob.glob(os.path.join(HERE, "club_terms_2*.json")))
    return {(r["owner"].lower(), r["title"].lower()): r for r in json.load(open(ps[-1]))} if ps else {}


TERMS = {}


def term_of(owner, title):
    return TERMS.get(((owner or "").lower(), (title or "").lower()))


def term_quotes(r, k=2):
    if not r or not r["term_quotes"]:
        return [], None
    q = r["term_quotes"][-1]
    qs = [x for x in dict.fromkeys(q["quotes"]) if not re.search(r"arvo|€", x)][:k]
    return qs, q


def term_line(owner, title):
    r = term_of(owner, title)
    qs, q = term_quotes(r)
    if r and r["status"].startswith("re-tendering"):
        qs = [x for x in dict.fromkeys(q["quotes"]) if re.search(r"määräaikainen|Tavoitteena", x)] if q else []
        nw = r["no_winner"][-1] if r["no_winner"] else None
        oc = r["open_calls"][-1] if r["open_calls"] else None
        return (f"{owner} \"{title}\" has **no holders yet**: its first call ended with no winner"
                + (f" (award notice {nw['notice']}, {fmt(nw['date'])}: winner status \"clos-nw\", closed with no winner chosen)" if nw else "")
                + (f"; it was called again the same day ([{oc['notice']}]({oc['url']})), bids were due {fmt(oc['bids_due'])}" if oc else "")
                + (", " + " ".join(f'\"{x}\"' for x in qs) if qs else "") + ". No award notice yet on " + fmt(r["checked_on"]) + ".")
    if qs:
        return f"{owner} \"{title}\": " + " ".join(f'\"{x}\"' for x in qs) + f" ([{q['notice']}]({q['url']}))."
    return None


def has_option(owner, title):
    qs, _ = term_quotes(term_of(owner, title), k=5)
    return any(re.search(r"optio|jatkaa", x, re.I) for x in qs)


def v2(c):
    """The registry's window (window v2 since 29 Nov 2026), as computed by make_forecasts from the registry."""
    return dt.date.fromisoformat(c["window"][0]), dt.date.fromisoformat(c["window"][1])


def club_parts(cov):
    m = re.search(r"(?:Covered by|Possible:) (.+?)'s (dynamic purchasing system|framework) \"(.+?)\"", cov or "")
    hold = re.search(r"holders (.+?)(?:\.|$)", cov or "")
    return (m.group(1), m.group(2), m.group(3)) if m else (None, None, None), (hold.group(1) if hold else None)


def this_week(c):
    door = c["route_frozen_v3"]
    (owner, kind, title), holders = club_parts(c["coverage"])
    a = v2(c)[0].strftime("%-d %b %Y")
    if door == "DPS" and owner:
        base = (f"join {owner}'s DPS \"{title}\" now if you are not in it (a DPS takes new suppliers at any time), then watch Hilma for "
                f"{c['buyer']}'s call-off from {a}; have references for this kind of building ready.")
        if "Hansel" in owner and "Toimitilakalusteet" in title:
            base += (" Hansel's page gives this DPS until 11 Nov 2027 (\"Yhteishankinnan voimassaoloaika 12.11.2021 - 11.11.2027\"; our club check "
                     "read 31 Dec 2027 from the notice), and its successor, Toimitilakalusteet 2027, should open on 3 May 2027 (\"Tavoitteenamme on, "
                     "että yhteishankinta on asiakkaidemme hyödynnettävissä 3.5.2027.\", hansel.fi, both pages opened 29 Nov): join the new DPS too, "
                     "since the window starts the same week. For a school and daycare the likelier door is Hansel's school and daycare furniture DPS, "
                     "\"Päiväkoti- ja koulukalusteet 2021–2025\", which Kivistö and Lepsämä bought through; it runs until 14 Dec 2027 "
                     "(\"Yhteishankinnan voimassaoloaika 15.12.2021 - 14.12.2027\", hansel.fi, opened 29 Nov): join it as well.")
        return base
    rt = term_of(owner, title)
    if door == "FRAMEWORK_CALL_OFF" and owner and rt and rt["status"].startswith("re-tendering"):
        oc = rt["open_calls"][-1] if rt["open_calls"] else None
        return (f"{owner}'s \"{title}\" has no holders yet (its first call ended with no winner; the new call"
                + (f" closed for bids on {fmt(oc['bids_due'])}" if oc and oc.get("bids_due") else "")
                + (" and aims to start in December 2026, as quoted under Club terms). " if any("joulukuussa 2026" in x for x in sum((t["quotes"] for t in rt["term_quotes"]), [])) else "). ")
                + f"Watch Hilma for its award notice, which names the holders; if you bid, you may be in it; if not, approach the winners as a "
                f"partner once named. Also put {c['buyer']} on your tender watch from {a}: if the club is not in force in time, the city has to buy on its own.")
    if door == "FRAMEWORK_CALL_OFF" and owner:
        extra = (" Ask Monetra whether it will use its option years (the first term ends 30 Nov 2026)." if "Monetra" in owner else "")
        exp = re.search(r"expires (\d{4}-\d{2}-\d{2})", c["coverage"] or "")
        if exp and not extra and dt.date.fromisoformat(exp.group(1)) < v2(c)[0] and has_option(owner, title):
            extra = (f" Its first term ends {fmt(exp.group(1))}, before the window opens, but the notice allows extension (quoted under Club terms): "
                     f"ask {owner} whether it will extend.")
        elif exp and not extra and dt.date.fromisoformat(exp.group(1)) < v2(c)[0]:
            extra = (f" This framework's current term ends {fmt(exp.group(1))}, before the window opens: watch for its renewal or "
                     f"successor call and be ready to bid in it.")
        who = (f"If you hold {owner}'s framework \"{title}\", tell {c['buyer']} now that you can deliver for this building. If you don't, "
               f"approach a holder ({holders}) as a partner or subcontractor." if holders and holders != "not published" else
               f"If you hold {owner}'s framework \"{title}\", tell {c['buyer']} now that you can deliver for this building. If you don't, "
               f"ask {owner} for the holder list and approach one as a partner.")
        return who + extra
    return (f"put {c['buyer']} on your tender watch and prepare references; its own call should come from {a}.")


def light2(c):
    a, b = v2(c); today = dt.date.fromisoformat(c["made_on"])
    return "red" if today > b else "green" if (a - today).days <= round(6 * 30.44) else "yellow"


def opens(c):
    w0 = v2(c)[0]; today = dt.date.fromisoformat(c["made_on"])
    d = (w0 - today).days
    return "opens tomorrow" if d == 1 else f"opens in {d} days" if d > 1 else "is open now"


def month_year(c):
    import re as _re
    m = _re.search(r"completion (\d{4}-\d{2}-\d{2})", c["arithmetic"])
    return dt.date.fromisoformat(m.group(1)).strftime("%B %Y")


def fmt(d):
    return dt.date.fromisoformat(d).strftime("%-d %b %Y")


def other_club(c):
    """The route rule and the club line can name different clubs of the same buyer; say so instead of leaving it to the reader."""
    (o_, _k, t_), _h = club_parts(c["coverage"])
    if t_ and c["route_frozen_v3"] == "FRAMEWORK_CALL_OFF" and t_ not in (c.get("route_v3_why") or ""):
        return (f" The lines below name another club this buyer is in, {o_}'s \"{t_}\" (the club check lists the first one that names "
                f"the buyer); either can be used for this building.")
    return ""


def see_for(c, door):
    (o_, _k, t_), _h = club_parts(c["coverage"])
    if door == "FRAMEWORK_CALL_OFF" and (term_of(o_, t_) or {}).get("status", "").startswith("re-tendering"):
        return (f"first {o_}'s award notice in Hilma, which names the holders; then the order decision in {c['buyer']}'s minutes. "
                f"If the club is not in force in time, {c['buyer']}'s own open call in Hilma.")
    return SEE.get(door, "unclear.")


def clubs_for(c):
    from forecasts.club_terms import clubs_of
    kinds = {(k["owner"], k["title"]): k for k in c.get("clubs") or []}
    (o_, _k, t_), _h = club_parts(c["coverage"])
    keep = lambda o, t: (o, t) not in kinds or kinds[(o, t)].get("used") or (o, t) == (o_, t_)
    return [(o, t) for o, t in clubs_of(c) if (kinds.get((o, t)) or {}).get("kind", "FRAMEWORK") == "FRAMEWORK" and keep(o, t)]


def main():
    global TERMS
    TERMS = load_terms()
    path = sorted(glob.glob(os.path.join(HERE, "forecasts_*.json")))[-1]
    cards = json.load(open(path))
    cards.sort(key=lambda c: c.get("slug") == "kokkola_halkokari")   # Halkokari, where a public notice is the expected event, goes last
    made = cards[0]["made_on"]
    out = [f"# Furniture calls we expect, not published yet (made {fmt(made)})", "",
           "Each card: what we saw (a verbatim quote, checked against the saved page and against the live page on the day), what we say "
           "(which tender, for which supplier, when, by which rule), and the same-day check that no such call is out yet. Committed in git "
           "before the pitch: the commit time is the proof when the call arrives. Generated by `python -m forecasts.make_forecasts` and "
           "`python -m forecasts.render` from `" + os.path.basename(path) + "`.", "",
           "A forecast counts as right if a furniture call or a club-order decision for the building is dated inside the window "
           "(the year before opening, the registry's window since 29 Nov 2026; the superseded window is scored too; rules in `eval_v3/WINDOW_V2.md`). Halkokari is the one where a public notice is the expected event: show it last.", ""]
    for i, c in enumerate(cards, 1):
        t, s = c["trace"], c["same_day_check"]
        ted_n = s["ted"].get("n")
        door = c["route_frozen_v3"]
        cov = c["coverage"] + (MONETRA_NOTE if "Monetra" in (c["coverage"] or "") else "")
        (o_, _k, t_), _h = club_parts(c["coverage"])
        if (term_of(o_, t_) or {}).get("status", "").startswith("re-tendering"):
            cov += (" The frozen club check counted this framework from its call notice; the club has no award yet (see Club terms), so no one "
                    "can sell through it today.")
        out += [f"## {i}. {c['project']} ({c['buyer']})",
                f"- **In one line:** {c['buyer']} is building {c['project']}; it opens around {month_year(c)}. We expect its furniture to be "
                f"bought in the year before it opens, between {v2(c)[0].strftime('%-d %b %Y')} and {v2(c)[1].strftime('%-d %b %Y')} (the window {opens(c)}), through {DOOR_PLAIN.get(door, door)}. "
                f"Nothing is out yet (checked {fmt(c['made_on'])}).",
                f"- **Saw:** {fmt(t['published_at'])}, \"{t['quote']}\" ([source]({t['url']})). Quote found in the saved page: "
                f"{'yes' if t['in_snapshot'] else 'no'}; on the live page today: {'yes' if t['in_page_today'] else 'no'}.",
                f"- **Say:** {c['tender'].lower()}, for a furniture supplier, in **the year before it opens: {v2(c)[0].strftime('%-d %b %Y')} to "
                f"{v2(c)[1].strftime('%-d %b %Y')}**. Rule: window v2 = completion − 12 .. 0 months, which passed a locked test on 32 new purchases "
                f"(22 inside, against 8 for the earlier rule; `eval_v3/WINDOW_V2.md`); it is the registry's window since 29 Nov 2026"
                + "".join(f". The superseded window ({w[2]}, frozen round 2) said {fmt(w[0])} to {fmt(w[1])}" for w in c.get("superseded_windows") or [])
                + f". Light today: **{light2(c)}** (green from 6 months before the window).",
                f"- **Which door:** frozen route rule (v2): {ROUTE_WORDS.get(c['route_frozen_v2'], c['route_frozen_v2'])}; frozen v3: "
                f"{ROUTE_WORDS.get(c['route_frozen_v3'], c['route_frozen_v3'])} ({c['route_v3_why']}).{other_club(c)}",
                f"- **What you will see:** {see_for(c, door)}",
                f"- **What a supplier does this week:** {this_week(c)}",
                f"- **Who can sell:** {cov}",
                *( [f"- **Club terms (read today from each club's own notice, `forecasts/club_terms.py`):** " + " ".join(tl)] if (tl := [x for x in (term_line(o, t) for o, t in clubs_for(c)) if x]) else []),
                f"- **Not out yet:** checked {s['run_at_utc']} UTC. Hilma: {s['hilma']['n']} furniture notices by {', '.join(c['business_ids'])} "
                f"since {s['hilma']['query'].split('published ')[-1]}; TED: {ted_n} CPV 39 notices with the buyer's name since then, "
                f"none naming the building. Already published: **{'YES, drop this card' if s['already_published'] else 'no'}**.",
                ""]
    out += ["## Flag: clubs at the end of their first term, and one with no holders",
            "Monetra Oulu's joint loose-furniture framework \"Irtokalusteiden hankinta\" (Hilma EF-12969; Pohjois-Pohjanmaan hyvinvointialue and Iin kunta "
            "are named parties) ends its first term on **30 Nov 2026** and may be extended by two one-year options to 30 Nov 2028. On 29 Nov no new "
            "furniture call by Monetra is in TED or Hilma, so an extension is likely; if not, a new call. The OYS L-building and Valtari cards assume the club continues. "
            "Tuomi's \"Oppimistilojen kalusteet\" (first term to 30 Nov 2026) and \"Lastenkalusteet\" (to 31 Dec 2026) each allow two one-year options; "
            "Tuomi's \"hoivakalusteet\" (to 31 Dec 2026) and \"Toimistokalusteet\" (to 4 Sep 2027) allow an open-ended option. "
            "Numera's \"Irtokalusteet\", the door on the Mankala card, has no holders yet: the first call closed with no winner and the re-run's award is not out. "
            "The frozen club check read one end date per club and counted a call as a club before any award (known limits, listed in NIGHT_RESULTS); "
            "`forecasts/club_terms.py` re-reads each club's own notice and the cards quote it.", ""]
    mp = os.path.join(HERE, "money_poland", "RESULT.md")
    if os.path.exists(mp):
        out += ["## Money, Poland (hospital equipment): no open forecast left", "",
                "From grant lists instead of buildings: the Polish health ministry's cardiology funding lists. The big projects added in the "
                "list updates have all tendered already (inside the rule's window); the small ones are invisible on TED. Details and the "
                "check: `forecasts/money_poland/RESULT.md`.", ""]
    mf = os.path.join(HERE, "money_finland", "GRANTS.md")
    if os.path.exists(mf):
        out += ["## Money, Finland: lab equipment from grant pages", "",
                "From a grant's public equipment list instead of a building. **BioParts** (University of Oulu, ERDF): seven instruments listed, "
                "four tendered so far (each call names the project, 28 to 351 days after the launch news); three still to come by 31 Dec 2027 "
                "(nano liquid chromatography, a vitrification device, a GPU cluster). **AMPEERI** (University of Oulu, Research Council of Finland): "
                "an in situ electron microscope, a nanoscale 3D printer and thin-film fabrication devices, none tendered yet; due by 31 Dec 2028. "
                "Worked example: **Tampere Imaging Facility**'s grant (news 16 Apr 2025, rapid 3D imaging) → \"Fast 3D live cell imaging "
                "microscope\" call 29 Aug 2026, awarded to Carl Zeiss Oy for €452,900 (500 days; linked by content, the call doesn't name the "
                "grant). Cards and checks: `forecasts/money_finland/GRANTS.md`, `sources/fi_grants/BIOPARTS.md`.", ""]
    open(os.path.join(HERE, "FORECASTS.md"), "w").write("\n".join(out))
    print("wrote forecasts/FORECASTS.md")


if __name__ == "__main__":
    main()
