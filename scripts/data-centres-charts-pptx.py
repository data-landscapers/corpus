#!/usr/bin/env python3
"""data-centres-charts-pptx.py — the data-centres deck, rebuilt from the published table alone.

    python scripts/data-centres-charts-pptx.py [--src CSV] [--out PPTX]

Reads `outputs/datasets/data-centres/data-centres.csv` (the master the dataset page publishes),
`site/datasets/data-centres/data-centres-changes.csv` (the change log) and, for the maps,
`site/maturity/data/africa.json`. Bill asked for it on 2026-12-18, modelled on the finance deck.
Running order (ORDER, below):

T. Title slide.
1. Corpus tracks every data centre: the table's size, and its additions and updates by month.
2. Where the data centres are: operational facilities by country beside those planned or being built.
3. When they opened: facilities by opening year, with the pipeline by target year (year known rows only).
4. The pipeline by country: the fifteen countries with most facilities, by status.
5. Who controls them: control by facility type.
6. The hyperscalers: the cloud regions on the continent, and where Microsoft, AWS and Google have links.
7. Chinese involvement: by kind and by country, and the entities named.
8. Capacity: reported IT power by status, and the largest projects.
9. Can a backup stay at home: the off-site backup test of the 3 June 2026 post, per country.
10. Localise to the region: the same test with the regional blocs as the unit.

**The backup test** (`backup()`): a country passes when it has two operational colocation,
government or hyperscale facilities at least SEPARATION km apart, neither US-controlled nor
CLOUD Act-exposed. Coordinates come from `gps_coordinates`, or the median of the same city's rows
where a row has none. Tier certification is not tested: the column is too thinly filled to say
which facilities hold it. The blocs (BLOCS) are hard-coded memberships as at December 2026.

Default output: `Claude outputs/data-centres-deck-{today}.pptx`. Needs `python-pptx`. Subtitles
are computed from the data; the fixed claims that are not print a WARNING when the data stops
supporting them.
"""
import argparse, collections, csv, io, itertools, math, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slides_lib import (ROOT, TODAY, INK, INK2, FAINT, RULE, PAPER, ACCENT, GREY, FONT, rgb, deck, text, frame,  # noqa: E402
                        title_slide, swatch, box, inner, axis_font, africa, map_names, centroids, reorder)
from pptx.util import Inches, Pt  # noqa: E402
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--src", default=str(ROOT / "outputs" / "datasets" / "data-centres" / "data-centres.csv"))
ap.add_argument("--changes", default=str(ROOT / "site" / "datasets" / "data-centres" / "data-centres-changes.csv"))
ap.add_argument("--out", default=str(ROOT / "Claude outputs" / f"data-centres-deck-{TODAY}.pptx"))
a = ap.parse_args()

SOURCE = "Data centres table"
AS_AT = f"{TODAY:%B %Y}"
SEPARATION = 100          # km: AWS puts a region's zones up to 100 km apart; a backup needs more than one metro
STATUS_COL = {"Operational": "C84B2F", "Under construction": "D9A23A", "Planned": "EBCB86"}
CTRL_COL = {"African control": "C84B2F", "Joint African/foreign control": "E39A84",
            "Other foreign control": "5FA8DB", "US control": "1A63A8"}
CTRL_NAME = {"African control": "African", "Joint African/foreign control": "Joint African and foreign",
             "Other foreign control": "Other foreign", "US control": "US"}
WORD = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
        11: "eleven", 12: "twelve"}

rows = list(csv.DictReader(io.open(a.src, encoding="utf-8-sig")))
changes = list(csv.DictReader(io.open(a.changes, encoding="utf-8-sig"))) if os.path.exists(a.changes) else []
NAME = map_names()
NAME.update({r["country"]: r["country_name"] for r in rows})     # the table's own names win
NAME.update({"CIV": "Côte d’Ivoire", "COG": "Congo", "CAF": "Central African Rep."})
ALL = sorted({f["properties"]["iso3"] for f in __import__("slides_lib").geo()["features"]} - {"ESH"})
# Western Sahara is on the map but not counted: the table files its facilities under Morocco.
def cname(c): return NAME.get(c, c)
def mw(r):
    try: return float(r["it_capacity_mw"])
    except ValueError: return None
def yr(r):
    try: return int(r["year_operational"])
    except ValueError: return None
def listing(ns):
    ns = list(ns); return ", ".join(ns[:-1]) + " and " + ns[-1] if len(ns) > 1 else "".join(ns)

prs = deck()
BLANK = prs.slide_layouts[6]
OP = [r for r in rows if r["operational_status"] == "Operational"]
PIPE = [r for r in rows if r["operational_status"] in ("Under construction", "Planned")]
NCTRY = len({r["country"] for r in rows})


def legend(s, x, y, items, size=13):
    for lbl, col in items:
        swatch(s, x, y + 0.05, col, 0.18)
        text(s, x + 0.26, y, 3, 0.3, lbl, size, color=INK2)
        x += 0.26 + len(lbl) * 0.075 * size / 13 + 0.4


def hbars(s, x, y, w, rowh, items, cols, lblw=1.9, size=12, total=True, vmax=None):
    """Horizontal stacked bars: items = [(label, [v per col])], drawn from y down."""
    vmax = vmax or max(sum(v) for _, v in items)
    for i, (lbl, vals) in enumerate(items):
        yy = y + i * rowh
        text(s, x, yy, lblw - 0.1, rowh, lbl, size, color=INK, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
        xx = x + lblw
        for v, c in zip(vals, cols):
            if v <= 0: continue
            bw = (w - lblw - 0.6) * v / vmax
            b = box(s, xx, yy + rowh * 0.17, bw, rowh * 0.66, c, line=PAPER)
            if bw > 0.32 and v > 0:
                text(s, xx, yy, bw, rowh, f"{v:,.0f}", size - 2, color="FFFFFF" if c in (ACCENT, "1A63A8", "C84B2F", "8E2F1B") else INK,
                     bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            xx += bw
        if total:
            text(s, xx + 0.08, yy, 0.6, rowh, f"{sum(vals):,.0f}", size, color=INK2, bold=True, anchor=MSO_ANCHOR.MIDDLE)


# ---------- 1. Corpus tracks every data centre ----------
s = prs.slides.add_slide(BLANK)
urls = {u.strip() for r in rows for u in r["source_urls"].split(";") if u.strip()}
slugs = {u.strip() for r in rows for u in r["raw_slugs"].split(";") if u.strip()}
added = sum(1 for c in changes if c["change"] == "Added")
updated = sum(1 for c in changes if c["change"] == "Updated")
first = min((c["date"] for c in changes), default="")
frame(s, "Corpus tracks every data centre in Africa",
      f"{len(rows):,} facilities in {NCTRY} countries, each one linked to its sources. Since the table moved to Corpus "
      f"it has gained {added} facilities, and rows have been updated {updated:,} times as news arrives.",
      "Facilities: every data centre found, whatever its status, at each month’s end. Updates: a row changed because a new source said "
      f"something new about it. Change log from {__import__('datetime').date.fromisoformat(first):%B %Y}; {TODAY:%B} is to date.", SOURCE)
BIG = [(f"{len(rows):,}", "facilities"), (f"{len(OP):,}", "operational"), (f"{len(PIPE):,}", "planned or being built"),
       (f"{NCTRY}", "countries"), (f"{len(urls):,}", "sources cited")]
for i, (n, lbl) in enumerate(BIG):
    y = 2.0 + i * 0.88
    text(s, 0.6, y, 2.2, 0.7, n, 36, color=ACCENT if i == 0 else INK, bold=True, align=PP_ALIGN.RIGHT)
    text(s, 2.95, y + 0.22, 2.6, 0.4, lbl, 16, color=INK2)
months = sorted({c["date"][:7] for c in changes})
by = collections.Counter((c["date"][:7], c["change"]) for c in changes)
# The table's size at each month's end: today's count, less what was added since, plus what was retired since.
RETIRED = os.path.join(os.path.dirname(a.src), "retired.csv")
retired = [r["retired"] for r in csv.DictReader(io.open(RETIRED, encoding="utf-8-sig"))] if os.path.exists(RETIRED) else []
def size_at(m):
    return (len(rows) - sum(1 for c in changes if c["change"] == "Added" and c["date"][:7] > m)
            + sum(1 for d in retired if d[:7] > m))
if months:
    X0, Y0, W, H = 6.4, 2.75, 6.3, 3.15
    text(s, X0, 1.95, 6, 0.3, "The table, month by month", 14, color=INK2, bold=True)
    lx = X0
    ln = s.shapes.add_connector(1, Inches(lx), Inches(2.46), Inches(lx + 0.35), Inches(2.46))
    ln.line.color.rgb = rgb(INK); ln.line.width = Pt(3)
    text(s, lx + 0.45, 2.33, 2.2, 0.3, "Facilities in the table", 12, color=INK2)
    legend(s, X0 + 2.6, 2.33, [("Added", ACCENT), ("Updated", GREY)], 12)
    top = max(by[(m, "Added")] + by[(m, "Updated")] for m in months) / 0.5    # bars fill the lower half
    sizes = [size_at(m) for m in months]
    ltop = max(sizes) * 1.08                                                   # the line rides above them
    cw = W / len(months)
    pts = [(X0 + i * cw + cw / 2, Y0 + H - H * v / ltop) for i, v in enumerate(sizes)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        ln = s.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        ln.line.color.rgb = rgb(INK); ln.line.width = Pt(3)
    for (x, y), v in zip(pts, sizes):
        swatch(s, x - 0.08, y - 0.08, INK, 0.16, oval=True)
        text(s, x - 0.5, y - 0.42, 1.0, 0.3, f"{v:,}", 14, color=INK, bold=True, align=PP_ALIGN.CENTER)
    for i, m in enumerate(months):
        ad, up = by[(m, "Added")], by[(m, "Updated")]
        x = X0 + i * cw + cw * 0.2; bw = cw * 0.6
        hu, ha = H * up / top, H * ad / top
        box(s, x, Y0 + H - ha - hu, bw, hu, GREY, line=PAPER)
        box(s, x, Y0 + H - ha, bw, ha, ACCENT, line=PAPER)
        text(s, x, Y0 + H - ha - hu - 0.3, bw, 0.28, f"{ad + up}", 12, color=INK2, bold=True, align=PP_ALIGN.CENTER)
        if ha > 0.28:
            text(s, x, Y0 + H - ha, bw, ha, f"{ad}", 12, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        import datetime as _dt
        mm = _dt.date(int(m[:4]), int(m[5:]), 1)
        text(s, x - 0.2, Y0 + H + 0.06, bw + 0.4, 0.3, f"{mm:%b %Y}" + ("*" if m == f"{TODAY:%Y-%m}" else ""), 12,
             color=INK2, align=PP_ALIGN.CENTER)
    ln = s.shapes.add_connector(1, Inches(X0), Inches(Y0 + H), Inches(X0 + W), Inches(Y0 + H))
    ln.line.color.rgb = rgb(INK2); ln.line.width = Pt(0.75)


# ---------- 2. Where the data centres are: two maps ----------
def none_line(ks):
    if not ks: return "Every country has at least one."
    n = len(ks); w = WORD.get(n, str(n))
    prose = [cname(k).replace("Central African Rep.", "the Central African Republic") for k in ks]
    out = f"{listing(prose)} {'has' if n == 1 else 'have'} none recorded."
    return out[0].upper() + out[1:] if n <= 4 else f"{w.capitalize()} countries have none recorded."
s = prs.slides.add_slide(BLANK)
opc = collections.Counter(r["country"] for r in OP)
ppc = collections.Counter(r["country"] for r in PIPE)
BINS = [(1, 1, "1"), (2, 4, "2–4"), (5, 9, "5–9"), (10, 19, "10–19"), (20, 10**6, "20+")]
SHADES = ["F3D9D2", "E7AB9F", "D4705A", "C84B2F", "8E2F1B"]
def shade(n):
    for (lo, hi, _), c in zip(BINS, SHADES):
        if lo <= n <= hi: return c
top5 = opc.most_common(5)
t5 = sum(v for _, v in top5)
frame(s, "Where the data centres are",
      f"{listing(cname(k) for k, _ in top5)} hold {100 * t5 / len(OP):.0f}% of Africa’s operational data centres. "
      + none_line([c for c in ALL if not opc[c]]),
      f"Facilities of every type: colocation, government, enterprise, hyperscale, edge and research, as recorded to {AS_AT}. "
      "Grey: none recorded. Planned: announced, with or without a date.", SOURCE)
def drawmap(cnt, ox, oy, h, heading, n):
    text(s, ox, oy - 0.45, 5.5, 0.3, [(heading, {"bold": True}), (f"  {n}", {"color": ACCENT, "bold": True})], 14, color=INK2)
    right, _ = africa(s, lambda k: shade(cnt[k]) if cnt[k] else "E6E3DC", ox, oy, h)
    for i, ((_, _, lbl), c) in enumerate(zip(BINS, SHADES)):
        swatch(s, ox + i * 0.62, oy + h + 0.1, c, 0.16)
        text(s, ox + i * 0.62 + 0.21, oy + h + 0.06, 0.45, 0.25, lbl, 10, color=INK2)
    tx = right + 0.15
    text(s, tx, oy + 0.1, 1.9, 0.3, "Most", 11, color=FAINT, bold=True)
    for i, (k, v) in enumerate(cnt.most_common(8)):
        text(s, tx, oy + 0.4 + i * 0.3, 1.35, 0.28, cname(k), 11, color=INK)
        text(s, tx + 1.2, oy + 0.4 + i * 0.3, 0.6, 0.28, f"{v}", 11, color=INK, bold=True, align=PP_ALIGN.RIGHT)
drawmap(opc, 0.6, 2.3, 3.75, "Operational", len(OP))
drawmap(ppc, 6.85, 2.3, 3.75, "Planned or under construction", len(PIPE))


# ---------- 3. When they opened, and what is due ----------
s = prs.slides.add_slide(BLANK)
Y_FROM, Y_TO = 2010, 2030
yrs = collections.defaultdict(collections.Counter)
for r in rows:
    y = yr(r); st = r["operational_status"]
    if y is None or st not in STATUS_COL: continue
    yrs[max(y, Y_FROM - 1)][st] += 1
known = sum(sum(c.values()) for c in yrs.values())
since20 = sum(yrs[y]["Operational"] for y in range(2020, TODAY.year + 1))
before20 = sum(yrs[y]["Operational"] for y in yrs if y < 2020)
due = sum(yrs[y][st] for y in yrs if y >= TODAY.year for st in ("Under construction", "Planned"))
if since20 <= before20:
    print("WARNING: no more facilities opened since 2020 than before; slide 3 subtitle is wrong")
frame(s, "When Africa’s data centres opened, and what is due",
      f"Of the facilities with a known opening year, {since20} opened in {2020}–{TODAY.year}, more than in all the years before. "
      f"Another {due} are due by {Y_TO}, most of them only planned.",
      f"Opening year: as reported, or the target year for a facility planned or being built. Known for {known} of {len(rows)} facilities; "
      f"the rest are left out. Before {Y_FROM}: one column. {TODAY.year} as recorded to {AS_AT}.", SOURCE)
legend(s, 0.6, 1.9, [("Operational", STATUS_COL["Operational"]), ("Under construction", STATUS_COL["Under construction"]),
                     ("Planned", STATUS_COL["Planned"])])
cols = list(range(Y_FROM - 1, Y_TO + 1))
X0, Y0, W, H = 0.9, 2.75, 11.8, 3.25
top = max(sum(yrs[y].values()) for y in cols)
cw = W / len(cols)
for i, y in enumerate(cols):
    x = X0 + i * cw + cw * 0.14; bw = cw * 0.72; base = Y0 + H
    for st in ("Operational", "Under construction", "Planned"):
        v = yrs[y][st]
        if not v: continue
        hh = H * v / top; base -= hh
        box(s, x, base, bw, hh, STATUS_COL[st], line=PAPER)
    tot = sum(yrs[y].values())
    if tot: text(s, x - 0.1, base - 0.28, bw + 0.2, 0.26, f"{tot}", 11, color=INK, bold=True, align=PP_ALIGN.CENTER)
    lbl = f"<{Y_FROM}" if y < Y_FROM else (f"’{y % 100:02d}" if y != TODAY.year else f"’{y % 100:02d}*")
    text(s, x - 0.15, Y0 + H + 0.06, bw + 0.3, 0.26, lbl, 11, color=INK if y == TODAY.year else INK2,
         bold=y == TODAY.year, align=PP_ALIGN.CENTER)
ln = s.shapes.add_connector(1, Inches(X0), Inches(Y0 + H), Inches(X0 + W), Inches(Y0 + H))
ln.line.color.rgb = rgb(INK2); ln.line.width = Pt(0.75)


# ---------- 4. The pipeline by country ----------
s = prs.slides.add_slide(BLANK)
stc = collections.defaultdict(collections.Counter)
for r in rows:
    if r["operational_status"] in STATUS_COL: stc[r["country"]][r["operational_status"]] += 1
TOPN = 15
order_c = sorted(stc, key=lambda c: -sum(stc[c].values()))[:TOPN]
pipe_c = collections.Counter({c: stc[c]["Under construction"] + stc[c]["Planned"] for c in stc})
lead = pipe_c.most_common(1)[0]
p_ratio = {c: pipe_c[c] / max(stc[c]["Operational"], 1) for c in order_c}
hot = [c for c in order_c if pipe_c[c] >= stc[c]["Operational"] and pipe_c[c] >= 5]
frame(s, "The pipeline, country by country",
      f"{cname(lead[0])} has the most facilities planned or being built: {lead[1]}, against {stc[lead[0]]['Operational']} running. "
      + (f"In {listing(cname(c) for c in hot)}, the pipeline is as big as what already runs." if hot else
         "In no large market is the pipeline as big as what already runs."),
      f"The {TOPN} countries with the most facilities recorded, operational, under construction or planned. "
      f"Facilities on hold, decommissioned or of unknown status are left out. As recorded to {AS_AT}.", SOURCE)
legend(s, 0.6, 1.9, [("Operational", STATUS_COL["Operational"]), ("Under construction", STATUS_COL["Under construction"]),
                     ("Planned", STATUS_COL["Planned"])])
hbars(s, 0.6, 2.35, 12.1, 0.282, [(cname(c), [stc[c]["Operational"], stc[c]["Under construction"], stc[c]["Planned"]])
                                  for c in order_c], [STATUS_COL[k] for k in ("Operational", "Under construction", "Planned")],
      lblw=2.1, size=12)


# ---------- 5. Who controls them ----------
s = prs.slides.add_slide(BLANK)
TYPES = [("Colocation/carrier-neutral", "Colocation"), ("Government", "Government"), ("Enterprise", "Enterprise"),
         ("Hyperscale", "Hyperscale"), ("Edge", "Edge"), ("Research", "Research")]
CTRLS = ["African control", "Joint African/foreign control", "Other foreign control", "US control"]
ct = collections.defaultdict(collections.Counter)
for r in rows:
    if r["control_category"] in CTRLS and r["operational_status"] not in ("Decommissioned",):
        ct[r["facility_type"]][r["control_category"]] += 1
        ct["All"][r["control_category"]] += 1
def share(t, k): return 100 * ct[t][k] / max(sum(ct[t].values()), 1)
colo_f = 100 - share("Colocation/carrier-neutral", "African control")
hyp_f = 100 - share("Hyperscale", "African control")
if share("Government", "African control") < 95:
    print("WARNING: no longer almost every government data centre African-controlled; slide 5 subtitle is wrong")
if share("All", "African control") < 50:
    print("WARNING: African control is no longer most facilities; slide 5 subtitle is wrong")
frame(s, "Who controls Africa’s data centres",
      f"African owners control {share('All', 'African control'):.0f}% of facilities, and almost every government data centre. "
      f"But in the colocation market {colo_f:.0f}% are under foreign or joint control, and of hyperscale sites {hyp_f:.0f}%.",
      "Control: the country of the ultimate parent; joint where African and non-African parents share it. "
      f"Facilities of unknown control and decommissioned ones are left out. Operational, being built and planned, as recorded to {AS_AT}.",
      SOURCE)
legend(s, 0.6, 1.9, [(CTRL_NAME[k], CTRL_COL[k]) for k in CTRLS])
X0, LW, BW, RH = 0.6, 2.1, 9.2, 0.52
for i, (t, lbl) in enumerate([("All", "All facilities")] + TYPES):
    y = 2.45 + i * (RH + 0.04) + (0.12 if i else 0)
    n = sum(ct[t].values())
    text(s, X0, y, LW - 0.15, RH, lbl, 14 if i else 15, color=INK, bold=not i, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    x = X0 + LW
    for k in CTRLS:
        v = ct[t][k]
        if not v: continue
        w = BW * v / n
        box(s, x, y + 0.06, w, RH - 0.12, CTRL_COL[k], line=PAPER)
        if w > 0.45:
            text(s, x, y, w, RH, f"{100 * v / n:.0f}%", 12, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        x += w
    text(s, X0 + LW + BW + 0.15, y, 0.8, RH, f"{n}", 13, color=INK2, anchor=MSO_ANCHOR.MIDDLE)
text(s, X0 + LW + BW + 0.15, 2.12, 1.2, 0.3, "Facilities", 11, color=FAINT)


# ---------- 5a. Who controls the capacity (Bill, 2026-12-18) ----------
s = prs.slides.add_slide(BLANK)
STS = ["Operational", "Under construction", "Planned"]
cm = collections.defaultdict(lambda: collections.defaultdict(float)); cn = collections.Counter(); tn = collections.Counter()
for r in rows:
    st = r["operational_status"]
    if st not in STS: continue
    tn[st] += 1
    if mw(r) is None or r["control_category"] not in CTRLS: continue
    cm[st][r["control_category"]] += mw(r); cm["All"][r["control_category"]] += mw(r); cn[st] += 1
def mshare(st, k): return 100 * cm[st][k] / max(sum(cm[st].values()), 1)
afr_op, afr_pl = mshare("Operational", "African control"), mshare("Planned", "African control")
frame(s, "Who controls the capacity",
      f"Counted by power rather than by facility, African owners hold {afr_op:.0f}% of the capacity running and "
      f"{afr_pl:.0f}% of what is planned. US owners hold {mshare('Operational', 'US control'):.0f}% of what runs "
      f"and {mshare('Planned', 'US control'):.0f}% of what is planned.  Megawatts of IT power",
      "IT power as reported, by the control of the facility; most facilities report none, so each bar is the facilities that do, "
      f"as counted on the right. Facilities of unknown control are left out. As recorded to {AS_AT}.", SOURCE)
legend(s, 0.6, 1.9, [(CTRL_NAME[k], CTRL_COL[k]) for k in CTRLS])
text(s, X0 + LW + BW + 0.15, 2.12, 1.4, 0.3, "MW (facilities)", 11, color=FAINT)
for i, st in enumerate(["All"] + STS):
    y = 2.55 + i * 0.95 + (0.15 if i else 0)
    tot = sum(cm[st].values())
    lbl = "All" if st == "All" else st
    text(s, X0, y, LW - 0.15, 0.7, lbl, 15, color=INK, bold=st == "All", align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    x = X0 + LW
    for k in CTRLS:
        v = cm[st][k]
        if not v: continue
        w = BW * v / tot
        box(s, x, y + 0.08, w, 0.54, CTRL_COL[k], line=PAPER)
        if w > 0.45:
            text(s, x, y, w, 0.7, f"{100 * v / tot:.0f}%", 13, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        x += w
    n = sum(cn.values()) if st == "All" else cn[st]
    text(s, X0 + LW + BW + 0.15, y, 1.4, 0.7, [(f"{tot:,.0f}", {"bold": True, "color": INK}), (f"  ({n})", {})], 13,
         color=INK2, anchor=MSO_ANCHOR.MIDDLE)


# ---------- 6. The hyperscalers ----------
s = prs.slides.add_slide(BLANK)
CLOUDS = [("Amazon.com", "AWS"), ("Microsoft Corporation", "Microsoft"), ("Alphabet", "Google"),
          ("Oracle Corporation", "Oracle"), ("Huawei Investment", "Huawei")]
regions = collections.defaultdict(list)
for r in rows:
    if r["facility_type"] != "Hyperscale" or r["operational_status"] != "Operational": continue
    for key, lbl in CLOUDS:
        if r["ultimate_parent_company"].startswith(key):
            nm = re.sub(r"^(Microsoft Azure|AWS|Google Cloud|Oracle Cloud|Huawei Cloud)\s*", "", r["facility_name"])
            nm = re.sub(r"\s*\((?:[a-z]+-[a-z0-9-]+)\)", "", nm).replace(" Region", "").strip()
            regions[lbl].append((r["city"] or nm, cname(r["country"])))
def places(rs):
    by = collections.OrderedDict()
    for city, c in rs: by.setdefault(c, []).append(city)
    return "; ".join(f"{' and '.join(v)}, {c}" for c, v in by.items()) or "none"
big3 = [lbl for lbl in ("AWS", "Microsoft", "Google")]
big3_ctry = {c for lbl in big3 for _, c in regions[lbl]}
HS = [("hyperscaler_microsoft", "Microsoft"), ("hyperscaler_aws", "AWS"), ("hyperscaler_google", "Google")]
link = collections.defaultdict(collections.Counter)
for r in rows:
    for col, lbl in HS:
        if r[col] == "Yes": link[r["country"]][lbl] += 1
linked = sorted(link, key=lambda c: -sum(link[c].values()))
if big3_ctry != {"South Africa"}:
    print(f"WARNING: big-three cloud regions are no longer only in South Africa ({big3_ctry}); slide 6 subtitle is wrong")
frame(s, "The hyperscalers",
      f"Every cloud region of the big three US providers is in South Africa. Elsewhere they reach "
      f"{len(linked) - 1} countries through partners’ facilities: a tenancy, an on-ramp, a cable.",
      "Cloud regions: operational hyperscale facilities owned by the provider. Links: a relationship the sources confirm with a "
      f"facility, as tenant, on-ramp, partner or investor; Google’s include its subsea cable partnerships. As recorded to {AS_AT}.",
      SOURCE)
text(s, 0.6, 1.95, 5, 0.3, "CLOUD REGIONS IN AFRICA", 11, color=FAINT, bold=True)
y = 2.35
for lbl in ("AWS", "Microsoft", "Google", "Oracle", "Huawei"):
    us = lbl in ("AWS", "Microsoft", "Google", "Oracle")
    text(s, 0.6, y, 1.5, 0.35, lbl, 17, color=INK, bold=True)
    text(s, 2.1, y + 0.03, 4.0, 0.7, places(regions[lbl]), 14, color=INK2)
    text(s, 0.6, y + 0.38, 1.5, 0.3, "US: CLOUD Act" if us else "Chinese", 10, color=ACCENT if us else FAINT)
    y += 0.82
X0, Y0 = 6.5, 2.35
text(s, X0, 1.95, 6, 0.3, "FACILITIES WITH A HYPERSCALER LINK, BY COUNTRY", 11, color=FAINT, bold=True)
for j, (_, lbl) in enumerate(HS):
    text(s, X0 + 2.0 + j * 1.35, Y0, 1.3, 0.3, lbl, 13, color=INK2, bold=True, align=PP_ALIGN.CENTER)
rh = min(0.36, 3.75 / max(len(linked), 1))
for i, c in enumerate(linked):
    yy = Y0 + 0.4 + i * rh
    text(s, X0, yy, 1.9, rh, cname(c), 13, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    for j, (_, lbl) in enumerate(HS):
        v = link[c][lbl]
        if not v: continue
        d = 0.16 + 0.05 * min(v, 6)
        cx = X0 + 2.0 + j * 1.35 + 0.65
        swatch(s, cx - d / 2, yy + rh / 2 - d / 2, "1A63A8", d, oval=True)
        text(s, cx + d / 2 + 0.05, yy, 0.4, rh, f"{v}", 11, color=INK2, anchor=MSO_ANCHOR.MIDDLE)


# ---------- 7. Chinese involvement ----------
s = prs.slides.add_slide(BLANK)
KINDS = [("Ownership", "8E2F1B"), ("Investment", "C84B2F"), ("Construction/Equipment", "E7AB9F")]
assessed = [r for r in rows if r["chinese_involvement"]]
chin = [r for r in assessed if r["chinese_involvement"] in dict(KINDS)]
def ent(e):
    e = e.strip()
    if re.search(r"exim|export-import bank of china", e, re.I): return "China Exim Bank"
    if e.lower().startswith("alibaba"): return "Alibaba Cloud"
    return e
ents = collections.Counter()
for r in chin:
    for e in {ent(x) for x in r["chinese_entities"].split("|") if x.strip()}: ents[e] += 1
hw = ents["Huawei"]; ex = ents["China Exim Bank"]
gov = sum(1 for r in chin if r["facility_type"] == "Government")
if not (hw > len(chin) / 2):
    print("WARNING: Huawei no longer in most facilities with Chinese involvement; slide 7 subtitle is wrong")
frame(s, "Chinese involvement",
      f"China is involved in {len(chin)} of the {len(assessed)} facilities checked, mostly as builder and supplier. "
      f"Huawei is in {hw} of them and China Exim Bank financed {ex}. {gov} of the {len(chin)} are government data centres.",
      "The strongest form of involvement counts: ownership, then investment, then construction or equipment. "
      f"Checked: facilities where the question has been researched, {len(assessed)} of {len(rows)}. As recorded to {AS_AT}.",
      SOURCE)
kc = collections.Counter(r["chinese_involvement"] for r in chin)
text(s, 0.6, 1.95, 4, 0.3, "BY KIND", 11, color=FAINT, bold=True)
for i, (k, col) in enumerate(KINDS):
    y = 2.35 + i * 0.78
    text(s, 0.6, y, 1.2, 0.6, f"{kc[k]}", 36, color=col, bold=True, align=PP_ALIGN.RIGHT)
    text(s, 1.95, y + 0.18, 2.6, 0.4, k.replace("/", " or ").replace("Construction or Equipment", "Construction or equipment"), 15, color=INK2)
text(s, 0.6, 4.85, 4, 0.3, "ENTITIES NAMED", 11, color=FAINT, bold=True)
for i, (e, v) in enumerate(ents.most_common(4)):
    text(s, 0.6, 5.2 + i * 0.3, 2.9, 0.3, e, 12, color=INK)
    text(s, 3.4, 5.2 + i * 0.3, 0.6, 0.3, f"{v}", 12, color=INK, bold=True, align=PP_ALIGN.RIGHT)
cc = collections.defaultdict(collections.Counter)
for r in chin: cc[r["country"]][r["chinese_involvement"]] += 1
order_cc = sorted(cc, key=lambda c: (-sum(cc[c].values()), cname(c)))
text(s, 4.9, 1.95, 6, 0.3, "BY COUNTRY", 11, color=FAINT, bold=True)
legend(s, 6.8, 1.92, [(k.replace("Construction/Equipment", "Construction or equipment"), c) for k, c in KINDS], 11)
half = math.ceil(len(order_cc) / 2)
vmax = max(sum(cc[c].values()) for c in order_cc)
rhc = min(0.3, 4.15 / max(half, 1))
for col_i, part in enumerate((order_cc[:half], order_cc[half:])):
    hbars(s, 4.9 + col_i * 4.0, 2.35, 3.9, rhc, [(cname(c), [cc[c][k] for k, _ in KINDS]) for c in part],
          [c for _, c in KINDS], lblw=1.55, size=11, vmax=vmax)


# ---------- 8. Capacity ----------
s = prs.slides.add_slide(BLANK)
cap = collections.defaultdict(float); capn = collections.Counter(); alln = collections.Counter()
for r in rows:
    st = r["operational_status"]
    if st not in STATUS_COL: continue
    alln[st] += 1
    if mw(r) is not None: cap[st] += mw(r); capn[st] += 1
pipe_mw = cap["Planned"] + cap["Under construction"]
mult = pipe_mw / cap["Operational"]
proj = sorted((r for r in PIPE if mw(r)), key=lambda r: -mw(r))
k_half, acc = 0, 0
for r in proj:
    acc += mw(r); k_half += 1
    if acc >= pipe_mw / 2: break
frame(s, "Capacity: what runs, and what is promised",
      f"Facilities that report their power add up to {cap['Operational']:,.0f} MW running. Those planned or being built "
      f"promise {mult:.1f} times as much, and half of that rests on {WORD.get(k_half, k_half)} projects.  Megawatts of IT power",
      "IT power as reported; where only total facility power is published, that figure. Most facilities report none, so every "
      f"total here is a floor. Projects of 50 MW or more planned or being built are shown. As recorded to {AS_AT}.", SOURCE)
text(s, 0.6, 1.95, 5, 0.3, "REPORTED IT POWER, MW", 11, color=FAINT, bold=True)
vmax = max(cap.values())
for i, st in enumerate(("Operational", "Under construction", "Planned")):
    y = 2.4 + i * 1.3
    text(s, 0.6, y, 4.5, 0.3, st, 15, color=INK, bold=True)
    w = 4.2 * cap[st] / vmax
    box(s, 0.6, y + 0.36, max(w, 0.04), 0.42, STATUS_COL[st])
    text(s, 0.6 + w + 0.1, y + 0.36, 1.4, 0.42, f"{cap[st]:,.0f}", 18, color=INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.6, y + 0.84, 5, 0.3, f"reported by {capn[st]} of {alln[st]} facilities ({100 * capn[st] / alln[st]:.0f}%)", 11, color=INK2)
big = [r for r in proj if mw(r) >= 50]
text(s, 6.6, 1.95, 6, 0.3, "THE LARGEST PROJECTS, MW", 11, color=FAINT, bold=True)
rhp = min(0.33, 4.2 / max(len(big), 1))
vmax = mw(big[0])
for i, r in enumerate(big):
    y = 2.35 + i * rhp
    nm = re.sub(r"\s*\(.*?\)", "", r["facility_name"]).strip()
    nm = nm if len(nm) <= 34 else nm[:32].rstrip() + "…"
    text(s, 6.6, y, 3.0, rhp, nm, 11, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 9.6, y, 0.6, rhp, r["country"], 10, color=FAINT, anchor=MSO_ANCHOR.MIDDLE)
    w = 2.1 * mw(r) / vmax
    box(s, 10.15, y + rhp * 0.18, w, rhp * 0.64, STATUS_COL[r["operational_status"]])
    text(s, 10.15 + w + 0.06, y, 0.6, rhp, f"{mw(r):,.0f}", 11, color=INK2, bold=True, anchor=MSO_ANCHOR.MIDDLE)


# ---------- 9 and 10. Can a backup stay at home? ----------
ELIG = {"Colocation/carrier-neutral", "Government", "Hyperscale"}
pos_city = collections.defaultdict(list)
def gps(r):
    try:
        la, lo = (float(x) for x in r["gps_coordinates"].split(","))
        return la, lo
    except ValueError:
        return None
for r in rows:
    p = gps(r)
    if p: pos_city[(r["country"], r["city"])].append(p)
def where(r):
    p = gps(r)
    if p: return p
    ps = pos_city.get((r["country"], r["city"]))
    if not ps: return None
    return sorted(x for x, _ in ps)[len(ps) // 2], sorted(y for _, y in ps)[len(ps) // 2]
def km(p, q):
    la1, lo1, la2, lo2 = map(math.radians, (*p, *q))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))
def sovereign(r):
    return r["control_category"] != "US control" and not r["cloud_act_exposure"].startswith("Yes")
site = collections.defaultdict(list); site_us = collections.defaultdict(list)
for r in OP:
    if r["facility_type"] not in ELIG: continue
    p = where(r)
    if not p: continue
    site_us[r["country"]].append(p)
    if sovereign(r): site[r["country"]].append(p)
def spread(ps): return max((km(p, q) for p, q in itertools.combinations(ps, 2)), default=0)
def backup(c):
    if spread(site[c]) >= SEPARATION: return "pair"
    if spread(site_us[c]) >= SEPARATION: return "us"
    if site_us[c]: return "one"
    return "none"
cat = {c: backup(c) for c in ALL}
CAT_COL = {"pair": "C84B2F", "us": "1A63A8", "one": "E7AB9F", "none": "E6E3DC"}
CAT_NAME = {"pair": f"Two sites {SEPARATION} km+ apart", "us": "Only with a US-controlled site",
            "one": "Sites, all in one place", "none": "No site of this kind"}
pairs = [c for c in ALL if cat[c] == "pair"]
s = prs.slides.add_slide(BLANK)
frame(s, "Can a backup stay at home?",
      f"Best practice puts a backup far enough away that one disaster cannot take both copies. Only {len(pairs)} of "
      f"{len(ALL)} countries have two operational sites {SEPARATION} km apart or more, neither of them US-controlled.",
      f"Sites: operational colocation, government and hyperscale facilities; enterprise, edge and research ones serve their owners. "
      f"US-controlled: a US parent, so the CLOUD Act reaches the data. Tier certification is not tested. Location: coordinates, "
      f"or the facility’s city. Argument: data-landscapers.io, 3 June 2026.", SOURCE)
right, proj_ = africa(s, lambda k: CAT_COL[cat.get(k, "none")], 0.6, 1.95, 4.55)

lx = right + 0.3
text(s, lx, 2.0, 6, 0.3, "COUNTRIES", 11, color=FAINT, bold=True)
y = 2.35
for k in ("pair", "us", "one", "none"):
    ks = [c for c in ALL if cat[c] == k]
    if not ks: continue
    swatch(s, lx, y + 0.07, CAT_COL[k], 0.22)
    text(s, lx + 0.35, y, 4, 0.35, [(f"{len(ks)}  ", {"bold": True, "color": INK}), (CAT_NAME[k], {})], 15, color=INK2)
    if k in ("pair", "us"):
        names = sorted(cname(c) for c in ks)
        text(s, lx + 0.35, y + 0.36, 6.3 - 0.35, 0.8, ", ".join(names), 11, color=INK2)
        y += 0.36 + 0.22 * math.ceil(len(", ".join(names)) / 92)
    y += 0.5
far = sorted(pairs, key=lambda c: -spread(site[c]))
text(s, lx, y + 0.1, 6, 0.3, "FURTHEST APART", 11, color=FAINT, bold=True)
for i, c in enumerate(far[:4]):
    text(s, lx, y + 0.42 + i * 0.28, 2.6, 0.28, cname(c), 11, color=INK)
    text(s, lx + 2.4, y + 0.42 + i * 0.28, 1.0, 0.28, f"{spread(site[c]):,.0f} km", 11, color=INK, bold=True, align=PP_ALIGN.RIGHT)

# 10. the regional unit
BLOCS = [  # memberships as at December 2026
    ("ECOWAS", ["BEN", "CPV", "CIV", "GMB", "GHA", "GIN", "GNB", "LBR", "NGA", "SEN", "SLE", "TGO"]),
    ("UEMOA", ["BEN", "BFA", "CIV", "GNB", "MLI", "NER", "SEN", "TGO"]),
    ("AES", ["BFA", "MLI", "NER"]),
    ("ECCAS", ["AGO", "BDI", "CMR", "CAF", "TCD", "COG", "COD", "GNQ", "GAB", "STP"]),
    ("EAC", ["BDI", "COD", "KEN", "RWA", "SOM", "SSD", "TZA", "UGA"]),
    ("IGAD", ["DJI", "ERI", "ETH", "KEN", "SOM", "SSD", "SDN", "UGA"]),
    ("SADC", ["AGO", "BWA", "COM", "COD", "SWZ", "LSO", "MDG", "MWI", "MUS", "MOZ", "NAM", "SYC", "ZAF", "TZA", "ZMB", "ZWE"]),
    ("AMU", ["DZA", "LBY", "MRT", "MAR", "TUN"]),
]
def bloc_ok(mem):
    """A bloc can hold a separated backup for its members when two of its sovereign sites, in two
    different member states or in one, are SEPARATION km apart."""
    ps = [(c, p) for c in mem for p in site[c]]
    return any(km(p, q) >= SEPARATION for (c1, p), (c2, q) in itertools.combinations(ps, 2))
ok = {b: bloc_ok(m) for b, m in BLOCS}
reach = sorted({c for b, m in BLOCS if ok[b] for c in m})
gain = [c for c in reach if cat[c] != "pair"]
mem_any = {c for _, m in BLOCS for c in m}
outside = sorted(c for c in ALL if c not in reach and cat[c] != "pair")
within = len(set(reach) | set(pairs))
s = prs.slides.add_slide(BLANK)
frame(s, "Localise to the region, not the nation",
      f"Let data move freely inside a regional bloc and the second site can be a neighbour’s. "
      f"{'Every one of the ' + str(len(ALL)) if within == len(ALL) else str(within) + ' of ' + str(len(ALL))} countries would "
      f"then have a separated backup within reach, against {len(pairs)} on their own, without a new data centre being built.",
      f"Same test as the slide before, with the bloc as the unit: two sites {SEPARATION} km+ apart anywhere in it, neither US-controlled. "
      "A country in several blocs counts once. Memberships as at December 2026; AES: the Sahel states that left ECOWAS. "
      "Argument: data-landscapers.io, 3 June 2026.", SOURCE)
legend(s, 0.6, 1.9, [(CAT_NAME["pair"] + " at home", CAT_COL["pair"]), ("Backup only within the bloc", "E7AB9F"),
                     ("No site: needs the bloc for both copies", "E6E3DC")], 12)
TW, TH, G = 0.98, 0.36, 0.06
for i, (b, mem) in enumerate(BLOCS):
    y = 2.4 + i * 0.5
    text(s, 0.6, y, 1.0, TH, b, 14, color=INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    for j, c in enumerate(mem):
        col = CAT_COL[cat[c]] if cat[c] in ("pair", "none") else "E7AB9F"
        x = 1.65 + j * (TW * 0.62 + G)
        t = box(s, x, y, TW * 0.62, TH, col)
        text(s, x, y, TW * 0.62, TH, c, 10, color="FFFFFF" if cat[c] == "pair" else INK, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 11.75, y, 1.0, TH, "Yes" if ok[b] else "No", 14, color=ACCENT if ok[b] else FAINT, bold=True,
         align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
text(s, 10.6, 2.05, 2.13, 0.3, "Bloc passes", 11, color=FAINT, bold=True, align=PP_ALIGN.RIGHT)
if outside:
    text(s, 1.65, 2.4 + len(BLOCS) * 0.5 + 0.02, 10, 0.3,
         "In none that passes: " + ", ".join(cname(c) for c in outside), 11, color=INK2)

title_slide(prs, "Africa’s Data Centres: who builds, owns and controls them", "https://corpus.data-landscapers.io/")
ORDER = ["Africa’s Data Centres", "Corpus tracks", "Where the data centres are", "When Africa’s data centres opened",
         "The pipeline", "Capacity", "Who controls Africa", "Who controls the capacity", "The hyperscalers", "Chinese involvement",
         "Can a backup stay at home", "Localise to the region"]
reorder(prs, ORDER)
os.makedirs(os.path.dirname(a.out), exist_ok=True)
prs.save(a.out)
print("saved", a.out)
print(f"facilities {len(rows)} | operational {len(OP)} | pipeline {len(PIPE)} | MW {dict(cap)} | x{mult:.1f} | half in {k_half}")
print("backup pairs:", pairs, "| bloc reach", len(reach), "| outside", outside)
print("chinese", len(chin), "of", len(assessed), dict(kc), ents.most_common(5))
