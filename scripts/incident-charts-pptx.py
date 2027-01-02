#!/usr/bin/env python3
"""incident-charts-pptx.py — the chart decks of the small datasets, from the masters alone.

    python scripts/incident-charts-pptx.py NAME [--src CSV] [--out PPTX]

NAME: cyber-incidents, internet-shutdowns (Bill, 2026-12-21), sector-systems, digital-trade-protocol
(Bill, 2026-12-31). `incident-slides.py` publishes each
as its dataset's charts page. Reads `outputs/datasets/{name}/{name}.csv` and, for the maps,
`site/maturity/data/africa.json`.

Cyber incidents: where; what happened to whom (sector by type); what was harmed; who confirmed it,
South Africa against the rest; what officials did.
Shutdowns & Outages: where; every deliberate cut and platform block on a 2026 timeline; the causes;
how long losses lasted; which services stopped.
Sector systems: what each sector has running, by function; then, sector by sector, the slides below.
Health: types by status; countries by type; shared products; what DHIS2 does; funders.
Education: a map of which countries have a working EMIS and which only a yearly census; what each running
EMIS holds; then types by status, countries by type, shared products and funders, as for health.
Digital trade protocol: a map by stage; the steps each country has taken; deposits since adoption,
against the main agreement's.

Neither incident deck charts incidents by month: the dataset pages do, and the count follows how closely
the news was swept. Every subtitle is computed, so new rows cannot falsify one.
"""
import argparse, calendar, collections, csv, datetime, io, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slides_lib import (ROOT, TODAY, INK, INK2, FAINT, RULE, PAPER, rgb, deck, text, frame,  # noqa: E402
                        swatch, box, africa, map_names, centroids)
from pptx.util import Inches, Pt  # noqa: E402
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("name", choices=("cyber-incidents", "internet-shutdowns", "sector-systems", "digital-trade-protocol"))
ap.add_argument("--src")
ap.add_argument("--out")
a = ap.parse_args()
rows = list(csv.DictReader(io.open(a.src or ROOT / "outputs" / "datasets" / a.name / f"{a.name}.csv", encoding="utf-8-sig")))
out = a.out or str(ROOT / "Claude outputs" / f"{a.name}-deck-{TODAY}.pptx")

RED, AMBER, BLUE, SKY, NONE = "C84B2F", "D9A23A", "1A63A8", "5FA8DB", "D8D5CC"
SHADES = ["F3D3C8", "E39A84", "C84B2F", "8E2F1B"]          # one hue, light to dark
NAME = map_names()
NAME.update({r["country"]: r["country_name"] for r in rows})
NAME.update({"CIV": "Côte d’Ivoire", "CAF": "Central African Rep.", "STP": "São Tomé and Príncipe"})
MID, RIGHT, CENTRE = MSO_ANCHOR.MIDDLE, PP_ALIGN.RIGHT, PP_ALIGN.CENTER
N = len(rows)
by_country = collections.Counter(r["country"] for r in rows)
prs = deck()


def slide(): return prs.slides.add_slide(prs.slide_layouts[6])
def pct(v, n): return f"{100 * v / max(n, 1):.0f}%"
def ink(col): return "FFFFFF" if col in (RED, BLUE, "8E2F1B") else INK
def low(s): return s[0].lower() + s[1:]
def vals(r, c): return [v.strip() for v in r[c].split("|") if v.strip()]
def count(n, one, many): return f"{n} {one if n == 1 else many}"


def head(s, x, y, t, w=5):
    text(s, x, y, w, 0.3, t, 12, color=FAINT, bold=True)


def legend(s, x, y, items, size=13):
    for lbl, col in items:
        swatch(s, x, y + 0.05, col, 0.18)
        text(s, x + 0.26, y, 4, 0.3, lbl, size, color=INK2)
        x += 0.26 + len(lbl) * 0.082 * size / 13 + 0.4


def bars(s, x, y, w, rowh, items, cols, lblw, size=14, vmax=None, inside=True):
    """Horizontal stacked bars: items = [(label, [value per colour])], the total at each bar's end.
    `inside=False` where each bar is one colour, so its number is not printed twice."""
    vmax = vmax or max(sum(v) for _, v in items)
    for i, (lbl, vs) in enumerate(items):
        yy, xx = y + i * rowh, x + lblw
        text(s, x, yy, lblw - 0.12, rowh, lbl, size, align=RIGHT, anchor=MID)
        for v, c in zip(vs, cols):
            if not v: continue
            bw = (w - lblw - 0.6) * v / vmax
            box(s, xx, yy + rowh * 0.18, bw, rowh * 0.64, c, line=PAPER)
            if inside and bw > 0.3 and len(cols) > 1:
                text(s, xx, yy, bw, rowh, f"{v}", size - 2, color=ink(c), bold=True, align=CENTRE, anchor=MID)
            xx += bw
        text(s, xx + 0.1, yy, 0.6, rowh, f"{sum(vs)}", size, color=INK2, bold=True, anchor=MID)


def shares(s, x, y, w, rowh, items, cols, lblw, unit, size=13):
    """100% bars with the row's count at the end: items = [(label, [value per colour], gap above)]."""
    text(s, x + w - 0.75, y - 0.3, 1.1, 0.3, unit, 11, color=FAINT)
    for lbl, vs, gap in items:
        y += gap
        n, xx, bwid = sum(vs), x + lblw, w - lblw - 0.9
        text(s, x, y, lblw - 0.12, rowh, lbl, size, align=RIGHT, anchor=MID, bold=lbl.startswith("All "))
        for v, c in zip(vs, cols):
            if not v: continue
            bw = bwid * v / n
            box(s, xx, y + rowh * 0.14, bw, rowh * 0.72, c, line=PAPER)
            if bw > 0.45:
                text(s, xx, y, bw, rowh, pct(v, n), size - 1, color=ink(c), bold=True, align=CENTRE, anchor=MID)
            xx += bw
        text(s, xx + 0.15, y, 0.7, rowh, f"{n}", size, color=INK2, anchor=MID)
        y += rowh


def map_slide(title, sub, note, source, edges, unit):
    """Countries shaded by count, the numbers printed on them, beside a ranked list."""
    s = slide()
    frame(s, title, sub, note, source)
    def shade(k):
        v = by_country.get(k, 0)
        return SHADES[sum(v >= e for e in edges) - 1] if v else "E6E3DC"
    _, at = africa(s, shade, 0.6, 1.85, 4.6)
    cen = {**centroids(), "ZMB": (26.0, -14.6), "MOZ": (38.5, -14.3)}   # the ring mean falls on a border
    small = {"CPV", "STP", "GMB", "GNQ", "SYC", "MUS", "COM", "RWA", "BDI", "SWZ", "LSO", "DJI", "GNB", "GAB",
             "BEN", "TGO", "SLE", "LBR", "TUN", "COG", "MWI", "SEN", "ERI", "UGA"}
    for k, v in by_country.items():
        if k in cen and k not in small:
            cx, cy = at(*cen[k])
            text(s, cx - 0.25, cy - 0.12, 0.5, 0.24, str(v), 11, color=ink(shade(k)), bold=True, align=CENTRE, anchor=MID)
    head(s, 5.6, 1.9, unit.upper())
    for i, e in enumerate(edges):
        hi = edges[i + 1] - 1 if i + 1 < len(edges) else None
        lab = f"{e} or more" if hi is None else str(e) if hi == e else f"{e}–{hi}"
        swatch(s, 5.6, 2.3 + i * 0.32, SHADES[i], 0.2)
        text(s, 5.9, 2.26 + i * 0.32, 1.5, 0.3, lab, 12, color=INK2)
    swatch(s, 5.6, 2.3 + len(edges) * 0.32, "E6E3DC", 0.2)
    text(s, 5.9, 2.26 + len(edges) * 0.32, 1.5, 0.3, "None recorded", 12, color=INK2)
    ranked = sorted(by_country, key=lambda c: (-by_country[c], NAME[c]))
    per = max(16, -(-len(ranked) // 2))
    rowh, top = min(0.27, 4.55 / per), by_country[ranked[0]]
    for i, c in enumerate(ranked):
        x, y = 7.3 + (i // per) * 2.95, 1.9 + (i % per) * rowh
        text(s, x, y, 1.6, rowh, NAME[c], 11, align=RIGHT, anchor=MID)
        bw = 0.95 * by_country[c] / top
        box(s, x + 1.7, y + rowh * 0.2, bw, rowh * 0.6, RED)
        text(s, x + 1.76 + bw, y, 0.4, rowh, str(by_country[c]), 11, color=INK2, bold=True, anchor=MID)


def cyber():
    src = "Cyber incidents table"
    seen = f"Incidents since 1 January 2026, as recorded to {TODAY.day} {TODAY:%B %Y}."
    fair = "The table holds what was disclosed and found: a country with more rows may disclose more, not suffer more."
    lead, nlead = by_country.most_common(1)[0]
    once = sum(v == 1 for v in by_country.values())
    map_slide("Where cyber incidents were reported",
              f"{N} incidents in {len(by_country)} countries. {NAME[lead]} has {nlead} of them, {pct(nlead, N)}; "
              f"{once} countries have one each.", f"{seen} {fair}", src, [1, 2, 5, 20], "Incidents")

    # what happened to whom
    s = slide()
    sec = [k for k, _ in collections.Counter(r["sector"] for r in rows).most_common()]
    typ = [k for k, _ in collections.Counter(r["incident_type"] for r in rows).most_common()]
    grid = collections.Counter((r["sector"], r["incident_type"]) for r in rows)
    ns, nt = collections.Counter(r["sector"] for r in rows), collections.Counter(r["incident_type"] for r in rows)
    frame(s, "What happened, and to whom",
          f"{typ[0]} is the most common type, {nt[typ[0]]} of {N} incidents. {sec[0]} and {low(sec[1])} are hit "
          f"most often: {ns[sec[0]]} and {ns[sec[1]]}.",
          f"{seen} Each incident has one sector and one type. Central banks are government; a state-owned bank is finance.", src)
    x0, y0, cw, rh = 3.3, 2.45, 1.14, 0.365
    for j, t in enumerate(typ):
        text(s, x0 + j * cw + 0.04, y0 - 0.65, cw - 0.08, 0.6, t.replace("Intrusion, method not stated", "Intrusion, method unknown"),
             11, color=INK2, align=CENTRE, anchor=MSO_ANCHOR.BOTTOM)
    text(s, x0 + len(typ) * cw, y0 - 0.65, 0.8, 0.6, "All", 12, bold=True, align=CENTRE, anchor=MSO_ANCHOR.BOTTOM)
    top = max(grid.values())
    for i, k in enumerate(sec):
        y = y0 + i * rh
        text(s, 0.6, y, x0 - 0.75, rh, k, 13, align=RIGHT, anchor=MID)
        for j, t in enumerate(typ):
            v = grid[(k, t)]
            c = SHADES[min(3, int(4 * (v - 1) / top))] if v else "F0EDE6"
            box(s, x0 + j * cw, y, cw, rh, c, line=PAPER)
            if v: text(s, x0 + j * cw, y, cw, rh, str(v), 13, color=ink(c), bold=True, align=CENTRE, anchor=MID)
        text(s, x0 + len(typ) * cw, y, 0.8, rh, str(ns[k]), 13, bold=True, align=CENTRE, anchor=MID)
    y = y0 + len(sec) * rh
    text(s, 0.6, y, x0 - 0.75, rh, "All", 13, bold=True, align=RIGHT, anchor=MID)
    for j, t in enumerate(typ):
        text(s, x0 + j * cw, y, cw, rh, str(nt[t]), 13, bold=True, align=CENTRE, anchor=MID)

    # what was harmed
    s = slide()
    eff = collections.defaultdict(collections.Counter)
    for r in rows:
        for v in vals(r, "effect_type"): eff[v][r["effect_status"]] += 1
    order = sorted(eff, key=lambda k: -sum(eff[k].values()))
    poss = sum(r["effect_status"] == "Possible" for r in rows)
    frame(s, "What the incidents harmed",
          f"{order[0]} was exposed or put at risk in {sum(eff[order[0]].values())} of {N} incidents, "
          f"confirmed in {eff[order[0]]['Confirmed']}." if order[0] == "Personal data" else f"{order[0]}: {sum(eff[order[0]].values())} of {N} incidents.",
          f"{seen} One incident can do several kinds of harm, so the bars add to more than {N}. Possible: a confirming source says "
          f"the harm may have happened. That is so in {poss} incidents.", src)
    legend(s, 0.6, 2.0, [("Harm confirmed", RED), ("Harm possible", SHADES[1])])
    bars(s, 0.6, 2.6, 12.1, 0.72, [(k, [eff[k]["Confirmed"], eff[k]["Possible"]]) for k in order], [RED, SHADES[1]], 3.6, 15)

    # who confirmed it, and what officials did: the whole, then South Africa against the rest
    za = [r for r in rows if r["country"] == "ZAF"]
    rest = [r for r in rows if r["country"] != "ZAF"]
    def tally(rs, col, keys):
        c = collections.Counter(r[col] for r in rs); return [c[k] for k in keys]
    s = slide()
    who = ["Organisation", "Government", "Regulator", "Police or court", "Press"]
    wcol = [RED, AMBER, BLUE, SKY, "A8A79E"]
    zo, ro = tally(za, "confirmed_by", who), tally(rest, "confirmed_by", who)
    frame(s, "Who confirmed them",
          f"The organisation hit is the strongest confirmation for {pct(zo[0], len(za))} of South Africa’s incidents and "
          f"{pct(ro[0], len(rest))} of those elsewhere. Police or a court confirmed {ro[3]} elsewhere and {zo[3]} in South Africa.",
          f"{seen} The strongest confirmation held: police or court, then regulator, government, organisation, press. "
          "A state body speaking about its own breach counts as the organisation. Attackers’ claims nobody has confirmed are left out.", src)
    legend(s, 0.6, 2.0, list(zip(["The organisation hit"] + who[1:], wcol)))
    shares(s, 0.6, 2.9, 12.1, 0.8, [("All incidents", tally(rows, "confirmed_by", who), 0), ("South Africa", zo, 0.2),
                                    ("Rest of Africa", ro, 0)], wcol, 2.0, "Incidents", 15)

    s = slide()
    act = ["Arrest or prosecution", "Regulatory action", "Investigation", "Public statement or warning", "None found"]
    acol = [RED, AMBER, BLUE, SKY, NONE]
    al = tally(rows, "response_type", act)
    zr, rr = tally(za, "response_type", act), tally(rest, "response_type", act)
    frame(s, "What officials did about them",
          f"No official response was found for {al[4]} of {N} incidents. {al[0]} led to an arrest or prosecution, "
          f"{zr[0] or 'none'} of them in South Africa.",
          f"{seen} The furthest step by a government body, regulator, police or court; the organisation speaking for itself does not count. "
          "None found is not proof that officials did nothing.", src)
    legend(s, 0.6, 1.85, list(zip(act, acol)))
    shares(s, 0.6, 2.45, 12.1, 0.292, [("All incidents", al, 0), ("South Africa", zr, 0.08), ("Rest of Africa", rr, 0)]
           + [(k, tally([r for r in rows if r["sector"] == k], "response_type", act), 0.12 if not i else 0)
              for i, k in enumerate(sec)], acol, 2.6, "Incidents", 12)


def shutdowns():
    src = "Shutdowns & Outages table"
    seen = f"Losses of service in force at any time since 1 January 2026, as recorded to {TODAY.day} {TODAY:%B %Y}."
    fair = "Counts what our sources reported, not every loss: countries whose press reports network faults have more rows."
    TYPES = ["Shutdown", "Platforms cut off", "Outage"]
    TCOL = [RED, AMBER, BLUE]
    TNAME = ["Shutdown", "Platforms cut off", "Outage"]
    nt = collections.Counter(r["incident_type"] for r in rows)
    lead, nlead = by_country.most_common(1)[0]
    map_slide("Where service was lost",
              f"{N} losses of internet or phone service in {len(by_country)} countries: {count(nt['Outage'], 'outage', 'outages')}, "
              f"{count(nt['Shutdown'], 'shutdown', 'shutdowns')} and {nt['Platforms cut off']} where social media or messaging was cut off. "
              f"{NAME[lead]} has the most, {nlead}.", f"{seen} {fair}", src, [1, 2, 4, 8], "Incidents")

    # timeline of shutdowns and platform cuts
    cuts = [r for r in rows if r["incident_type"] != "Outage"]
    def start(r):
        d = r["date"]; return datetime.date.fromisoformat(d if len(d) == 10 else f"{d}-01")
    cuts.sort(key=lambda r: (start(r), r["incident_id"]))
    ORD = ["Government, announced", "Government, reported", "Armed group", "Disputed or not known"]
    OCOL = [RED, AMBER, BLUE, "A8A79E"]
    y0 = datetime.date(2026, 1, 1)
    span = max(365, (TODAY - y0).days + 1)
    still = sum(r["status"] == "Ongoing" for r in cuts)
    gov = sum(r["ordered_by"].startswith("Government") for r in cuts)
    s = slide()
    frame(s, "Shutdowns and blocked platforms since January 2026",
          f"Governments announced or are reported to have ordered {gov} of {len(cuts)}. Still in force on the latest source held: {still}.",
          f"{seen} Outages are left out. Arrow at the left: began before 2026. Arrow at the right: still off on the latest source, which may be months old. "
          "Dot: no end date held. Starts known only to the month are drawn from the 1st.", src)
    legend(s, 0.6, 1.8, [("Government, announced", OCOL[0]), ("Government, reported", OCOL[1]), ("Armed group", OCOL[2]),
                         ("Disputed or not known", OCOL[3])], 12)
    x, w, top = 4.75, 7.75, 2.45
    rh = min(0.23, 4.1 / len(cuts))
    def px(d): return x + w * min(max((d - y0).days, 0), span) / span
    months = [datetime.date(y0.year + m // 12, m % 12 + 1, 1) for m in range(60)]
    for d in months:
        if (d - y0).days >= span: break
        box(s, px(d), top, 0.008, rh * len(cuts), RULE)
        text(s, px(d) + 0.04, top - 0.23, 0.7, 0.2, f"{d:%b}", 10, color=FAINT)
    def arrow(ax, ay, col, left):
        t = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(ax), Inches(ay), Inches(0.15), Inches(0.13))
        t.rotation = 270 if left else 90
        t.fill.solid(); t.fill.fore_color.rgb = rgb(col); t.line.fill.background(); t.shadow.inherit = False
    for i, r in enumerate(cuts):
        y, col = top + i * rh, dict(zip(ORD, OCOL)).get(r["ordered_by"], "A8A79E")
        place = "" if r["place"] == "Nationwide" else ", " + (low(r["place"]) if r["place"].startswith(("Areas", "Several", "Parts", "Wide")) else r["place"])
        lbl = NAME[r["country"]] + place + (" (platforms)" if r["incident_type"] == "Platforms cut off" else "")
        if len(lbl) > 66: lbl = lbl[:65].rstrip(" ,") + "…"
        text(s, 0.6, y, 4.0, rh, lbl, 10.5, align=RIGHT, anchor=MID)
        d0 = start(r)
        d1 = datetime.date.fromisoformat(r["end_date"]) if len(r["end_date"]) == 10 else TODAY if r["status"] == "Ongoing" else None
        if d1 is None:
            swatch(s, px(d0) - 0.02, y + rh / 2 - 0.065, col, 0.13, oval=True)
            continue
        a0, a1 = px(d0), max(px(d1), px(d0) + 0.06)
        box(s, a0, y + rh * 0.24, a1 - a0, rh * 0.52, col)
        if d0 < y0: arrow(x - 0.13, y + rh / 2 - 0.065, col, True)
        if r["status"] == "Ongoing": arrow(a1 - 0.02, y + rh / 2 - 0.065, col, False)

    # causes
    s = slide()
    cz = collections.defaultdict(collections.Counter)
    for r in rows: cz[r["cause"]][r["incident_type"]] += 1
    order = sorted(cz, key=lambda k: (k == "Not established", -sum(cz[k].values()), k))
    unk = sum(cz["Not established"].values())
    frame(s, "What caused them",
          f"{order[0]} is the cause given most often, in {sum(cz[order[0]].values())} of {N}. "
          f"For {unk} no source establishes a cause.",
          f"{seen} For a deliberate cut this is the occasion it coincided with, not a finding on motive.", src)
    legend(s, 0.6, 1.9, list(zip(TNAME, TCOL)))
    bars(s, 0.6, 2.4, 12.1, min(0.5, 4.1 / len(order)), [(k, [cz[k][t] for t in TYPES]) for k in order], TCOL, 3.2, 14)

    # how long
    s = slide()
    BANDS = ["A day or less", "2 to 7 days", "8 to 31 days", "More than a month", "Still off", "Ended, dates incomplete", "No end reported"]
    def band(r):
        if r["status"] == "Ongoing": return BANDS[4]
        if r["status"] == "End not reported": return BANDS[6]
        if len(r["end_date"]) != 10 or len(r["date"]) != 10:
            # a month-only start still proves more than a month when the end is over 31 days past that month
            if len(r["end_date"]) == 10 and len(r["date"]) == 7:
                y, m = map(int, r["date"].split("-"))
                last = datetime.date(y, m, calendar.monthrange(y, m)[1])
                if (datetime.date.fromisoformat(r["end_date"]) - last).days > 31: return BANDS[3]
            return BANDS[5]
        n = (datetime.date.fromisoformat(r["end_date"]) - start(r)).days
        return BANDS[0] if n <= 1 else BANDS[1] if n <= 7 else BANDS[2] if n <= 31 else BANDS[3]
    bd = collections.defaultdict(collections.Counter)
    for r in rows: bd[band(r)][r["incident_type"]] += 1
    known = sum(sum(bd[b].values()) for b in BANDS[:4])
    frame(s, "How long they lasted",
          f"Both dates are known well enough for {known} of {N}: {sum(bd[BANDS[0]].values())} of those were over within a day and "
          f"{sum(bd[BANDS[3]].values())} ran for more than a month. {sum(bd[BANDS[4]].values())} were still off on the latest source.",
          f"{seen} Length is from the start and end dates, so a loss that crossed midnight counts as a day. "
          "No end reported: no source held says service returned.", src)
    legend(s, 0.6, 2.0, list(zip(TNAME, TCOL)))
    top_ = max(sum(bd[b].values()) for b in BANDS)
    for part, y in ((BANDS[:4], 2.5), (BANDS[4:], 4.8)):
        bars(s, 0.6, y, 12.1, 0.53, [(b, [bd[b][t] for t in TYPES]) for b in part], TCOL, 3.2, 14, vmax=top_)

    # services
    s = slide()
    sv = collections.defaultdict(collections.Counter)
    for r in rows:
        for v in vals(r, "services"): sv[v][r["incident_type"]] += 1
    order = sorted(sv, key=lambda k: -sum(sv[k].values()))
    both = sum({"Internet", "Calls and SMS"} <= set(vals(r, "services")) for r in rows)
    frame(s, "What stopped working",
          f"Internet and calls were lost together in {both} of {N}. Mobile money stopped, or was badly degraded, in {sum(sv['Mobile money'].values())}.",
          f"{seen} One incident can stop several services, so the bars add to more than {N}. "
          "A service is counted only where a source names it.", src)
    legend(s, 0.6, 2.0, list(zip(TNAME, TCOL)))
    bars(s, 0.6, 2.6, 12.1, 0.72, [(k, [sv[k][t] for t in TYPES]) for k in order], TCOL, 3.2, 15)


# Funders are named as each source names them, so they are grouped by pattern, first match wins.
# A name that fits none is counted under "Other": foundations, companies, charities, pooled funds.
FUNDERS = [
    ("US government", r"^US\b|USAID|PEPFAR|^U\.S\.|United States|^CDC$|President's Emergency"),
    ("Global Fund", r"Global Fund"),
    ("World Bank", r"World Bank"),
    ("Gates Foundation", r"Gates Foundation"),
    ("African Development Bank", r"^African Development Bank"),
    ("Gavi", r"^Gavi"),
    ("European Union", r"European Union|^ECHO$"),
    ("UN agencies", r"UNHCR|UN Refugee|Organi[sz]ation for Migration|^IOM$|UNICEF|UNFPA|UNDP|^WHO$|World Health Organization|United Nations|^UN |^FAO$|World Food Programme|^IFAD$|^IAEA$"),
    ("Other governments", r"Enabel|^KfW|^LuxDev|^Belgian |of Indonesia|KOICA|Korea|Japan|JICA|GIZ|BMZ|Sida|Belgium|Netherlands|Canada|^UK |Swiss|AECID|"
                          r"Germany|German |Ireland|Norway|Denmark|Government of France|French Development|Portugal|Camões|Italian|Hungarian|"
                          r"United Kingdom|Brussels|Switzerland|Government of Pakistan|Emirates|Sweden|Finland|Luxembourg|of China|Export-Import Bank|Spain|Jersey|T[uü]rki?y?e|fran[cç]aise de d|Expertise France|TaiwanICDF|Exim Bank of India"),
    ("Global Partnership for Education", r"Global Partnership for Education|^GPE"),
    ("The country’s own state", r"^Government of |Ministry|Department of Health|National Health Insurance|Social Health "
                                r"Authority|^CNAS$|^PADS$|National Trust Fund"),
]


def funder_group(name):
    return next((g for g, p in FUNDERS if re.search(p, name, re.I)), "Other")


def dhis2(src, seen, fair, LEVEL):
    s = slide()
    jobs, pil = collections.defaultdict(set), collections.defaultdict(set)
    for r in rows:
        if "DHIS2" not in vals(r, "product"): continue
        for t in vals(r, "system_type"):
            if r["status"] in LEVEL[0][1]: jobs[t].add(r["country"])
            elif r["status"] in ("Pilot", "Planned"): pil[t].add(r["country"])
    every = sorted(set(jobs) | set(pil), key=lambda t: (-len(jobs[t]), -len(pil[t] - jobs[t]), t))
    more = {k for t in jobs if t != "Routine health statistics" for k in jobs[t]}
    frame(s, "What countries use DHIS2 for",
          f"Free software from the University of Oslo, built to compile routine statistics. {len(more)} countries use it for something else.",
          f"{seen} {fair} Countries are counted once for each job. Systems whose source does not name DHIS2 are left out.", src)
    legend(s, 0.6, 2.0, [("In use or rolling out", RED), ("Pilot or planned only", SHADES[1])])
    head(s, 11.7, 2.03, "Countries", 1.1)
    bars(s, 0.6, 2.5, 12.1, min(0.5, 4.0 / len(every)), [(t, [len(jobs[t]), len(pil[t] - jobs[t])]) for t in every], [RED, SHADES[1]], 3.6, 14)


SECTORS = [("health", "Health"), ("education", "Education"), ("identity", "Identity"), ("agriculture", "Agriculture and land"), ("finance", "Public finance")]


def sectors():
    """The sectors side by side, then each sector's own slides with the rows narrowed to it."""
    global rows, N, by_country
    every, src = rows, "Sector systems table"
    s = slide()
    held, kinds = collections.defaultdict(set), collections.defaultdict(set)
    for r in every:
        for f in vals(r, "function"):
            kinds[f].add(r["sector"])
            if r["status"] in ("In use", "Rolling out"): held[f, r["sector"]].add(r["country"])
    def n(f, k): return len(held[f, k])
    cols = [(k, lbl) for k, lbl in SECTORS if any(k in v for v in kinds.values())]
    # by the average of the sectors that record it, so a function of one sector is not pushed down for being alone
    order = sorted(kinds, key=lambda f: (-sum(n(f, k) for k in kinds[f]) / len(kinds[f]), f))
    def ends(f):
        # finance running payments is what it is for, so that cell is no finding
        k = [x for x in cols if x[0] in kinds[f] and (f, x[0]) != ("Payments and finance", "finance")]
        return max(k, key=lambda x: n(f, x[0])), min(k, key=lambda x: n(f, x[0]))
    gap = max((f for f in order if len(kinds[f]) > 1), key=lambda f: n(f, ends(f)[0][0]) - n(f, ends(f)[1][0]))
    (h, hl), (e, el) = ends(gap)
    frame(s, "What each sector has running",
          f"Number of countries with a system in use or rolling out. The widest difference is in {low(gap)}: {n(gap, h)} for {low(hl)}, {n(gap, e)} for {low(el)}.",
          f"Public systems recorded to {TODAY.day} {TODAY:%B %Y}, of 54 countries. A gap means no source was found, not that there is no system. "
          "Administration is running hospitals, schools, state land or budgets. Registers are official lists: of sites, qualifications, births, land, state property. "
          "Service delivery is work of the sector’s own, such as laboratory tests, examinations, passports, advice to farmers or trade permits.", src)
    # a grid, sectors across: a new sector is one more column, where grouped bars grew a bar in every row
    EDGES = [(0, 13), (14, 27), (28, 40), (41, 54)]
    def shade(v): return SHADES[next(i for i, (_, hi) in enumerate(EDGES) if v <= hi)]
    x = 0.6
    text(s, x, 1.72, 1.1, 0.3, "Countries", 12, color=FAINT, bold=True)
    for i, (lo, hi) in enumerate(EDGES):
        swatch(s, x + 1.1 + i * 1.05, 1.76, SHADES[i], 0.18)
        text(s, x + 1.36 + i * 1.05, 1.71, 0.8, 0.3, f"{lo}–{hi}", 12, color=INK2)
    text(s, x + 5.5, 1.71, 5, 0.3, "–  not a job we record for that sector", 12, color=INK2)
    y, gx, rh = 2.72, 3.6, 3.78 / len(order)
    cw = min(1.8, 9.1 / len(cols))
    for j, (k, lbl) in enumerate(cols):
        text(s, gx + j * cw + 0.04, y - 0.58, cw - 0.08, 0.52, lbl, 13 if cw > 1.2 else 11, bold=True, align=CENTRE, anchor=MSO_ANCHOR.BOTTOM)
    for i, f in enumerate(order):
        yy = y + i * rh
        text(s, 0.6, yy, gx - 0.75, rh, f, 14, align=RIGHT, anchor=MID)
        for j, (k, _) in enumerate(cols):
            v = n(f, k) if k in kinds[f] else None
            if v is not None: box(s, gx + j * cw, yy, cw, rh, shade(v), line=PAPER)
            text(s, gx + j * cw, yy, cw, rh, "–" if v is None else str(v), 13, color=FAINT if v is None else ink(shade(v)), bold=v is not None, align=CENTRE, anchor=MID)
    for key, _ in cols:
        rows = [r for r in every if r["sector"] == key]
        N, by_country = len(rows), collections.Counter(r["country"] for r in rows)
        {"health": health, "education": education, "identity": identity, "agriculture": agriculture, "finance": finance}[key](src)


def health(src):
    systems(src, f"Public health systems recorded to {TODAY.day} {TODAY:%B %Y}.", 4, "health")


def education(src):
    seen = f"Public education systems recorded to {TODAY.day} {TODAY:%B %Y}."
    EMIS, CENSUS, RUN = "Education management (EMIS)", "Annual education census", ("In use", "Rolling out")
    WIDE = ("Most sites nationally", "All intended sites")
    test = "An EMIS is updated at least each term and holds two or more of: administration, attendance, learning outcomes, pupil movement."
    emis = [r for r in rows if EMIS in vals(r, "system_type")]
    def place(k):
        mine = [r for r in emis if r["country"] == k]
        if any(r["status"] in RUN and r["scale"] in WIDE for r in mine): return 0
        if any(r["status"] in RUN for r in mine): return 1
        if any(r["country"] == k and r["status"] in RUN and CENSUS in vals(r, "system_type") for r in rows): return 2
        return 3
    GROUPS = [("An EMIS covering most or all schools it is meant for", "0F3D66"), ("An EMIS in part of the country, or its reach not stated", SKY),
              ("No working EMIS found: only a yearly census", RED), ("Neither found running", "A8A79E")]
    at = {k: place(k) for k in by_country}
    pupils = {r["country"] for r in rows if r["status"] in RUN and "Learner and school records" in vals(r, "system_type")}
    if {k for k in at if at[k] == 3} <= pupils:
        GROUPS[3] = ("Neither found running, but a register of pupils is", "A8A79E")
    n = collections.Counter(at.values())

    # map
    s = slide()
    frame(s, "Which countries have a working EMIS",
          f"{n[0] + n[1]} of {len(by_country)} countries have one in use or rolling out. In {n[2]} we found only a yearly school census, often called an EMIS.",
          f"{seen} {test} A gap in our sources can make a country look worse than it is.", src)
    africa(s, lambda k: GROUPS[at[k]][1] if k in at else None, 0.6, 1.85, 4.6)
    y = 1.95
    for i, (lbl, c) in enumerate(GROUPS):
        names = ", ".join(sorted(NAME[k] for k in at if at[k] == i))
        if not names: continue
        swatch(s, 6.0, y + 0.05, c, 0.22)
        text(s, 6.4, y, 5.6, 0.32, lbl, 15, bold=True)
        text(s, 11.9, y, 0.8, 0.32, str(n[i]), 15, bold=True, align=RIGHT)
        lines = -(-len(names) // 82)
        text(s, 6.4, y + 0.32, 5.9, 0.2 * lines + 0.1, names, 12, color=INK2)
        y += 0.62 + 0.2 * lines

    # what a running EMIS holds
    s = slide()
    run = [r for r in emis if r["status"] in RUN]
    KINDS = ["Administration", "Attendance", "Learning outcomes", "Pupil movement"]
    holds = {k: sum(k in vals(r, "data_held") for r in run) for k in KINDS}
    order = sorted(KINDS, key=lambda k: (-holds[k], k))
    full = sum(all(k in vals(r, "data_held") for k in KINDS) for r in run)
    frame(s, "What a working EMIS holds",
          f"{full} of {len(run)} systems are shown holding all four kinds of data. The least common is {low(order[-1])}: {holds[order[-1]]}.",
          f"{seen} Systems in use or rolling out. Counted only where a source says so. Administration: enrolment, staff, buildings, money. "
          "Pupil movement: transfers, repetition, dropping out.", src)
    head(s, 11.7, 2.03, "Systems", 1.1)
    bars(s, 0.6, 2.5, 12.1, 0.9, [(k, [holds[k]]) for k in order], [RED], 3.0, 16)
    systems(src, seen, 2, "education")


def identity(src):
    seen = f"Public identity systems recorded to {TODAY.day} {TODAY:%B %Y}."
    RUN = ("In use", "Rolling out")
    def runs(k, *types): return any(r["country"] == k and r["status"] in RUN and set(types) & set(vals(r, "system_type")) for r in rows)
    def place(k):
        if not runs(k, "National ID", "Population register"): return 2
        return 0 if runs(k, "Authentication and digital ID") else 1
    GROUPS = [("A national ID, and a running checking service", "0F3D66"), ("A national ID, but no checking service found", SKY),
              ("No national ID system found running", "A8A79E")]
    at = {k: place(k) for k in by_country}
    n = collections.Counter(at.values())
    s = slide()
    frame(s, "Where others can check a person’s identity",
          f"{n[0] + n[1]} of {len(by_country)} countries have a national ID system in use or rolling out. In {n[0]}, banks, agencies or websites can check identity through a running service.",
          f"{seen} A checking service is an online or offline identity check, a shared login, a mobile ID or an ID wallet. "
          "A gap means no source was found, not that there is no system.", src)
    africa(s, lambda k: GROUPS[at[k]][1] if k in at else None, 0.6, 1.85, 4.6)
    y = 1.95
    for i, (lbl, c) in enumerate(GROUPS):
        names = ", ".join(sorted(NAME[k] for k in at if at[k] == i))
        if not names: continue
        swatch(s, 6.0, y + 0.05, c, 0.22)
        text(s, 6.4, y, 5.6, 0.32, lbl, 15, bold=True)
        text(s, 11.9, y, 0.8, 0.32, str(n[i]), 15, bold=True, align=RIGHT)
        lines = -(-len(names) // 82)
        text(s, 6.4, y + 0.32, 5.9, 0.2 * lines + 0.1, names, 12, color=INK2)
        y += 0.62 + 0.2 * lines

    # the companies behind them
    s = slide()
    live = [r for r in rows if r["status"] in RUN]
    where, jobs = collections.defaultdict(set), collections.Counter()
    for r in live:
        # Thales bought Gemalto in 2019; IOM is no company
        for v in {"Thales (with Gemalto)" if v in ("Thales", "Gemalto") else v for v in vals(r, "supplier")} - {"International Organization for Migration"}: where[v].add(r["country"]); jobs[v] += 1
    top = sorted((v for v in where if len(where[v]) >= 2), key=lambda v: (-len(where[v]), -jobs[v], v.lower()))[:14]
    known = sum(bool(r["supplier"]) for r in live)
    frame(s, "The companies behind identity systems",
          f"{top[0]} supplies systems in use or rolling out in {len(where[top[0]])} countries, more than any other company we found.",
          f"{seen} Companies found in two or more countries. A source names the supplier for {known} of {len(live)} systems in use or rolling out. "
          "A company counts where a source says it built or supplied the system, or a part of it.", src)
    head(s, 11.7, 1.93, "Countries", 1.1)
    bars(s, 0.6, 2.4, 12.1, min(0.5, 4.1 / len(top)), [(v, [len(where[v])]) for v in top], [RED], 4.2, 14)
    systems(src, seen, 2, "identity")


def agriculture(src):
    seen = f"Public agriculture and land systems recorded to {TODAY.day} {TODAY:%B %Y}."
    RUN = ("In use", "Rolling out")
    def runs(k, t): return any(r["country"] == k and r["status"] in RUN and t in vals(r, "system_type") for r in rows)
    GROUPS = [("Both a land register and a farmer register", "0F3D66"), ("A land register only", SKY),
              ("A farmer register only", AMBER), ("Neither found running", "A8A79E")]
    at = {k: 3 - 2 * runs(k, "Land registration") - runs(k, "Farmer registry") for k in by_country}
    at = {k: v if v in (0, 3) else 1 if runs(k, "Land registration") else 2 for k, v in at.items()}
    n = collections.Counter(at.values())
    s = slide()
    frame(s, "Where land and farmers are on a computer register",
          f"{n[0] + n[1]} of {len(by_country)} countries have a land registration system in use or rolling out, {n[0] + n[2]} a farmer register, and {n[0]} both.",
          f"{seen} A system counts even where it covers a few districts or one state. A farmer register outlasts one project and serves more than one programme. "
          "A gap means no source was found, not that there is no system.", src)
    africa(s, lambda k: GROUPS[at[k]][1] if k in at else None, 0.6, 1.85, 4.6)
    y = 1.95
    for i, (lbl, c) in enumerate(GROUPS):
        names = ", ".join(sorted(NAME[k] for k in at if at[k] == i))
        if not names: continue
        swatch(s, 6.0, y + 0.05, c, 0.22)
        text(s, 6.4, y, 5.6, 0.32, lbl, 15, bold=True)
        text(s, 11.9, y, 0.8, 0.32, str(n[i]), 15, bold=True, align=RIGHT)
        lines = -(-len(names) // 82)
        text(s, 6.4, y + 0.32, 5.9, 0.2 * lines + 0.1, names, 12, color=INK2)
        y += 0.62 + 0.2 * lines

    # farmers on the registers: the largest register of each country, since two may hold the same people
    s = slide()
    best = {}
    for r in rows:
        if r["status"] in RUN and "Farmer registry" in vals(r, "system_type") and r["people_registered"]:
            if r["country"] not in best or int(r["people_registered"]) > int(best[r["country"]]["people_registered"]): best[r["country"]] = r
    top = sorted(best.values(), key=lambda r: -int(r["people_registered"]))[:15]
    def size(v): return f"{v / 1e6:.1f} million" if v >= 1e6 else f"{v:,}"
    frame(s, "How many farmers are registered",
          f"{NAME[top[0]['country']]}’s register is the largest with a published figure: {size(int(top[0]['people_registered']))} farmers.",
          f"{seen} The largest register in each country, in use or rolling out, and the year of its figure. {len(best)} countries have one; "
          "the largest are shown. Registers differ in who counts as a farmer: some list households, some one crop.", src)
    peak, rh = int(top[0]["people_registered"]), 4.5 / len(top)
    for i, r in enumerate(top):
        v, y = int(r["people_registered"]), 1.95 + i * rh
        text(s, 0.6, y, 3.0, rh, f"{NAME[r['country']]}, {r['people_date'][:4]}", 14, align=RIGHT, anchor=MID)
        w = 7.4 * v / peak
        box(s, 3.75, y + rh * 0.14, max(w, 0.02), rh * 0.72, RED, line=PAPER)
        text(s, 3.83 + w, y, 1.6, rh, size(v), 13, color=INK2, bold=True, anchor=MID)
    systems(src, seen, 2, "agriculture")


def grouped(src, title, sub, note, groups, at):
    """A map in groups of countries, with their names beside it: groups = [(label, colour)], at = {country: index}."""
    s = slide()
    n = collections.Counter(at.values())
    frame(s, title, sub, note, src)
    africa(s, lambda k: groups[at[k]][1] if k in at else None, 0.6, 1.85, 4.6)
    y = 1.95
    for i, (lbl, c) in enumerate(groups):
        names = ", ".join(sorted(NAME[k] for k in at if at[k] == i))
        if not names: continue
        swatch(s, 6.0, y + 0.05, c, 0.22)
        text(s, 6.4, y, 5.6, 0.32, lbl, 15, bold=True)
        text(s, 11.9, y, 0.8, 0.32, str(n[i]), 15, bold=True, align=RIGHT)
        lines = -(-len(names) // 82)
        text(s, 6.4, y + 0.32, 5.9, 0.2 * lines + 0.1, names, 12, color=INK2)
        y += 0.62 + 0.2 * lines


def finance(src):
    seen = f"Public finance systems recorded to {TODAY.day} {TODAY:%B %Y}."
    RUN, fair = ("In use", "Rolling out"), "A gap means no source was found, not that there is no system."
    def has(k, t, *st): return [r for r in rows if r["country"] == k and t in vals(r, "system_type") and r["status"] in st]

    INV = "E-invoicing and fiscal devices"
    at = {k: 0 if has(k, INV, *RUN) else 1 if has(k, INV, "Pilot", "Planned") else 2 for k in by_country}
    n = collections.Counter(at.values())
    grouped(src, "Electronic invoices, tills and tax stamps",
            f"{n[0]} of {len(by_country)} countries use at least one of them to check tax, or are rolling one out. {n[1]} more have a pilot or a plan.",
            f"{seen} Invoices and tills report sales to the tax office; electronic stamps mark taxed goods such as drinks and tobacco. Many apply to some businesses only. {fair}",
            [("In use or rolling out", "0F3D66"), ("Pilot or planned", SKY), ("None found", "A8A79E")], at)

    def custom(k):
        run = has(k, "Customs", *RUN)
        if any("ASYCUDA" in p for r in run for p in vals(r, "product")): return 0
        return 1 if run else 2
    at = {k: custom(k) for k in by_country}
    n = collections.Counter(at.values())
    grouped(src, "What customs runs on",
            f"{n[0]} of {len(by_country)} countries run customs on ASYCUDA, software from the United Nations trade body, UNCTAD. {n[1]} use something else.",
            f"{seen} Systems in use or rolling out. Some countries run ASYCUDA under a name of their own, and some run a second system beside it. {fair}",
            [("ASYCUDA, in any version", "0F3D66"), ("Another system", AMBER), ("None found running", "A8A79E")], at)
    systems(src, seen, 2, "finance")


def systems(src, seen, fewest, sector):
    """The slides the sectors share; `fewest` is how many countries a product needs to be shown."""
    fair = "A gap means no source was found, not that there is no system."
    live = [r for r in rows if r["status"] in ("In use", "Rolling out")]
    places = len(by_country)
    STAT = [("In use", ["In use"], RED), ("Rolling out", ["Rolling out"], SHADES[1]), ("Pilot", ["Pilot"], AMBER),
            ("Planned", ["Planned"], SKY), ("Unconfirmed or stopped", ["Unconfirmed", "Discontinued"], "A8A79E")]

    # types by status
    s = slide()
    kinds = collections.defaultdict(collections.Counter)
    for r in rows:
        for t in vals(r, "system_type"): kinds[t][r["status"]] += 1
    order = sorted(kinds, key=lambda k: (-sum(kinds[k].values()), k))
    plan = max(order, key=lambda k: kinds[k]["Planned"])
    frame(s, f"What {sector} systems do, and which are in use",
          f"{len(live):,} of {N:,} systems are in use or rolling out. The most still only planned are for {low(plan)}: "
          f"{kinds[plan]['Planned']} of {sum(kinds[plan].values())}.",
          f"{seen} A system that does two jobs is counted in both. In use and rolling out need evidence from 2020 or later. "
          "Unconfirmed: it once ran, and nothing since 2020 shows that it still does.", src)
    legend(s, 0.6, 1.85, [(n_, c) for n_, _, c in STAT])
    bars(s, 0.6, 2.35, 12.1, 4.15 / len(order), [(k, [sum(kinds[k][v] for v in vs) for _, vs, _ in STAT]) for k in order],
         [c for _, _, c in STAT], 3.6, 13)

    # countries by type
    s = slide()
    LEVEL = [("In use or rolling out", ("In use", "Rolling out"), RED), ("Pilot only", ("Pilot",), AMBER), ("Planned only", ("Planned",), SKY)]
    held = collections.defaultdict(set)
    for r in rows:
        for t in vals(r, "system_type"): held[(t, r["country"])].add(r["status"])
    def level(t, k): return next((i for i, (_, ss, _) in enumerate(LEVEL) if held[(t, k)] & set(ss)), None)
    run = {t: sum(level(t, k) == 0 for k in by_country) for t in kinds}
    order = sorted(kinds, key=lambda t: (-run[t], t))
    frame(s, f"Which kinds of {sector} system each country has",
          f"Most widespread: {low(order[0])}, in use or rolling out in {run[order[0]]} of {places} countries. "
          f"Least: {low(order[-1])}, in {run[order[-1]]}.",
          f"{seen} {fair} Some countries publish far more than others. Pale: none found, or only a system that has stopped or cannot be confirmed.", src)
    legend(s, 0.6, 1.6, [(n_, c) for n_, _, c in LEVEL] + [("None found running or planned", "E6E3DC")], 12)
    cols = sorted(by_country, key=lambda k: NAME[k])
    x0, y0 = 3.35, 3.2
    cw, rh = 8.85 / len(cols), 3.3 / len(order)
    for j, k in enumerate(cols):
        tb = text(s, x0 + (j + 0.5) * cw - 0.65, y0 - 0.05 - 0.65 - cw / 2, 1.3, cw, NAME[k], 9, color=INK2, anchor=MID)
        tb.rotation, tb.text_frame.word_wrap = 270, False
    for i, t in enumerate(order):
        y = y0 + i * rh
        text(s, 0.4, y, x0 - 0.52, rh, t, 11.5, align=RIGHT, anchor=MID)
        for j, k in enumerate(cols):
            v = level(t, k)
            box(s, x0 + j * cw, y, cw, rh, "E6E3DC" if v is None else LEVEL[v][2], line=PAPER)
        text(s, x0 + len(cols) * cw + 0.08, y, 0.45, rh, str(run[t]), 12, color=INK2, bold=True, anchor=MID)

    # products
    s = slide()
    where, free = collections.defaultdict(set), {}
    for r in live:
        for p in vals(r, "product"): where[p].add(r["country"])
    for r in rows:                                              # a licence is the row's only where it names one product
        if len(vals(r, "product")) == 1 and r["licence_type"]: free[vals(r, "product")[0]] = r["licence_type"]
    top = sorted((p for p in where if len(where[p]) >= fewest), key=lambda p: (-len(where[p]), p.lower()))[:16]
    named = sum(bool(r["product"]) for r in live)
    frame(s, f"The {sector} software many countries share",
          (f"{top[0]} and {top[1]} are each in use or rolling out in {len(where[top[0]])} of {places} countries."
           if len(where[top[0]]) == len(where[top[1]]) else
           f"{top[0]} is in use or rolling out in {len(where[top[0]])} of {places} countries. "
           f"The next most widespread, {top[1]}, is in {len(where[top[1]])}."),
          f"{seen} Products in {"four" if fewest == 4 else "two"} or more countries. A source names the product for {named:,} of the {len(live):,} systems "
          "in use or rolling out; the rest are custom built or not known.", src)
    def lic(p): return 0 if free.get(p) == "Open source" else 1
    legend(s, 0.6, 1.9, [("Open source", RED), ("Other licence, or not known", "A8A79E")])
    head(s, 11.7, 1.93, "Countries", 1.1)
    bars(s, 0.6, 2.4, 12.1, min(0.6, 4.1 / len(top)), [(p, [len(where[p]), 0] if not lic(p) else [0, len(where[p])]) for p in top], [RED, "A8A79E"], 3.0, 14, inside=False)

    # what DHIS2 does: health's question
    if sector == "health":
        dhis2(src, seen, fair, LEVEL)

    # funders
    s = slide()
    sysn, ctry = collections.Counter(), collections.defaultdict(set)
    paid = [r for r in live if vals(r, "funder")]
    for r in paid:
        for g in {funder_group(v) for v in vals(r, "funder")}: sysn[g] += 1; ctry[g].add(r["country"])
    order = sorted(sysn, key=lambda g: (g == "Other", -sysn[g], g))
    own = "The country’s own state"
    frame(s, f"Who has paid for {sector} systems",
          f"{order[0]}{'’' if order[0].endswith('s') else ''} money is behind {sysn[order[0]]} of the {len(paid)} systems whose funder is known. "
          f"The country’s own state is named for {sysn[own]}.",
          f"{seen} Systems in use or rolling out. No funder was found for {len(live) - len(paid):,} of {len(live):,}. Donors tend to publish what they pay for, "
          "so state money is probably undercounted. A system with several funders counts for each; some of the funding has ended.", src)
    text(s, 3.6, 1.95, 3, 0.3, "Systems", 12, color=FAINT, bold=True)
    text(s, 11.3, 1.95, 1.4, 0.3, "Countries", 12, color=FAINT, bold=True, align=RIGHT)
    rh = 4.1 / len(order)
    bars(s, 0.6, 2.35, 10.7, rh, [(g, [sysn[g], 0] if g != own else [0, sysn[g]]) for g in order], [RED, BLUE], 3.0, 15, inside=False)
    for i, g in enumerate(order):
        text(s, 11.3, 2.35 + i * rh, 1.4, rh, str(len(ctry[g])), 15, color=INK2, align=RIGHT, anchor=MID)


def trade():
    src = "Digital trade protocol table"
    seen = f"Position found to {TODAY.day} {TODAY:%B %Y}."
    NEEDED = 22                                                  # Protocol art. 47(2), Agreement art. 23(2)
    STAGES = [("Domesticated", "In national law", "0F3D66"), ("Deposited", "Ratification deposited", BLUE), ("Parliament", "In parliament", "8E2F1B"),
              ("Cabinet approval", "Cabinet approval", RED), ("Assessment", "National law reviewed or under review", SHADES[1])]
    by = {r["country"]: r for r in rows}
    bound = [r for r in rows if r["deposit_date"] or r["stage"] in ("Deposited", "Domesticated")]
    out_ = [r for r in rows if r["stage"] == "None found" and r["agreement"] != "In force"]
    none = [r for r in rows if r["stage"] == "None found" and r["agreement"] == "In force"]
    moved = [r for r in rows if r["stage"] != "None found"]
    n_bound = f"{len(bound) or 'No'} {'country has' if len(bound) == 1 else 'countries have' if bound else 'country has'}"

    # map
    s = slide()
    frame(s, "How far each country has got",
          f"{n_bound} deposited a ratification of the AfCFTA Protocol on Digital Trade. {NEEDED} are needed. "
          f"{len(moved)} of {N} have taken a step.",
          f"{seen} The furthest step a source shows. No step found is not proof that none was taken. Only the deposit binds a country; "
          "a country must be bound by the main AfCFTA agreement first.", src)
    col = {st: c for st, _, c in STAGES}
    def shade(k):
        r = by.get(k)
        if not r: return None
        return col.get(r["stage"]) or ("A8A79E" if r["agreement"] != "In force" else "E6E3DC")
    africa(s, shade, 0.6, 1.85, 4.6)
    y = 2.0
    groups = [(lbl, c, [r for r in rows if r["stage"] == st]) for st, lbl, c in STAGES]
    groups += [("No step found", "E6E3DC", none), ("Not yet bound by the main agreement", "A8A79E", out_)]
    for lbl, c, rs in groups:
        swatch(s, 6.0, y + 0.05, c, 0.22)
        text(s, 6.4, y, 5.6, 0.32, lbl, 15, bold=True)
        text(s, 11.9, y, 0.8, 0.32, str(len(rs)), 15, bold=True, align=RIGHT)
        names = ", ".join(sorted(NAME[r["country"]] for r in rs)) if len(rs) <= 14 else ""
        if names: text(s, 6.4, y + 0.3, 5.5, 0.5, names, 12, color=INK2)
        y += 0.42 if not names else 0.68 if len(names) < 75 else 0.88

    # steps taken
    s = slide()
    rank = {st: i for i, (st, _, _) in enumerate(STAGES)}
    moved.sort(key=lambda r: (rank[r["stage"]], r["assessment"] != "Completed", NAME[r["country"]]))
    def when(d):
        p = d.split("-")
        return p[0] if len(p) == 1 else f"{calendar.month_name[int(p[1])][:3]} {p[0]}"
    def cell(r, k):
        """(text, colour) for one step, or None where no source shows it."""
        past = rank[r["stage"]]
        if k == 0:
            if r["assessment"] in ("", "None found"): return None
            d = f", {when(r['assessment_date'])}" if r["assessment_date"] else ""
            return r["assessment"] + d, RED if r["assessment"] == "Completed" else SHADES[0]
        if k == 1:
            if r["cabinet_date"]: return f"Approved, {when(r['cabinet_date'])}", RED
            return ("Approved, date not held", RED) if "cabinet approval" in r["summary"].lower() and past < rank["Cabinet approval"] else None
        if k == 2:
            if not r["parliament"]: return None
            d = f", {when(r['parliament_date'])}" if r["parliament_date"] else ""
            return r["parliament"] + d, RED if r["parliament"] == "Approved" else SHADES[0]
        return (f"Deposited, {when(r['deposit_date'])}", RED) if r["deposit_date"] else None
    done = sum(r["assessment"] == "Completed" for r in moved)
    frame(s, "The steps taken so far",
          f"{len(moved)} countries have started. {done} have finished reviewing their law against the protocol; "
          f"{sum(bool(cell(r, 1)) for r in moved)} have cabinet approval.",
          f"{seen} Countries with no step found are left out. Empty: no source shows the step. A country need not review its law before it ratifies. "
          "Reviews are dated by when they were validated, published or last reported.", src)
    legend(s, 0.6, 1.75, [("Step completed", RED), ("Under way or in part", SHADES[0]), ("No source found", "F0EDE6")])
    x0, y0, cw = 2.7, 2.65, 2.5
    rh = min(0.4, 3.85 / max(len(moved), 1))
    for k, t in enumerate(("Review of national law", "Cabinet", "Parliament", "Deposit with the AU")):
        text(s, x0 + k * cw, y0 - 0.35, cw, 0.3, t, 13, color=INK2, bold=True, align=CENTRE)
    for i, r in enumerate(moved):
        y = y0 + i * rh
        text(s, 0.6, y, x0 - 0.75, rh, NAME[r["country"]], 13, align=RIGHT, anchor=MID)
        for k in range(4):
            c = cell(r, k)
            box(s, x0 + k * cw, y, cw, rh, c[1] if c else "F0EDE6", line=PAPER)
            if c: text(s, x0 + k * cw, y, cw, rh, c[0], 12, color=ink(c[1]), align=CENTRE, anchor=MID)

    # deposits since adoption, against the main agreement
    s = slide()
    D = datetime.date
    main0, prot0, annex = D(2018, 3, 21), D(2024, 2, 18), D(2025, 2, 16)      # adoption: AU treaty pages
    def months(a_, b_): return (b_ - a_).days / 30.4375
    # the Sahrawi Republic is a party and not among the 54: the 22nd deposit was its own (AU, 29 April 2019)
    md = sorted([months(main0, D.fromisoformat(r["agreement_date"])) for r in rows if r["agreement_date"]] + [months(main0, D(2019, 4, 30))])
    pd = sorted(months(prot0, D.fromisoformat(r["deposit_date"])) for r in rows if r["deposit_date"])
    now = months(prot0, TODAY)
    then = sum(m <= now for m in md)
    frame(s, "Deposits since adoption, against the main agreement",
          f"The main AfCFTA agreement had its {NEEDED}nd deposit {int(md[NEEDED - 1])} months after it was adopted, and {then} after {int(now)} months. "
          f"The digital trade protocol, {int(now)} months on, has {len(pd) or 'none'}.",
          "Main agreement adopted 21 March 2018, protocol 18 February 2024. Deposit dates are from the African Union’s status list. The main agreement’s "
          "count includes the Sahrawi Republic, which is not among the 54 countries in the table.", src)
    span = max(48, 12 * (int(now) // 12 + 1))
    ymax = 10 * (sum(m <= span for m in md) // 10 + 1)
    px, py, pw, ph = 1.2, 2.1, 9.0, 3.85
    def X(m): return px + pw * m / span
    def Y(v): return py + ph * (1 - v / ymax)
    for v in range(0, ymax + 1, 10):
        box(s, px, Y(v), pw, 0.008, RULE)
        text(s, px - 0.55, Y(v) - 0.12, 0.45, 0.24, str(v), 12, color=FAINT, align=RIGHT, anchor=MID)
    for m in range(0, span + 1, 6):
        text(s, X(m) - 0.3, py + ph + 0.06, 0.6, 0.24, str(m), 12, color=FAINT, align=CENTRE)
    text(s, px, py + ph + 0.3, pw, 0.26, "Months since adoption", 12, color=FAINT, align=CENTRE)
    for i in range(60): box(s, px + pw * i / 60, Y(NEEDED) - 0.008, pw / 110, 0.016, INK2)
    text(s, px + pw + 0.15, Y(NEEDED) - 0.3, 2.5, 0.6, f"{NEEDED} deposits: enters into force 30 days later", 12, color=INK2, anchor=MID)
    def steps(ms, end, c):
        th, prev, v = 0.045, 0, 0
        for m in [m for m in ms if m <= end] + [None]:
            x1 = X(end if m is None else m)
            box(s, X(prev), Y(v) - th / 2, x1 - X(prev) + th / 2, th, c)
            if m is None: break
            box(s, x1 - th / 2, Y(v + 1) - th / 2, th, Y(v) - Y(v + 1) + th, c)
            prev, v = m, v + 1
        return v
    a_, b_ = steps(md, span, "A8A79E"), steps(pd, now, RED)
    text(s, px + pw + 0.15, Y(a_) - 0.3, 2.2, 0.6, f"Main agreement: {a_} after {span} months", 14, color=INK2, bold=True, anchor=MID)
    swatch(s, X(now) - 0.08, Y(b_) - 0.08, RED, 0.16, oval=True)
    text(s, X(now) - 2.6, Y(b_) - 0.45, 3.4, 0.3, f"Digital trade protocol, now: {b_}", 14, color=RED, bold=True)
    ax = X(months(prot0, annex))
    box(s, ax, Y(0) - 0.4, 0.012, 0.4, RED)
    text(s, ax + 0.08, Y(0) - 0.42, 1.5, 0.36, "Annexes adopted", 11, color=RED, anchor=MID)


{"cyber-incidents": cyber, "internet-shutdowns": shutdowns, "sector-systems": sectors, "digital-trade-protocol": trade}[a.name]()
prs.save(out)
print(f"{len(prs.slides)} charts -> {out}")
