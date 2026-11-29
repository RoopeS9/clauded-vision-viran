"""Render forecasts/forecasts_<date>.json as forecasts/FORECASTS.md (saw / said / will happen cards)."""
import datetime as dt
import glob
import re
import json
import os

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


def v2(c):
    m = re.search(r"completion (\d{4}-\d{2}-\d{2})", c["arithmetic"])
    d = dt.date.fromisoformat(m.group(1))
    return d - dt.timedelta(days=round(12 * 30.44)), d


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
    if door == "FRAMEWORK_CALL_OFF" and owner:
        extra = (" Ask Monetra whether it will use its option years (the first term ends 30 Nov 2026)." if "Monetra" in owner else "")
        exp = re.search(r"expires (\d{4}-\d{2}-\d{2})", c["coverage"] or "")
        if exp and not extra and dt.date.fromisoformat(exp.group(1)) < v2(c)[0]:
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


def main():
    path = sorted(glob.glob(os.path.join(HERE, "forecasts_*.json")))[-1]
    cards = json.load(open(path))
    made = cards[0]["made_on"]
    out = [f"# Furniture calls we expect, not published yet (made {fmt(made)})", "",
           "Each card: what we saw (a verbatim quote, checked against the saved page and against the live page on the day), what we say "
           "(which tender, for which supplier, when, by which rule), and the same-day check that no such call is out yet. Committed in git "
           "before the pitch: the commit time is the proof when the call arrives. Generated by `python -m forecasts.make_forecasts` and "
           "`python -m forecasts.render` from `" + os.path.basename(path) + "`.", "",
           "A forecast counts as right if a furniture call or a club-order decision for the building is dated inside the window "
           "(the year before opening; the earlier, frozen window is scored too; rules in `eval_v3/WINDOW_V2.md`). Halkokari is the one where a public notice is the expected event: show it last.", ""]
    for i, c in enumerate(cards, 1):
        t, s = c["trace"], c["same_day_check"]
        ted_n = s["ted"].get("n")
        door = c["route_frozen_v3"]
        cov = c["coverage"] + (MONETRA_NOTE if "Monetra" in (c["coverage"] or "") else "")
        out += [f"## {i}. {c['project']} ({c['buyer']})",
                f"- **In one line:** {c['buyer']} is building {c['project']}; it opens around {month_year(c)}. We expect its furniture to be "
                f"bought in the year before it opens, between {v2(c)[0].strftime('%-d %b %Y')} and {v2(c)[1].strftime('%-d %b %Y')} (the window {opens(c)}), through {DOOR_PLAIN.get(door, door)}. "
                f"Nothing is out yet (checked {fmt(c['made_on'])}).",
                f"- **Saw:** {fmt(t['published_at'])}, \"{t['quote']}\" ([source]({t['url']})). Quote found in the saved page: "
                f"{'yes' if t['in_snapshot'] else 'no'}; on the live page today: {'yes' if t['in_page_today'] else 'no'}.",
                f"- **Say:** {c['tender'].lower()}, for a furniture supplier, in **the year before it opens: {v2(c)[0].strftime('%-d %b %Y')} to "
                f"{v2(c)[1].strftime('%-d %b %Y')}**. Rule: window v2 = completion − 12 .. 0 months, which passed a locked test on 32 new purchases "
                f"(22 inside, against 8 for the earlier rule; `eval_v3/WINDOW_V2.md`). Our earlier rule ({c['rule']}) said "
                f"{fmt(c['window'][0])} to {fmt(c['window'][1])}. Light today: **{light2(c)}** (green from 6 months before the window).",
                f"- **Which door:** frozen route rule (v2): {ROUTE_WORDS.get(c['route_frozen_v2'], c['route_frozen_v2'])}; frozen v3: "
                f"{ROUTE_WORDS.get(c['route_frozen_v3'], c['route_frozen_v3'])} ({c['route_v3_why']}).",
                f"- **What you will see:** {SEE.get(door, 'unclear.')}",
                f"- **What a supplier does this week:** {this_week(c)}",
                f"- **Who can sell:** {cov}",
                f"- **Not out yet:** checked {s['run_at_utc']} UTC. Hilma: {s['hilma']['n']} furniture notices by {', '.join(c['business_ids'])} "
                f"since {s['hilma']['query'].split('published ')[-1]}; TED: {ted_n} CPV 39 notices with the buyer's name since then, "
                f"none naming the building. Already published: **{'YES, drop this card' if s['already_published'] else 'no'}**.",
                ""]
    out += ["## Flag: a club at the end of its first term",
            "Monetra Oulu's joint loose-furniture framework \"Irtokalusteiden hankinta\" (Hilma EF-12969; Pohjois-Pohjanmaan hyvinvointialue and Iin kunta "
            "are named parties) ends its first term on **30 Nov 2026** and may be extended by two one-year options to 30 Nov 2028. On 29 Nov no new "
            "furniture call by Monetra is in TED or Hilma, so an extension is likely; if not, a new call. Cards 3 and 4 assume the club continues. "
            "Our club check read only the first term (a known limit, now listed in NIGHT_RESULTS).", ""]
    mp = os.path.join(HERE, "money_poland", "RESULT.md")
    if os.path.exists(mp):
        out += ["## Money, Poland (hospital equipment): no open forecast left", "",
                "From grant lists instead of buildings: the Polish health ministry's cardiology funding lists. The big projects added in the "
                "list updates have all tendered already (inside the rule's window); the small ones are invisible on TED. Details and the "
                "check: `forecasts/money_poland/RESULT.md`.", ""]
    open(os.path.join(HERE, "FORECASTS.md"), "w").write("\n".join(out))
    print("wrote forecasts/FORECASTS.md")


if __name__ == "__main__":
    main()
