#!/usr/bin/env python3
"""incident-charts-pptx.py — the chart decks of the two incident datasets, from the masters alone.

    python scripts/incident-charts-pptx.py cyber-incidents|internet-shutdowns [--src CSV] [--out PPTX]

Bill asked for them on 2026-12-21, after the data centres deck. `incident-slides.py` publishes each
as its dataset's charts page. Reads `outputs/datasets/{name}/{name}.csv` and, for the maps,
`site/maturity/data/africa.json`.

Cyber incidents: where; what happened to whom (sector by type); what was harmed; who confirmed it,
South Africa against the rest; what officials did.
Shutdowns & Outages: where; every deliberate cut and platform block on a 2026 timeline; the causes;
how long losses lasted; which services stopped.

Neither deck charts incidents by month: the dataset pages do, and the count follows how closely
the news was swept. Every subtitle is computed, so new rows cannot falsify one.
"""
import argparse, calendar, collections, csv, datetime, io, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slides_lib import (ROOT, TODAY, INK, INK2, FAINT, RULE, PAPER, rgb, deck, text, frame,  # noqa: E402
                        swatch, box, africa, map_names, centroids)
from pptx.util import Inches, Pt  # noqa: E402
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("name", choices=("cyber-incidents", "internet-shutdowns"))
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


def bars(s, x, y, w, rowh, items, cols, lblw, size=14, vmax=None):
    """Horizontal stacked bars: items = [(label, [value per colour])], the total at each bar's end."""
    vmax = vmax or max(sum(v) for _, v in items)
    for i, (lbl, vs) in enumerate(items):
        yy, xx = y + i * rowh, x + lblw
        text(s, x, yy, lblw - 0.12, rowh, lbl, size, align=RIGHT, anchor=MID)
        for v, c in zip(vs, cols):
            if not v: continue
            bw = (w - lblw - 0.6) * v / vmax
            box(s, xx, yy + rowh * 0.18, bw, rowh * 0.64, c, line=PAPER)
            if bw > 0.3 and len(cols) > 1:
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


cyber() if a.name == "cyber-incidents" else shutdowns()
prs.save(out)
print(f"{len(prs.slides)} charts -> {out}")
