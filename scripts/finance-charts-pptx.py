#!/usr/bin/env python3
"""finance-charts-pptx.py — the all-finance deck, rebuilt from the published tables alone.

    python scripts/finance-charts-pptx.py [--src CSV] [--out PPTX]

Reads three files and nothing else: `site/finance/all/all-finance.csv`, `lookups/country-reference.csv`
(area, population, names) and `lookups/taxonomy.csv` (topic to chapter). Map shapes come from
`site/maturity/data/africa.json`. The sources slide also reads each row's source: a non-state
row's `source_kind` through `outputs/non-state-finance/all-nonstate.csv` (deal to record) and
`outputs/catalogue/catalogue-internal.csv`, a budget line's `doc_type` from
`budgets/budgets-all-countries.csv`. Every slide covers YEARS. Bill's running order (2026-11-24):

0. Corpus joins up development finance: three partial sources converge on one dataset (2026-11-25).
1. Where the money goes: a pie of chapters, each big chapter's topics as bars drawn out from it.
0a. Where the data comes from: each type's rows by the kind of source they were read from (2026-11-25).
1a. Where the money comes from: the same design, sources and their instruments; budgets get no panel.
1b. Who the money comes from: the same again, sources and their largest financiers, budgets by country (2026-11-25).
2. Who pays for what: topics over US$500 million, total and share by source.
3. The foundations: FOUNDATIONS (Bill's ten) as 100% bars by source, under all digital finance.
4. The rise of African finance: yearly totals by source.
5. But the rise rests on a few deals: African finance as two treemaps, by country (continent-wide
   XAF and XSS merged as "Africa") and by financier (under US$15 million grouped as Other).
6. Where the money lands: connectivity per km² beside all digital finance per head (deliberately
   all finance; Bill, 2026-11-24). Regional codes and countries under SMALL_KM2 are left out.
7. The same two measures on one bivariate map.
8. National budgets (2026-12-01): what states budget for, by topic and year; which ministries hold it,
   sector by topic; which states budget most, with per head and share of GDP.
9. The sectors digital finance leaves behind: social protection, agriculture, local government and the
   environment against all digital finance, all sources (2026-12-01).

Default output: `Claude outputs/all-finance-deck-{today}.pptx`. Needs `python-pptx`. The subtitles
carry fixed claims: the script prints a WARNING when the data no longer supports one.
"""
import argparse, datetime, os
import csv, io, sys, collections
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today()
ap = argparse.ArgumentParser()
ap.add_argument("--src", default=os.path.join(ROOT, "site", "finance", "all", "all-finance.csv"))
ap.add_argument("--out", default=os.path.join(ROOT, "Claude outputs", f"all-finance-deck-{TODAY}.pptx"))
a = ap.parse_args()
SRC, OUT = a.src, a.out
FONT = "Calibri"
INK, INK2, FAINT, RULE = "1A1A18", "4A4A44", "8A8A80", "D8D5CC"
PAPER, ACCENT, GREY = "FAF8F4", "C84B2F", "A8A79E"
SRC_COL = {"budget": "D9A23A", "other African finance": "C84B2F",
           "other non-African finance": "1A63A8", "aid": "5FA8DB"}
NAMES = {"budget": "National budgets", "other African finance": "African finance",
         "other non-African finance": "Non-African finance", "aid": "Aid"}
TOPIC = {"Data Storage": "Data storage", "Other GovTech and e-Gov": "Other GovTech and e-gov",
         "Digital Identity and CRVS": "Digital identity and CRVS", "Data Exchange": "Data exchange",
         "Digital Payments and Fintech": "Digital payments and fintech", "ICT Industry": "ICT industry"}
YEARS = ["2024", "2025", "2026"]
AS_AT = TODAY.strftime("%B %Y")

rows = list(csv.DictReader(io.open(SRC, encoding="utf-8-sig")))
REF = {r["ISO-3 Code"]: r for r in csv.DictReader(io.open(os.path.join(ROOT, "lookups", "country-reference.csv"), encoding="utf-8-sig"))}
CHAPTER = {r["Level 2"]: r["Level 1"] for r in csv.DictReader(io.open(os.path.join(ROOT, "lookups", "taxonomy.csv"), encoding="utf-8-sig"))}
REGION = {"XAF": "Africa", "XSS": "Africa", "XEA": "East Africa", "XWA": "West Africa", "XCA": "Central Africa",
          "XNA": "North Africa", "XSA": "Southern Africa"}
FOUNDATIONS = ["Standards", "Data protection", "Digitalisation of sub-national government", "Research institutions",
               "Legislation and regulation", "Regional collaboration", "Open data", "Digital divides",
               "Public debate and participation in policymaking", "Rural digital data capture"]   # Bill's ten
SMALL_KM2 = 12000      # leaves out Gambia, Cape Verde, Mauritius, Comoros, São Tomé and Seychelles
FIN_OTHER = 15         # US$ m: African financiers below this are one "Other" box
def usd(r): return float(r["value_usd"] or 0) / 1e6
INYEARS = [r for r in rows if r["year"] in YEARS]
unknown = {r["primary_topic"] for r in INYEARS} - set(CHAPTER)
if unknown: print("WARNING: topics missing from taxonomy.csv:", sorted(unknown))
yt = collections.defaultdict(float)
tt = collections.defaultdict(lambda: collections.defaultdict(float))
for r in rows:
    v = float(r["value_usd"] or 0) / 1e6
    yt[(r["year"], r["type"])] += v
    if r["year"] in YEARS:
        tt[r["primary_topic"]][r["type"]] += v

def rgb(h): return RGBColor.from_string(h)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]

def text(slide, x, y, w, h, runs, size, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = align
    if isinstance(runs, str): runs = [(runs, {})]
    for t, o in runs:
        r = p.add_run(); r.text = t
        r.font.name = FONT; r.font.size = Pt(o.get("size", size))
        r.font.bold = o.get("bold", bold); r.font.color.rgb = rgb(o.get("color", color))
    return tb

def frame(slide, title, sub, note):
    bg = slide.background.fill; bg.solid(); bg.fore_color.rgb = rgb(PAPER)
    text(slide, 0.6, 0.35, 12.1, 0.7, title, 34, bold=True)
    text(slide, 0.6, 1.05, 11.0, 0.7, sub, 16, color=INK2)
    ln = slide.shapes.add_connector(1, Inches(0.6), Inches(6.62), Inches(12.73), Inches(6.62))
    ln.line.color.rgb = rgb(RULE); ln.line.width = Pt(0.75)
    text(slide, 0.6, 6.68, 12.1, 0.45, note, 10, color=FAINT)
    text(slide, 0.6, 7.08, 8, 0.25, "Source: Data Landscapers, All finance table", 10, color=INK, bold=True)
    text(slide, 8.7, 7.08, 4.03, 0.25, "data-landscapers.io", 10, color=FAINT, align=PP_ALIGN.RIGHT)

from pptx.oxml.ns import qn
from lxml import etree
from pptx.enum.chart import XL_TICK_MARK
def inner(chart, x, y, w, h):
    pa = chart._chartSpace.chart.plotArea
    old = pa.find(qn("c:layout"))
    if old is not None: pa.remove(old)
    lay = etree.SubElement(pa, qn("c:layout")); pa.remove(lay); pa.insert(0, lay)
    ml = etree.SubElement(lay, qn("c:manualLayout"))
    for tag, val in (("layoutTarget","inner"),("xMode","edge"),("yMode","edge"),("x",x),("y",y),("w",w),("h",h)):
        etree.SubElement(ml, qn("c:"+tag)).set("val", str(val))
def axis_font(ax, size=12, color=FAINT):
    ax.tick_labels.font.size = Pt(size); ax.tick_labels.font.name = FONT
    ax.tick_labels.font.color.rgb = rgb(color)

DEF = ("African and non-African finance: non-state commitments other than aid, by where the financier is from. "
       "Aid: grants, concessional loans and technical assistance. National budgets: states’ own digital lines. "
       "Commitments, not disbursements.")

# ---------- Slide 1: the rise of African finance ----------
s = prs.slides.add_slide(BLANK)
afr = [yt[(y, "other African finance")] for y in YEARS]
mult = afr[2] / afr[0]
WORD = {4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}
if afr[2] <= yt[("2026", "budget")]:
    print("WARNING: African finance no longer exceeds national budgets in 2026; slide 1 subtitle is wrong")
frame(s, "The rise of African finance",
      f"African financiers committed {"nearly" if mult < round(mult) else "over"} {WORD.get(round(mult), round(mult))} times as much to the continent’s digital sector in 2026 "
      "as in 2024, overtaking what African states budget for it themselves.  US$ millions",
      DEF + f"  * 2026 as recorded to {AS_AT}.")
order = ["other non-African finance", "budget", "aid", "other African finance"]  # accent drawn last, on top
cd = CategoryChartData(); cd.categories = ["2024", "2025", "2026*"]
for t in order:
    cd.add_series(NAMES[t], [round(yt[(y, t)]) for y in YEARS])
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.6), Inches(1.85), Inches(9.0), Inches(4.65), cd)
ch = gf.chart; ch.has_legend = False; ch.has_title = False; ch.font.name = FONT
inner(ch, 0.08, 0.04, 0.9, 0.84)
va, ca = ch.value_axis, ch.category_axis
ca.major_tick_mark = XL_TICK_MARK.NONE
va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = rgb(RULE)
va.format.line.fill.background(); va.tick_labels.number_format = '#,##0'; va.tick_labels.number_format_is_linked = False
va.minimum_scale = 0; va.maximum_scale = 8000; va.major_unit = 2000
axis_font(va); axis_font(ca, 14, INK2); ca.format.line.color.rgb = rgb(INK2)
for ser, t in zip(ch.plots[0].series, order):
    hi = t == "other African finance"
    col = ACCENT if hi else GREY
    ser.format.line.color.rgb = rgb(col); ser.format.line.width = Pt(4.5 if hi else 2.5); ser.smooth = False
    ser.marker.style = 8; ser.marker.size = 11 if hi else 6
    ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb(col)
    ser.marker.format.line.color.rgb = rgb(PAPER if hi else col)
    if hi:
        dl = ser.points[0].data_label; dl.has_text_frame = True; dl.text_frame.text = f"{afr[0]:,.0f}"
        dl.position = XL_LABEL_POSITION.BELOW
        f = dl.text_frame.paragraphs[0].runs[0].font; f.size = Pt(14); f.bold = True; f.color.rgb = rgb(INK); f.name = FONT
# end labels, placed against the plot's value scale
plot_top, plot_bot = 1.85 + 0.04 * 4.65, 1.85 + 0.88 * 4.65   # pinned inner plot area
def ypos(v): return plot_bot - (plot_bot - plot_top) * v / 8000
ends = sorted(((round(yt[("2026", t)]), t) for t in order), reverse=True)
placed = []
for v, t in ends:
    y = ypos(v) - 0.17
    if placed and y < placed[-1] + 0.36: y = placed[-1] + 0.36
    placed.append(y)
    hi = t == "other African finance"
    text(s, 9.85, y, 2.2, 0.34, NAMES[t], 15 if hi else 14, color=INK if hi else INK2, bold=hi)
    text(s, 11.8, y, 0.93, 0.34, f"{v:,}", 15 if hi else 14, color=INK if hi else INK2, bold=hi, align=PP_ALIGN.RIGHT)
text(s, 4.6, ypos(4200), 3.0, 0.4, f"×{mult:.1f} in two years", 16, color=ACCENT, bold=True)

# ---------- Slide 2: the reality check, as two treemaps ----------
def squarify(vals, x, y, w, h):
    """Squarified treemap (Bruls et al.); vals sorted descending, returns (x, y, w, h) each."""
    tot = sum(vals); vals = [v * w * h / tot for v in vals]; out = []
    def worst(row, side):
        s_ = sum(row); return max(max(side * side * r / (s_ * s_), s_ * s_ / (side * side * r)) for r in row)
    while vals:
        side = min(w, h); row = [vals.pop(0)]
        while vals and worst(row + [vals[0]], side) <= worst(row, side): row.append(vals.pop(0))
        s_ = sum(row)
        if w >= h:
            cw = s_ / h; yy = y
            for r in row: out.append((x, yy, cw, r / cw)); yy += r / cw
            x += cw; w -= cw
        else:
            rh = s_ / w; xx = x
            for r in row: out.append((xx, y, r / rh, rh)); xx += r / rh
            y += rh; h -= rh
    return out
def treemap(slide, items, x, y, w, h, heading):
    tot = sum(v for _, v in items)
    text(slide, x, y - 0.38, w, 0.3, heading, 14, color=INK2, bold=True)
    shades = ["C84B2F", "D4705A", "DE8E7D", "E7AB9F", "EEC5BC"]
    for i, ((name, v), (rx, ry, rw, rh)) in enumerate(zip(items, squarify([v for _, v in items], x, y, w, h))):
        big = v / tot >= 0.05
        col = shades[min(i, 4)] if name != "Other" else "D8D5CC"
        r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(rx), Inches(ry), Inches(rw), Inches(rh))
        r.fill.solid(); r.fill.fore_color.rgb = rgb(col); r.line.color.rgb = rgb(PAPER); r.line.width = Pt(1.5)
        r.shadow.inherit = False
        if rw < 0.75 or rh < 0.5: continue
        tf = r.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = tf.margin_top = Inches(0.06)
        size = 14 if v / tot >= 0.15 else 11 if big else 8
        dark = i >= 2 or name == "Other"
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
        r1 = p.add_run(); r1.text = name
        r1.font.size = Pt(size); r1.font.bold = True; r1.font.name = FONT
        r1.font.color.rgb = rgb(INK if dark else "FFFFFF")
        if rh >= 0.55:
            p2 = tf.add_paragraph(); r2 = p2.add_run()
            r2.text = f"{v / 1e6:,.0f}  ({100 * v / tot:.0f}%)" if big else f"{v / 1e6:,.0f}"
            r2.font.size = Pt(size); r2.font.name = FONT; r2.font.color.rgb = rgb(INK if dark else "FFFFFF")
    return tot
if True:
    tc, tf_ = collections.Counter(), collections.Counter()
    for r in INYEARS:
        if r["type"] != "other African finance": continue
        c = r["country"]; tc[REGION.get(c, REF.get(c, {}).get("Country Name", c))] += usd(r) * 1e6
        tf_[r["financier"]] += usd(r) * 1e6
    oth = sum(v for k, v in tf_.items() if v < FIN_OTHER * 1e6)
    ctry = tc.most_common()
    fin = [(k, v) for k, v in tf_.most_common() if v >= FIN_OTHER * 1e6] + ([("Other", oth)] if oth else [])
    s = prs.slides.add_slide(BLANK)
    ct, ft = sum(v for _, v in ctry), sum(v for _, v in fin)
    if abs(ct - ft) > 1e6 or abs(ct / 1e6 - sum(afr)) > 5:
        print(f"WARNING: treemap totals {ct/1e6:,.0f} / {ft/1e6:,.0f} do not match African finance 2024-2026, {sum(afr):,.0f}")
    f3 = sum(v for _, v in fin[:3]) / ft; c3 = sum(v for _, v in ctry[:3]) / ct
    frame(s, "But the rise rests on a few deals",
          f"Three financiers account for {100 * f3:.0f}% of African finance since 2024, and continent-wide deals "
          f"plus two countries take {100 * c3:.0f}%. Most African countries see little or none of it.  US$ millions",
          f"African finance: non-state commitments other than aid by financiers from Africa, 2024 to 2026, as recorded to {AS_AT}. "
          "Africa: continent-wide and multi-country commitments. Commitments, not disbursements.")
    treemap(s, ctry, 0.6, 2.3, 5.9, 4.15, "By country")
    treemap(s, fin, 6.83, 2.3, 5.9, 4.15, "By financier")

# ---------- Slide 3: who pays for what ----------
s = prs.slides.add_slide(BLANK)
frame(s, "Who pays for what in Africa’s digital sector",
      "African and non-African financiers back connectivity, data storage and AI. Identity, statistics, "
      "registries and e-government fall mostly to states’ own budgets.",
      "Topics receiving more than US$500 million are shown. " + DEF + f" 2024 to 2026, as recorded to {AS_AT}.")
# legend
x = 0.6
for t in ["budget", "other African finance", "other non-African finance", "aid"]:
    sw = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.88), Inches(0.2), Inches(0.2))
    sw.fill.solid(); sw.fill.fore_color.rgb = rgb(SRC_COL[t]); sw.line.fill.background()
    text(s, x + 0.28, 1.83, 2.2, 0.3, NAMES[t], 14, color=INK2)
    x += 0.28 + len(NAMES[t]) * 0.085 + 0.45
for k, t in (("Connectivity", ("other African finance", "other non-African finance")),
             ("Data Storage", ("other African finance", "other non-African finance")),
             ("AI", ("other African finance", "other non-African finance")),
             ("Digital Identity and CRVS", ("budget",)), ("National statistics", ("budget",)),
             ("Registries", ("budget",)), ("Other GovTech and e-Gov", ("budget",))):
    if sum(tt[k][x] for x in t) <= sum(tt[k].values()) / 2:
        print(f"WARNING: {k} is no longer mostly {' + '.join(t)}; slide 2 subtitle is wrong")
topics = sorted((k for k, d in tt.items() if sum(d.values()) > 500), key=lambda k: -sum(tt[k].values()))
cats = [TOPIC.get(k, k) for k in topics]
n = len(topics)
CH_Y, CH_H = 2.6, 4.0
text(s, 3.7, 2.3, 3, 0.3, "Total, US$ millions", 12, color=FAINT)
text(s, 7.1, 2.3, 3, 0.3, "Share by source, %", 12, color=FAINT)
# totals
cd = CategoryChartData(); cd.categories = list(reversed(cats))
cd.add_series("Total", [round(sum(tt[k].values())) for k in reversed(topics)])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(CH_Y), Inches(6.2), Inches(CH_H), cd)
ch = gf.chart; ch.has_legend = False; ch.has_title = False; ch.font.name = FONT
inner(ch, 0.5, 0.0, 0.5, 0.9)
pl = ch.plots[0]; pl.gap_width = 70
ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb("B5B1A8")
pl.has_data_labels = True; dls = pl.data_labels
dls.number_format = '#,##0'; dls.number_format_is_linked = False; dls.position = XL_LABEL_POSITION.OUTSIDE_END
dls.font.size = Pt(12); dls.font.color.rgb = rgb(INK2); dls.font.name = FONT
va, ca = ch.value_axis, ch.category_axis
va.visible = False; va.has_major_gridlines = False; va.minimum_scale = 0
va.maximum_scale = max(sum(d.values()) for d in tt.values()) * 1.45
axis_font(ca, 12, INK); ca.format.line.color.rgb = rgb(INK2); ca.major_tick_mark = XL_TICK_MARK.NONE
# shares
src = ["budget", "other African finance", "other non-African finance", "aid"]
cd = CategoryChartData(); cd.categories = list(reversed(cats))
shares = {t: [100 * tt[k][t] / sum(tt[k].values()) for k in reversed(topics)] for t in src}
for t in src: cd.add_series(NAMES[t], [round(v, 1) for v in shares[t]])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED_100, Inches(7.0), Inches(CH_Y), Inches(5.73), Inches(CH_H), cd)
ch = gf.chart; ch.has_legend = False; ch.has_title = False; ch.font.name = FONT
inner(ch, 0.02, 0.0, 0.94, 0.9)
pl = ch.plots[0]; pl.gap_width = 70; pl.overlap = 100
va, ca = ch.value_axis, ch.category_axis
ca.tick_label_position = XL_TICK_LABEL_POSITION.NONE; ca.format.line.fill.background()
va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = rgb(RULE)
va.major_unit = 0.25; va.tick_labels.number_format = '0%'; va.tick_labels.number_format_is_linked = False
va.format.line.fill.background(); axis_font(va)
for ser, t in zip(pl.series, src):
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(SRC_COL[t])
    ser.format.line.color.rgb = rgb(PAPER); ser.format.line.width = Pt(1)
    for i, v in enumerate(shares[t]):
        if round(v) >= 10:
            dl = ser.points[i].data_label; dl.has_text_frame = True; dl.text_frame.text = str(round(v))
            dl.position = XL_LABEL_POSITION.CENTER
            f = dl.text_frame.paragraphs[0].runs[0].font
            f.size = Pt(12); f.bold = True; f.name = FONT
            f.color.rgb = rgb(INK if t == "budget" else "FFFFFF")

# ---------- Last slide: chapters, with each chapter's topics drawn out ----------
import math
if True:
    cell = collections.defaultdict(lambda: collections.defaultdict(float))   # (chapter, topic) -> type -> US$ m
    for r in INYEARS:
        t = r["primary_topic"]
        if t in CHAPTER: cell[(CHAPTER[t], t)][r["type"]] += usd(r)
    chap = collections.OrderedDict()
    for (c, t), d in sorted(cell.items(), key=lambda kv: -sum(kv[1].values())):
        chap.setdefault(c, [0, collections.OrderedDict()]); chap[c][0] += sum(d.values()); chap[c][1][t] = sum(d.values())
    chap = collections.OrderedDict(sorted(chap.items(), key=lambda kv: -kv[1][0]))
    total = sum(c[0] for c in chap.values())
    big = [k for k, c in chap.items() if c[0] / total >= 0.025]
    small = [k for k in chap if k not in big]
    COL = dict(zip(big, ["C84B2F", "1A63A8", "D9A23A", "5FA8DB", "6E9E5A", "8E6BB0"]))
    CHN = {"ICT Infrastructure": "ICT infrastructure", "DPI": "Digital public infrastructure"}
    s = prs.slides.add_slide(BLANK)
    frame(s, "Where the money goes",
          f"All digital finance in Africa, 2024 to 2026, by chapter and topic. ICT infrastructure takes "
          f"{100 * chap[big[0]][0] / total:.0f}% and digital public infrastructure {100 * chap[big[1]][0] / total:.0f}%.  US$ millions",
          "All sources: national budgets, aid, and African and non-African finance. Grey slice: " + ", ".join(k.lower() for k in small) + ". "
          "Topics under 3% of their chapter are grouped as Other. "
          f"Commitments, not disbursements, as recorded to {AS_AT}.")
    # pie, pinned so its geometry is known
    CX, CY, R = 6.55, 4.15, 1.45
    cd = CategoryChartData(); cd.categories = [CHN.get(k, k) for k in big] + ["Other"]
    cd.add_series("Chapters", [round(chap[k][0]) for k in big] + [round(sum(chap[k][0] for k in small))])
    gf = s.shapes.add_chart(XL_CHART_TYPE.PIE, Inches(CX - R), Inches(CY - R), Inches(2 * R), Inches(2 * R), cd)
    ch = gf.chart; ch.has_legend = False; ch.has_title = False; inner(ch, 0, 0, 1, 1)
    START = 282  # puts ICT infrastructure upper right, DPI lower right, the rest on the left
    fsa = ch.plots[0]._element.find(qn("c:firstSliceAng"))
    if fsa is None: fsa = etree.SubElement(ch.plots[0]._element, qn("c:firstSliceAng"))
    fsa.set("val", str(START))
    ch.plots[0].vary_by_categories = True
    vals = [chap[k][0] for k in big] + [sum(chap[k][0] for k in small)]
    for i, pt in enumerate(ch.plots[0].series[0].points):
        pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(COL[big[i]] if i < len(big) else GREY)
        pt.format.line.color.rgb = rgb(PAPER); pt.format.line.width = Pt(1.5)
    mids, acc = [], 0
    for v in vals:
        mids.append(math.radians(START + 360 * (acc + v / 2) / total)); acc += v
    def edge(a_, r_): return CX + r_ * math.sin(a_), CY - r_ * math.cos(a_)
    for i, v in enumerate(vals):   # percentages on the slices big enough to hold them
        if v / total >= 0.05:
            x_, y_ = edge(mids[i], R * 0.62)
            text(s, x_ - 0.5, y_ - 0.17, 1.0, 0.34, f"{100 * v / total:.0f}%", 16, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER)
    # one panel per big chapter: (x, y, w, h)
    PANEL = {big[0]: (8.45, 1.75, 4.3, 2.05), big[1]: (8.45, 4.05, 4.3, 2.5),
             big[2]: (0.6, 5.15, 4.1, 1.4), big[3]: (0.6, 3.65, 4.1, 1.35), big[4]: (0.6, 1.75, 4.1, 1.75)}
    for i, k in enumerate(big):
        if k not in PANEL: continue
        px, py, pw, ph = PANEL[k]; ctot, tops = chap[k][0], chap[k][1]
        keep = [(t, v) for t, v in tops.items() if v / ctot >= 0.03]
        rest = [(t, v) for t, v in tops.items() if v / ctot < 0.03]
        if len(rest) == 1: keep += rest
        elif rest: keep.append(("Other", sum(v for _, v in rest)))
        text(s, px, py, pw, 0.3, [(CHN.get(k, k), {"bold": True, "color": COL[k]}), (f"  {ctot:,.0f}", {"color": INK2})], 17)
        cd = CategoryChartData(); cd.categories = [TOPIC.get(t, t) for t, _ in reversed(keep)]
        cd.add_series(k, [round(v) for _, v in reversed(keep)])
        gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(px), Inches(py + 0.4), Inches(pw), Inches(ph - 0.4), cd)
        c2 = gf.chart; c2.has_legend = False; c2.has_title = False; c2.font.name = FONT
        inner(c2, 0.62, 0.0, 0.25, 1.0)
        pl = c2.plots[0]; pl.gap_width = 40
        sr = pl.series[0]; sr.format.fill.solid(); sr.format.fill.fore_color.rgb = rgb(COL[k])
        pl.has_data_labels = True; dls = pl.data_labels
        dls.number_format = '#,##0'; dls.number_format_is_linked = False; dls.position = XL_LABEL_POSITION.OUTSIDE_END
        dls.font.size = Pt(10); dls.font.color.rgb = rgb(INK2); dls.font.name = FONT
        va, ca = c2.value_axis, c2.category_axis
        va.visible = False; va.has_major_gridlines = False; va.minimum_scale = 0
        axis_font(ca, 10, INK); ca.format.line.color.rgb = rgb(COL[k]); ca.major_tick_mark = XL_TICK_MARK.NONE
        # leader from the slice to the panel
        sx, sy = edge(mids[i], R + 0.04)
        tx = px - 0.1 if px > CX else px + pw + 0.1
        ty = py + ph / 2
        ln = s.shapes.add_connector(1, Inches(sx), Inches(sy), Inches(tx), Inches(ty))
        ln.line.color.rgb = rgb(COL[k]); ln.line.width = Pt(1.25)

# ---------- Where the money comes from: types, with each one's instruments (or financiers) drawn out ----------
TYPES = ["other non-African finance", "other African finance", "aid", "budget"]   # clockwise from START
TNAME = {"other non-African finance": "Non-African finance", "other African finance": "African finance",
         "aid": "Aid", "budget": "National budgets"}
INAME = {"Self Funded": "Self-funded", "Unknown": "Not stated", "MoU": "MoU",
         "Concessional Loan": "Concessional loan", "Commercial Loan": "Commercial loan",
         "Technical Assistance": "Technical assistance", "Joint Venture": "Joint venture", "Line of Credit": "Line of credit"}
FNAME = {"International Finance Corporation (IFC)": "IFC", "US International Development Finance Corporation (DFC)": "US DFC",
         "Bergmans Security Consultants and Supplies Limited": "Bergmans Security", "African Development Bank (AfDB)": "AfDB",
         "Export-Import Bank of China (China Eximbank)": "China Eximbank", "Agence Française de Développement": "AFD",
         "United Nations Development Programme (UNDP)": "UNDP", "Yas (Yas Tanzania / Yas Fibre)": "Yas",
         "Economic Development Cooperation Fund": "Korea EDCF", "U.S. Department of State": "US State Department",
         "Unknown": "Not stated"}

def drawn_out(field, title, sub, note, names, panels, top=None):
    """A pie of the four sources, each source in `panels` drawn out as bars of its `field` (a column name, or
    a dict of type to column). `top` caps the bars per source (the rest one Other bar); without it, items
    under 3% of their source are Other. A source with no panel is named beside its slice."""
    fld = field if isinstance(field, dict) else collections.defaultdict(lambda: field)
    inst = collections.defaultdict(collections.Counter)   # type -> item -> US$ m
    for r in INYEARS: inst[r["type"]][r[fld[r["type"]]] or "Unknown"] += usd(r)
    tot_t = {t: sum(inst[t].values()) for t in TYPES}; total = sum(tot_t.values())
    s = prs.slides.add_slide(BLANK)
    frame(s, title, sub(inst, tot_t), note)
    CX, CY, R = 6.55, 4.15, 1.45
    cd = CategoryChartData(); cd.categories = [TNAME[t] for t in TYPES]
    cd.add_series("Sources", [round(tot_t[t]) for t in TYPES])
    gf = s.shapes.add_chart(XL_CHART_TYPE.PIE, Inches(CX - R), Inches(CY - R), Inches(2 * R), Inches(2 * R), cd)
    ch = gf.chart; ch.has_legend = False; ch.has_title = False; inner(ch, 0, 0, 1, 1)
    START = 346  # non-African finance upper right, African finance at the bottom, aid lower left, budgets upper left
    fsa = ch.plots[0]._element.find(qn("c:firstSliceAng"))
    if fsa is None: fsa = etree.SubElement(ch.plots[0]._element, qn("c:firstSliceAng"))
    fsa.set("val", str(START))
    ch.plots[0].vary_by_categories = True
    for i, pt in enumerate(ch.plots[0].series[0].points):
        pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(SRC_COL[TYPES[i]])
        pt.format.line.color.rgb = rgb(PAPER); pt.format.line.width = Pt(1.5)
    mids, acc = [], 0
    for t in TYPES:
        mids.append(math.radians(START + 360 * (acc + tot_t[t] / 2) / total)); acc += tot_t[t]
    def edge(a_, r_): return CX + r_ * math.sin(a_), CY - r_ * math.cos(a_)
    for i, t in enumerate(TYPES):
        x_, y_ = edge(mids[i], R * 0.62)
        text(s, x_ - 0.5, y_ - 0.17, 1.0, 0.34, f"{100 * tot_t[t] / total:.0f}%", 16,
             color=INK if t == "budget" else "FFFFFF", bold=True, align=PP_ALIGN.CENTER)
    if "budget" not in panels:   # budgets: named beside their slice, no panel
        x_, y_ = edge(mids[3], R + 0.15)
        text(s, x_ - 2.6, y_ - 0.5, 2.5, 0.3, [(TNAME["budget"], {"bold": True, "color": "B7801A"}), (f"  {tot_t['budget']:,.0f}", {"color": INK2})], 17, align=PP_ALIGN.RIGHT)
        text(s, x_ - 2.6, y_ - 0.2, 2.5, 0.3, "States’ own lines: no instruments", 10.5, color=FAINT, align=PP_ALIGN.RIGHT)
    for i, k in enumerate(TYPES):
        if k not in panels: continue
        px, py, pw, ph = panels[k]; ctot = tot_t[k]
        tops = [(n, v) for n, v in inst[k].most_common() if v > 0]
        if top:
            keep, rest = tops[:top[k]], tops[top[k]:]
        else:
            keep = [(n, v) for n, v in tops if v / ctot >= 0.03]
            rest = [(n, v) for n, v in tops if v / ctot < 0.03]
        if len(rest) == 1: keep += rest
        elif rest: keep.append((f"Other {len(rest)}" if top else "Other", sum(v for _, v in rest)))
        col = SRC_COL[k]
        hcol = "B7801A" if k == "budget" else col   # the budget gold is too pale for text
        text(s, px, py, pw, 0.3, [(TNAME[k], {"bold": True, "color": hcol}), (f"  {ctot:,.0f}", {"color": INK2})]
             + ([("  by country", {"color": FAINT, "size": 12})] if fld[k] == "country" else []), 17)
        cd = CategoryChartData(); cd.categories = [names.get(n, n) for n, _ in reversed(keep)]
        cd.add_series(k, [round(v) for _, v in reversed(keep)])
        gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(px), Inches(py + 0.4), Inches(pw), Inches(ph - 0.4), cd)
        c2 = gf.chart; c2.has_legend = False; c2.has_title = False; c2.font.name = FONT
        inner(c2, 0.62, 0.0, 0.25, 1.0)
        pl = c2.plots[0]; pl.gap_width = 40
        sr = pl.series[0]; sr.format.fill.solid(); sr.format.fill.fore_color.rgb = rgb(col)
        if top:   # the Other bar in grey: it is many financiers, not one
            pt = sr.points[0]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(GREY)
        pl.has_data_labels = True; dls = pl.data_labels
        dls.number_format = '#,##0'; dls.number_format_is_linked = False; dls.position = XL_LABEL_POSITION.OUTSIDE_END
        dls.font.size = Pt(10); dls.font.color.rgb = rgb(INK2); dls.font.name = FONT
        va, ca = c2.value_axis, c2.category_axis
        va.visible = False; va.has_major_gridlines = False; va.minimum_scale = 0
        axis_font(ca, 10, INK); ca.format.line.color.rgb = rgb(col); ca.major_tick_mark = XL_TICK_MARK.NONE
        sx, sy = edge(mids[i], R + 0.04)
        tx = px - 0.1 if px > CX else px + pw + 0.1
        ln = s.shapes.add_connector(1, Inches(sx), Inches(sy), Inches(tx), Inches(py + ph / 2))
        ln.line.color.rgb = rgb(col); ln.line.width = Pt(1.25)
    return inst, tot_t

drawn_out("instrument", "Where the money comes from",
          lambda inst, tot_t: f"All digital finance in Africa, {YEARS[0]} to {YEARS[-1]}, by source and instrument. Self-funded investment and "
          f"memoranda of understanding make up {100 * sum(inst[t][i] for t in TYPES[:2] for i in ('Self Funded', 'MoU')) / (tot_t[TYPES[0]] + tot_t[TYPES[1]]):.0f}% "
          "of African and non-African finance.  US$ millions",
          DEF + " Instruments under 3% of their source are grouped as Other. "
          f"National budgets have no instrument breakdown. As recorded to {AS_AT}.",
          INAME, {TYPES[0]: (8.45, 1.75, 4.3, 2.75), TYPES[1]: (8.45, 4.75, 4.3, 1.8), TYPES[2]: (0.6, 4.45, 4.1, 1.3)})

FTOP = {TYPES[0]: 7, TYPES[1]: 4, TYPES[2]: 5, "budget": 6}   # named financiers (budgets: countries) per source; the rest one grey Other bar
def _fsub(inst, tot_t):
    lead = {t: sum(v for _, v in inst[t].most_common(FTOP[t])) / tot_t[t] for t in TYPES[:3]}
    wb = inst["aid"]["World Bank"] / tot_t["aid"]
    if wb < 0.4: print(f"WARNING: financiers slide subtitle: World Bank {wb:.0%} of aid")
    return (f"All digital finance in Africa, {YEARS[0]} to {YEARS[-1]}, by source and financier, and national budgets by country. The World Bank alone is {100 * wb:.0f}% of aid "
            f"and MTN Group {100 * inst[TYPES[1]]['MTN Group'] / tot_t[TYPES[1]]:.0f}% of African finance; non-African finance is spread across {len(inst[TYPES[0]])} financiers.  US$ millions")
drawn_out({**{t: "financier" for t in TYPES[:3]}, "budget": "country"}, "Who the money comes from", _fsub,
          DEF + " Budgets by country, all ministries and agencies combined. "
          f"Grey bars: the rest, with their number. As recorded to {AS_AT}.",
          {**FNAME, **{k: r["Country Name"] for k, r in REF.items()}},
          {TYPES[0]: (8.45, 1.75, 4.3, 2.75), TYPES[1]: (8.45, 4.75, 4.3, 1.8), TYPES[2]: (0.6, 4.3, 4.1, 2.25),
           "budget": (0.6, 1.75, 4.1, 2.35)}, top=FTOP)

# ---------- Last slide: the foundations only states and donors pay for ----------
if True:
    cols = ["aid", "budget", "other African finance", "other non-African finance"]
    piv = collections.defaultdict(lambda: {c: 0.0 for c in cols})
    for (c, t), d in cell.items():
        for k, v in d.items(): piv[t][k] += v
    allf = {c: sum(piv[t][c] for t in piv) for c in cols}
    found = list(FOUNDATIONS)
    found.sort(key=lambda t: -sum(piv[t].values()))
    PRIV = ("other African finance", "other non-African finance")
    ftot = {c: sum(piv[k][c] for k in found) for c in cols}; fsum = sum(ftot.values())
    priv, privall = sum(ftot[c] for c in PRIV), sum(allf[c] for c in PRIV)
    s = prs.slides.add_slide(BLANK)
    frame(s, "The foundations only states and donors pay for",
          f"Standards, data protection, regulation, research and public participation get {100 * fsum / sum(allf.values()):.0f}% "
          f"of digital finance. Budgets and aid pay for nearly all of it; private finance put in US${priv:.1f} million of US${privall / 1000:.1f} billion.",
          f"Ten of the smallest topics, 2024 to 2026, as recorded to {AS_AT}. " + DEF)
    x = 0.6
    for t in ["budget", "aid", "other African finance", "other non-African finance"]:
        sw = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.88), Inches(0.2), Inches(0.2))
        sw.fill.solid(); sw.fill.fore_color.rgb = rgb(SRC_COL[t]); sw.line.fill.background()
        text(s, x + 0.28, 1.83, 2.2, 0.3, NAMES[t], 14, color=INK2)
        x += 0.28 + len(NAMES[t]) * 0.085 + 0.45
    text(s, 11.45, 2.2, 1.28, 0.3, "US$ millions", 12, color=FAINT, align=PP_ALIGN.RIGHT)
    cats = ["All digital finance", "The ten below"] + [TOPIC.get(k, k).replace("Public debate and participation in policymaking", "Public debate and participation") for k in found]
    data = [allf, ftot] + [piv[k] for k in found]
    order_ = ["budget", "aid", "other African finance", "other non-African finance"]
    cd = CategoryChartData(); cd.categories = list(reversed(cats))
    for t in order_:
        cd.add_series(NAMES[t], [round(100 * d[t] / sum(d.values()), 1) for d in reversed(data)])
    CY_, CH_ = 2.5, 4.05
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED_100, Inches(0.6), Inches(CY_), Inches(10.9), Inches(CH_), cd)
    ch = gf.chart; ch.has_legend = False; ch.has_title = False; ch.font.name = FONT
    inner(ch, 0.3, 0.0, 0.68, 0.92)
    pl = ch.plots[0]; pl.gap_width = 45; pl.overlap = 100
    va, ca = ch.value_axis, ch.category_axis
    va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = rgb(RULE)
    va.major_unit = 0.25; va.tick_labels.number_format = '0%'; va.tick_labels.number_format_is_linked = False
    va.format.line.fill.background(); axis_font(va)
    axis_font(ca, 12, INK); ca.format.line.color.rgb = rgb(INK2); ca.major_tick_mark = XL_TICK_MARK.NONE
    for ser, t in zip(pl.series, order_):
        ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(SRC_COL[t])
        ser.format.line.color.rgb = rgb(PAPER); ser.format.line.width = Pt(1)
        for i, d in enumerate(reversed(data)):
            v = 100 * d[t] / sum(d.values())
            if round(v) >= 8:
                dl = ser.points[i].data_label; dl.has_text_frame = True; dl.text_frame.text = str(round(v))
                dl.position = XL_LABEL_POSITION.CENTER
                f = dl.text_frame.paragraphs[0].runs[0].font
                f.size = Pt(11); f.bold = True; f.name = FONT; f.color.rgb = rgb(INK if t in ("budget", "aid") else "FFFFFF")
    n_ = len(cats); rowh = CH_ * 0.92 / n_
    for i, d in enumerate(data):
        text(s, 11.6, CY_ + rowh * i + rowh / 2 - 0.13, 1.13, 0.26, f"{sum(d.values()):,.0f}", 12,
             color=INK if i < 2 else INK2, bold=i < 2, align=PP_ALIGN.RIGHT)
    ln = s.shapes.add_connector(1, Inches(0.6), Inches(CY_ + rowh * 2), Inches(12.73), Inches(CY_ + rowh * 2))
    ln.line.color.rgb = rgb(INK2); ln.line.width = Pt(0.75)

# ---------- Connectivity per km² beside all finance per head: two maps, then one combined ----------
if True:
    import json
    area = {k: float(r["Area (sq km)"]) for k, r in REF.items() if r["Area (sq km)"]}
    popn = {k: float(r["Population"]) for k, r in REF.items() if r["Population"]}
    small = {k for k, v in area.items() if v < SMALL_KM2}
    spc, spa = collections.Counter(), collections.Counter()
    for r in INYEARS:
        c = r["country"]
        if c not in REF or c in small: continue
        spa[c] += usd(r) * 1e6
        if r["primary_topic"] == "Connectivity": spc[c] += usd(r) * 1e6
    perkm = {k: v / area[k] for k, v in spc.items() if v > 0 and k in area}
    perhd = {k: v / popn[k] for k, v in spa.items() if v > 0 and k in popn}   # all digital finance, deliberately
    geo = json.load(io.open(os.path.join(ROOT, "site", "maturity", "data", "africa.json"), encoding="utf-8"))
    NAME = {f["properties"]["iso3"]: f["properties"]["name"] for f in geo["features"]}
    NAME.update({"COD": "DR Congo", "CAF": "Central African Rep."})
    SHADES = ["F3D9D2", "E7AB9F", "D4705A", "C84B2F", "8E2F1B"]
    def bins(d, n=5):
        v = sorted(d.values()); return [v[int(len(v) * q / n)] for q in range(1, n)]
    def cls(x, b): return sum(x >= t for t in b)
    LON0, LON1, LAT0, LAT1 = -18.0, 52.0, -35.5, 38.0
    def shapes(slide, colf, ox, oy, h):
        sc = h / (LAT1 - LAT0)
        for f in geo["features"]:
            k = f["properties"]["iso3"]; g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                ring = poly[0]
                if len(ring) < 4: continue
                pts = [(Inches(ox + (x - LON0) * sc), Inches(oy + (LAT1 - y) * sc)) for x, y in ring]
                fb = slide.shapes.build_freeform(pts[0][0], pts[0][1], scale=1.0)
                fb.add_line_segments(pts[1:], close=True)
                shp = fb.convert_to_shape(); shp.name = k
                c = colf(k); shp.fill.solid(); shp.fill.fore_color.rgb = rgb(c or PAPER)
                shp.line.color.rgb = rgb(PAPER if c else 'B5B1A8'); shp.line.width = Pt(0.5); shp.shadow.inherit = False
        return ox + (LON1 - LON0) * sc
    def drawmap(slide, d, ox, oy, h, fmt, heading):
        b = bins(d)
        text(slide, ox, oy - 0.42, 5.5, 0.3, heading, 14, color=INK2, bold=True)
        right = shapes(slide, lambda k: SHADES[cls(d[k], b)] if k in d else "E6E3DC", ox, oy, h)
        edges = [min(d.values())] + b + [max(d.values())]
        lx, ly = ox, oy + h + 0.08
        for i in range(5):
            sw = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(lx + i * 0.95), Inches(ly), Inches(0.93), Inches(0.14))
            sw.fill.solid(); sw.fill.fore_color.rgb = rgb(SHADES[i]); sw.line.fill.background(); sw.shadow.inherit = False
            text(slide, lx + i * 0.95, ly + 0.17, 0.93, 0.22, f"{fmt(edges[i])}–{fmt(edges[i + 1])}", 9, color=INK2, align=PP_ALIGN.CENTER)
        tx = right + 0.1
        text(slide, tx, oy + 0.2, 1.9, 0.3, "Highest", 11, color=FAINT, bold=True)
        for i, (k, v) in enumerate(sorted(d.items(), key=lambda kv: -kv[1])[:5]):
            text(slide, tx, oy + 0.5 + i * 0.3, 1.35, 0.28, NAME.get(k, k), 11, color=INK)
            text(slide, tx + 1.2, oy + 0.5 + i * 0.3, 0.7, 0.28, fmt(v), 11, color=INK, bold=True, align=PP_ALIGN.RIGHT)
        text(slide, tx, oy + 2.2, 1.9, 0.3, "Lowest", 11, color=FAINT, bold=True)
        for i, (k, v) in enumerate(sorted(d.items(), key=lambda kv: kv[1])[:3]):
            text(slide, tx, oy + 2.5 + i * 0.3, 1.35, 0.28, NAME.get(k, k), 11, color=INK2)
            text(slide, tx + 1.2, oy + 2.5 + i * 0.3, 0.7, 0.28, fmt(v), 11, color=INK2, align=PP_ALIGN.RIGHT)
    both = sorted(set(perkm) & set(perhd))
    lowboth = [k for k in both if not cls(perkm[k], bins(perkm)) and not cls(perhd[k], bins(perhd))]
    def namelist(ks):
        ns = [NAME.get(k, k).replace("Central African Rep.", "the Central African Republic") for k in ks]
        return ", ".join(ns[:-1]) + " and " + ns[-1] if len(ns) > 1 else "".join(ns)
    FOOT = (f"{YEARS[0]} to {YEARS[-1]}, as recorded to {AS_AT}; commitments, not disbursements. Regional commitments and the "
            f"{WORD.get(len(small), len(small))} smallest countries are left out. ")
    # two maps
    s = prs.slides.add_slide(BLANK)
    top_a = max(perkm, key=perkm.get); top_h = max(perhd, key=perhd.get)
    frame(s, "Where the money lands",
          f"{NAME[top_a]} leads on connectivity per square kilometre, {NAME[top_h]} on all digital finance per head. "
          f"{namelist(lowboth)} are in the lowest fifth on both.",
          FOOT + "Grey: none recorded. Colours: five equal-count groups.")
    drawmap(s, perkm, 0.6, 2.25, 3.75, lambda v: f"{v:,.0f}", "Connectivity, US$ per square kilometre")
    drawmap(s, perhd, 6.85, 2.25, 3.75, lambda v: f"{v:,.1f}" if v < 10 else f"{v:,.0f}", "All digital finance, US$ per head")
    # one combined (bivariate) map: thirds of each measure, crossed
    BIV = [["E8E8E8", "E4ACAC", "C85A5A"],     # rows: per head low to high; columns: per km² low to high
           ["B0D5DF", "AD9EA5", "985356"],
           ["64ACBE", "627F8C", "574249"]]
    bk, bh = bins(perkm, 3), bins(perhd, 3)
    def cell(k): return cls(perhd[k], bh), cls(perkm[k], bk)
    s = prs.slides.add_slide(BLANK)
    corners = {(2, 2): [], (0, 2): [], (2, 0): [], (0, 0): []}
    for k in both:
        if cell(k) in corners: corners[cell(k)].append(k)
    frame(s, "Where the money lands, on one map",
          "Each country is shaded by both measures at once: red for connectivity per square kilometre, blue for "
          "all digital finance per head. Dark is high on both; pale is low on both.",
          FOOT + "Each measure split into three equal-count groups. Outlined: one measure or none recorded.")
    MX, MY, MH = 0.6, 1.95, 4.55
    right = shapes(s, lambda k: BIV[cell(k)[0]][cell(k)[1]] if k in both else None, MX, MY, MH)
    # key: a 3x3 grid, per km² rising to the right, per head rising upward
    KX, KY, KS = right + 0.75, 2.1, 0.36
    for r_ in range(3):
        for c_ in range(3):
            sq = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(KX + c_ * KS), Inches(KY + (2 - r_) * KS), Inches(KS), Inches(KS))
            sq.fill.solid(); sq.fill.fore_color.rgb = rgb(BIV[r_][c_]); sq.line.color.rgb = rgb(PAPER); sq.shadow.inherit = False
    text(s, KX, KY + 3 * KS + 0.05, 1.9, 0.25, "Connectivity per km² →", 10, color=INK2)
    tb = text(s, KX - 0.66, KY + 1.5 * KS - 0.12, 1.08, 0.25, "All per head →", 10, color=INK2, align=PP_ALIGN.CENTER)
    tb.rotation = 270
    # the four corners, named
    GX = KX + 1.45; gy = 1.95
    for (r_, c_), label in (((2, 2), "High on both"), ((0, 2), "Connectivity, little else"),
                            ((2, 0), "Other finance, little connectivity"), ((0, 0), "Low on both")):
        ks = sorted(corners[(r_, c_)], key=lambda k: -(perkm[k] / max(perkm.values()) + perhd[k] / max(perhd.values())))
        sw = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(GX), Inches(gy + 0.04), Inches(0.2), Inches(0.2))
        sw.fill.solid(); sw.fill.fore_color.rgb = rgb(BIV[r_][c_]); sw.line.fill.background(); sw.shadow.inherit = False
        text(s, GX + 0.3, gy, 3.3, 0.28, label, 12, color=INK, bold=True)
        text(s, GX + 0.3, gy + 0.3, 3.2, 0.75, ", ".join(NAME.get(k, k) for k in ks) or "None", 10.5, color=INK2)
        gy += 1.12

# ---------- Intro: three partial pictures converge on one dataset (Bill, 2026-11-25) ----------
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE
s = prs.slides.add_slide(BLANK)
bg = s.background.fill; bg.solid(); bg.fore_color.rgb = rgb(PAPER)
text(s, 0.6, 0.35, 12.1, 0.7, "Corpus joins up development finance", 34, bold=True)
text(s, 0.6, 1.05, 11.5, 0.7, "Until now there has been no joined-up approach to understanding development finance. "
     "Corpus is the first integrated dataset of finance for digital transformation in Africa.", 16, color=INK2)
NSUB = len({r["subtopic_id"] for r in csv.DictReader(io.open(os.path.join(ROOT, "lookups", "finance-subtopics.csv"), encoding="utf-8-sig"))})
NTOP = len({r["topic_id"] for r in csv.DictReader(io.open(os.path.join(ROOT, "lookups", "finance-subtopics.csv"), encoding="utf-8-sig"))})
LEFT = [("Aid", SRC_COL["aid"], "Reported to IATI and the OECD. Misses lenders such as China, and can lag a year behind the commitment."),
        ("National budgets", SRC_COL["budget"], "Each country publishes in its own format, with its own chart of accounts."),
        ("Private sector", SRC_COL["other non-African finance"], "Structured data sits behind expensive paywalls.")]
RIGHT = [("All", "Covers all sources", "Datasets, portals, trade journals, national newspapers and press releases."),
         (f"{NTOP}·{NSUB}", "One classification", f"Every transaction classified against {NTOP} topics and {NSUB} sub-topics."),
         ("Daily", "Up to date", "Every potential source swept every day."),
         ("Free", "Public and transparent", "Free to all. Every row linked to its published source. Open-source code.")]
CX, CY, R = 6.67, 4.33, 1.05                     # the Corpus hub
text(s, 0.6, 1.95, 3.9, 0.3, "UNTIL NOW: THREE PARTIAL PICTURES", 11, color=FAINT, bold=True)
text(s, 8.55, 1.95, 4.0, 0.3, "CORPUS: ONE DATASET", 11, color=FAINT, bold=True)
LX, LW, LH, LY0, LG = 0.6, 3.9, 1.15, 2.35, 0.3
for i, (head, col, body) in enumerate(LEFT):
    y = LY0 + i * (LH + LG)
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(LX + LW), Inches(y + LH / 2), Inches(CX), Inches(CY))
    ln.line.color.rgb = rgb(col); ln.line.width = Pt(3)
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(LX), Inches(y), Inches(LW), Inches(LH))
    c.adjustments[0] = 0.08; c.fill.solid(); c.fill.fore_color.rgb = rgb("FFFFFF"); c.shadow.inherit = False
    c.line.color.rgb = rgb(col); c.line.width = Pt(1.5); c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    d = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(LX + 0.2), Inches(y + 0.2), Inches(0.24), Inches(0.24))
    d.fill.solid(); d.fill.fore_color.rgb = rgb(col); d.line.fill.background(); d.shadow.inherit = False
    text(s, LX + 0.55, y + 0.16, LW - 0.75, 0.3, head, 16, bold=True)
    text(s, LX + 0.55, y + 0.5, LW - 0.75, 0.65, body, 12, color=INK2)
RX, RW, RH, RY0, RG = 8.55, 4.18, 0.87, 2.35, 0.19
for i, (big, head, body) in enumerate(RIGHT):
    y = RY0 + i * (RH + RG)
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(CX), Inches(CY), Inches(RX), Inches(y + RH / 2))
    ln.line.color.rgb = rgb(ACCENT); ln.line.width = Pt(2)
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(RX), Inches(y), Inches(RW), Inches(RH))
    c.adjustments[0] = 0.1; c.fill.solid(); c.fill.fore_color.rgb = rgb("FFFFFF"); c.shadow.inherit = False
    c.line.color.rgb = rgb(RULE); c.line.width = Pt(0.75)
    text(s, RX + 0.1, y, 1.05, RH, big, 20, color=ACCENT, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, RX + 1.25, y + 0.08, RW - 1.4, 0.3, head, 14, bold=True)
    text(s, RX + 1.25, y + 0.36, RW - 1.4, 0.5, body, 11, color=INK2)
hub = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(CX - R), Inches(CY - R), Inches(2 * R), Inches(2 * R))
hub.fill.solid(); hub.fill.fore_color.rgb = rgb(ACCENT); hub.line.color.rgb = rgb(PAPER); hub.line.width = Pt(4); hub.shadow.inherit = False
text(s, CX - R, CY - 0.42, 2 * R, 0.5, "Corpus", 26, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER)
text(s, CX - R + 0.15, CY + 0.12, 2 * R - 0.3, 0.5, "one integrated dataset", 12, color="FFFFFF", align=PP_ALIGN.CENTER)
ln = s.shapes.add_connector(1, Inches(0.6), Inches(6.62), Inches(12.73), Inches(6.62))
ln.line.color.rgb = rgb(RULE); ln.line.width = Pt(0.75)
text(s, 0.6, 6.68, 12.1, 0.45, "Scope: financial commitments of relevance to digital transformation in Africa, "
     "from national budgets, aid, and African and non-African financiers.", 10, color=FAINT)
text(s, 8.7, 7.08, 4.03, 0.25, "data-landscapers.io", 10, color=FAINT, align=PP_ALIGN.RIGHT)

# ---------- Where the data comes from: rows by kind of source (Bill, 2026-11-25) ----------
CAT = os.path.join(ROOT, "outputs", "catalogue", "catalogue-internal.csv")
SKIND = {r["slug"]: r.get("source_kind", "") for r in csv.DictReader(io.open(CAT, encoding="utf-8-sig"))}
if not any(SKIND.values()):
    print("WARNING: catalogue-internal.csv has no source_kind; run scripts/rebuild.py --catalogue")
REC = {r["deal_id"]: r["record"] for r in csv.DictReader(io.open(
    os.path.join(ROOT, "outputs", "non-state-finance", "all-nonstate.csv"), encoding="utf-8-sig"))}
DOC = {r["deal_id"]: r["doc_type"] for r in csv.DictReader(io.open(
    os.path.join(ROOT, "budgets", "budgets-all-countries.csv"), encoding="utf-8-sig"))}
SK_LBL = {r["source_kind"]: r["label"] for r in csv.DictReader(io.open(
    os.path.join(ROOT, "lookups", "source-kinds.csv"), encoding="utf-8-sig"))}
NS_KINDS = [("dataset", "2E4A62"), ("trade", "4F86A6"), ("news", "9CC3D5"), ("press", "C84B2F"),
            ("document", "E39A84"), ("other", "C9C6BC")]                # research folds into other
BUD_KINDS = [("Budget laws (votes)", "8A5F12", {"appropriation-act"}),
             ("Estimates (proposals)", "D9A23A", {"budget-estimates"}),
             ("Decrees", "EBCB86", {"executive-instrument", "board-budget"}),
             ("Execution reports", "5C4A2A", {"implementation-report", "treasury-release", "ifmis-extract"}),
             ("Audits", "1A1A18", {"audited-accounts"}),
             ("Other", "C9C6BC", None)]
sk_n = collections.defaultdict(collections.Counter); bud_n = collections.Counter(); unk = 0
for r in INYEARS:
    if r["type"] == "budget":
        dt = DOC.get(r["deal_id"], "")
        bud_n[next((l for l, _, ds in BUD_KINDS if ds and dt in ds), "Other")] += 1
    else:
        k = SKIND.get(REC.get(r["deal_id"], ""), "")
        if not k: unk += 1
        sk_n[r["type"]][k if k in dict(NS_KINDS) else "other"] += 1
if unk: print(f"WARNING: sources slide: {unk} non-state rows with no source_kind")
s = prs.slides.add_slide(BLANK)
ns_tot = {t: sum(sk_n[t].values()) for t in sk_n}
aid_ds = sk_n["aid"]["dataset"] / ns_tot["aid"]
oth = [t for t in ("other African finance", "other non-African finance")]
oth_ds = sum(sk_n[t]["dataset"] for t in oth) / sum(ns_tot[t] for t in oth)
if aid_ds < 0.6 or oth_ds > 0.35:
    print(f"WARNING: sources slide subtitle: aid from datasets {aid_ds:.0%}, other finance {oth_ds:.0%}")
frame(s, "Where the data comes from",
      f"{aid_ds:.0%} of aid commitments are read from datasets such as OECD CRS and IATI. Most other finance is found "
      "in press releases, the trade press and the news. Budget lines come from the budget documents themselves.  Number of rows",
      "Each row is counted by the source it was read from. A news story that repeats a press release counts as news. "
      "Budget estimates are the line-item volumes, as tabled or as approved. "
      f"Other includes research and unclassified sources. {YEARS[0]} to {YEARS[-1]}, as recorded to {AS_AT}.")
BX, BW, BH = 3.35, 9.38, 0.62
def bar(y, parts, lblw=0.5):
    tot = sum(n for _, n, _ in parts); x = BX
    for lbl, n, col in parts:
        if not n: continue
        w = BW * n / tot
        sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(BH))
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(col); sh.line.color.rgb = rgb(PAPER); sh.line.width = Pt(1.5)
        sh.shadow.inherit = False
        if w >= lblw:
            dark = col in ("2E4A62", "4F86A6", "C84B2F", "8A5F12", "5C4A2A", "1A1A18")
            text(s, x, y, w, BH, f"{n:,}", 13, color="FFFFFF" if dark else INK, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        x += w
def legend(y, items):
    x = BX
    for lbl, col in items:
        sw = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.05), Inches(0.18), Inches(0.18))
        sw.fill.solid(); sw.fill.fore_color.rgb = rgb(col); sw.line.fill.background(); sw.shadow.inherit = False
        tw = 0.074 * len(lbl) + 0.1
        text(s, x + 0.26, y, tw, 0.28, lbl, 12, color=INK2); x += 0.26 + tw + 0.2
def rowlabel(y, name, n):
    text(s, 0.6, y + 0.02, 2.6, 0.3, name, 15, bold=True)
    text(s, 0.6, y + 0.33, 2.6, 0.25, f"{n:,} rows", 11, color=FAINT)
legend(1.95, [(SK_LBL[k], c) for k, c in NS_KINDS])
y = 2.4
for t in ("aid", "other non-African finance", "other African finance"):
    rowlabel(y, NAMES[t], ns_tot[t])
    bar(y, [(k, sk_n[t][k], c) for k, c in NS_KINDS]); y += BH + 0.25
y += 0.1
bt = sum(bud_n.values())                                       # a count where the bar cannot carry one
legend(y, [(l if BW * bud_n[l] / bt >= 0.5 else f"{l} {bud_n[l]:,}", c) for l, c, _ in BUD_KINDS]); y += 0.42
rowlabel(y, NAMES["budget"], sum(bud_n.values()))
bar(y, [(l, bud_n[l], c) for l, c, _ in BUD_KINDS])
print("sources:", {NAMES[t]: dict(sk_n[t]) for t in sk_n}, dict(bud_n))

# ---------- National budgets: three slides (Bill, 2026-12-01) ----------
# Budget rows only. A country's latest year is "thin" when it holds under half the mean of its other years: usually
# a year not yet fully recorded (Morocco 2026 at the time of writing). It is marked, and left out of the average.
BUD = [r for r in INYEARS if r["type"] == "budget"]
GOLD = ["F6E7C4", "EBCB86", "D9A23A", "B07E1F", "8A5F12"]
bcy = collections.defaultdict(lambda: collections.defaultdict(float))
for r in BUD: bcy[r["country"]][r["year"]] += usd(r)
FULL = {c for c, d in bcy.items() if all(d.get(y, 0) > 0 for y in YEARS)}
def thin(c, y):
    oth = [bcy[c][x] for x in YEARS if x != y and bcy[c].get(x)]
    return bool(oth) and bcy[c].get(y, 0) < 0.5 * sum(oth) / len(oth)
THIN = sorted((c, YEARS[-1]) for c in bcy if bcy[c].get(YEARS[-1]) and thin(c, YEARS[-1]))   # the latest year only
def cname(c): return {"COD": "DR Congo", "CAF": "Central African Rep."}.get(c, REF.get(c, {}).get("Country Name", c))
BFOOT = (f"Lines identified in published budget documents, {YEARS[0]} to {YEARS[-1]}, as recorded to {AS_AT}; "
         "coverage of each budget varies. ")

# --- B1: what states budget for, by topic and year (countries with all three years) ---
bt = collections.defaultdict(lambda: collections.defaultdict(float))
for r in BUD:
    if r["country"] in FULL: bt[r["primary_topic"]][r["year"]] += usd(r)
btop = sorted(bt, key=lambda k: -sum(bt[k].values()))[:10]
ball = sum(sum(d.values()) for d in bt.values())
top3 = sum(sum(bt[k].values()) for k in btop[:3]) / ball
cy_ = bt["Cybersecurity"]; cyx = cy_["2026"] / cy_["2024"] if cy_["2024"] else 0
if set(btop[:3]) != {"Other GovTech and e-Gov", "Digital Identity and CRVS", "Connectivity"} or cyx < 2:
    print(f"WARNING: budget topics slide subtitle: top three {btop[:3]}, cybersecurity x{cyx:.1f}")
s = prs.slides.add_slide(BLANK)
frame(s, "What states budget for",
      f"E-government, digital identity and connectivity take {100 * top3:.0f}% of what African states budget for "
      f"digital. Cybersecurity is the riser: {cyx:.1f} times its 2024 level by 2026.  US$ millions a year",
      BFOOT + f"The {len(FULL)} countries with budget lines in all three years. Topics: the ten largest.")
LX0, LX1, Y0, RH_ = 4.1, 11.3, 2.35, 0.4
vmax = max(max(bt[k].values()) for k in btop) * 1.05
def xv(v): return LX0 + (LX1 - LX0) * v / vmax
for i, yr in enumerate(YEARS):                                    # key
    d = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(LX0 + i * 0.95), Inches(1.95), Inches(0.18), Inches(0.18))
    d.fill.solid(); d.fill.fore_color.rgb = rgb(GOLD[2 * i]); d.line.color.rgb = rgb(GOLD[4]); d.line.width = Pt(0.75); d.shadow.inherit = False
    text(s, LX0 + i * 0.95 + 0.25, 1.9, 0.7, 0.28, yr, 12, color=INK2)
text(s, 11.45, 1.9, 1.3, 0.28, f"{YEARS[-1]}", 12, color=FAINT, bold=True, align=PP_ALIGN.RIGHT)
for g in range(0, int(vmax) + 1, 250):                             # gridlines
    ln = s.shapes.add_connector(1, Inches(xv(g)), Inches(Y0 - 0.1), Inches(xv(g)), Inches(Y0 + 10 * RH_ - 0.05))
    ln.line.color.rgb = rgb(RULE); ln.line.width = Pt(0.5)
    text(s, xv(g) - 0.4, Y0 + 10 * RH_, 0.8, 0.22, f"{g:,}", 10, color=FAINT, align=PP_ALIGN.CENTER)
for j, k in enumerate(btop):
    y = Y0 + j * RH_ + RH_ / 2
    vs = [bt[k][yr] for yr in YEARS]
    text(s, 0.6, y - 0.15, 3.35, 0.3, TOPIC.get(k, k), 13, color=INK, align=PP_ALIGN.RIGHT)
    ln = s.shapes.add_connector(1, Inches(xv(min(vs))), Inches(y), Inches(xv(max(vs))), Inches(y))
    ln.line.color.rgb = rgb(GOLD[1]); ln.line.width = Pt(3)
    for i, v in enumerate(vs):
        d = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(xv(v) - 0.1), Inches(y - 0.1), Inches(0.2), Inches(0.2))
        d.fill.solid(); d.fill.fore_color.rgb = rgb(GOLD[2 * i]); d.line.color.rgb = rgb(GOLD[4]); d.line.width = Pt(0.75)
        d.shadow.inherit = False
    text(s, 11.45, y - 0.15, 1.28, 0.3, f"{vs[2]:,.0f}", 13, bold=True, align=PP_ALIGN.RIGHT)

# --- B2: who holds it, sector by topic ---
SEC_SHORT = {"Digital, ICT and telecoms": "ICT ministries", "Home affairs, identity and immigration": "Home affairs and identity",
             "Finance, revenue and financial services": "Finance and revenue", "National statistics office": "Statistics offices",
             "Executive and legislature": "Presidency and parliament", "Justice, police and security": "Justice and police",
             "Culture, sport, youth and media": "Culture, youth and media", "Public service and administration": "Public service",
             "Housing, land, water and urban development": "Land, housing and water", "Science and research": "Science and research"}
TOP_SHORT = {"Other GovTech and e-Gov": "E-gov", "Digital Identity and CRVS": "Identity and CRVS", "Connectivity": "Connectivity",
             "National statistics": "Statistics", "Sectoral management information systems": "Sector MIS",
             "Strategies, plans and policies": "Strategy and policy", "Registries": "Registries", "Cybersecurity": "Cybersecurity"}
sm = collections.defaultdict(lambda: collections.defaultdict(float))
for r in BUD: sm[r["sector"]][r["primary_topic"]] += usd(r)
secs = sorted(sm, key=lambda k: -sum(sm[k].values()))
tops = sorted({t for d in sm.values() for t in d}, key=lambda t: -sum(sm[s_][t] for s_ in sm))
ROWS_, COLS_ = secs[:9], tops[:8]
def cellv(sec, top):
    ss = secs[9:] if sec == "Other" else [sec]; tt_ = tops[8:] if top == "Other" else [top]
    return sum(sm[a][b] for a in ss for b in tt_)
btot = sum(sum(d.values()) for d in sm.values())
ict = sum(sm["Digital, ICT and telecoms"].values()) / btot
idh = sm["Home affairs, identity and immigration"]["Digital Identity and CRVS"] / sum(sm[a]["Digital Identity and CRVS"] for a in sm)
fin_top = max(sm["Finance, revenue and financial services"], key=sm["Finance, revenue and financial services"].get)
if ict > 0.4 or idh < 0.5 or fin_top != "Other GovTech and e-Gov":
    print(f"WARNING: budget sectors slide subtitle: ICT {ict:.0%}, identity in home affairs {idh:.0%}, finance's top {fin_top}")
s = prs.slides.add_slide(BLANK)
frame(s, "Digital budgets sit across government",
      f"ICT ministries hold only {100 * ict:.0f}% of what states budget for digital. Home affairs carries "
      f"{100 * idh:.0f}% of identity spending; finance ministries run the e-government of tax and treasury.  US$ millions",
      BFOOT + "Rows: the budget's ministry or agency, by sector. Columns: the line's primary topic. Shade: share of the whole.")
GX0, GY0, CW, CH_ = 3.55, 2.35, 0.84, 0.37
rows_ = ROWS_ + ["Other"]; cols_ = COLS_ + ["Other"]
cmax = max(cellv(a, b) for a in rows_ for b in cols_)
for j, b in enumerate(cols_):
    text(s, GX0 + j * CW, 1.8, CW, 0.52, TOP_SHORT.get(b, b), 9.5, color=INK2, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM)
text(s, GX0 + len(cols_) * CW + 0.15, 1.8, 1.5, 0.52, "Total", 10.5, color=INK2, bold=True, anchor=MSO_ANCHOR.BOTTOM)
rmax = max(sum(cellv(a, b) for b in cols_) for a in rows_)
for i, a in enumerate(rows_):
    y = GY0 + i * CH_
    text(s, 0.6, y, 2.85, CH_, SEC_SHORT.get(a, a), 12, color=INK, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    for j, b in enumerate(cols_):
        v = cellv(a, b); sh_ = v / cmax
        col = PAPER if v < 1 else GOLD[min(4, int(sh_ ** 0.5 * 5))]
        c = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(GX0 + j * CW), Inches(y), Inches(CW), Inches(CH_))
        c.fill.solid(); c.fill.fore_color.rgb = rgb(col if v >= 1 else "EFECE5"); c.line.color.rgb = rgb(PAPER); c.line.width = Pt(1.5)
        c.shadow.inherit = False
        if v >= 10:
            text(s, GX0 + j * CW, y, CW, CH_, f"{v:,.0f}", 11, color="FFFFFF" if col in GOLD[3:] else INK,
                 bold=v >= 500, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    rt = sum(cellv(a, b) for b in cols_)
    bx = GX0 + len(cols_) * CW + 0.15
    bw = 1.05 * rt / rmax
    br = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(bx), Inches(y + 0.08), Inches(bw), Inches(CH_ - 0.16))
    br.fill.solid(); br.fill.fore_color.rgb = rgb(SRC_COL["budget"]); br.line.fill.background(); br.shadow.inherit = False
    text(s, bx + bw + 0.06, y, 0.8, CH_, f"{rt:,.0f}", 11, color=INK2, anchor=MSO_ANCHOR.MIDDLE)

# --- B3: which states budget most: average a year, the three years, per head, share of GDP ---
def held(c): return [v for y, v in bcy[c].items() if v and (c, y) not in THIN]
avg = {c: sum(held(c)) / len(held(c)) for c in bcy if held(c)}
pop = {k: float(r["Population"]) for k, r in REF.items() if r["Population"]}
gdp = {k: float(r["GDP (current US$)"]) for k, r in REF.items() if r["GDP (current US$)"]}
ctop = sorted(avg, key=lambda c: -avg[c])[:15]
ph = {c: avg[c] * 1e6 / pop[c] for c in ctop if c in pop}
pg = {c: 100 * avg[c] * 1e6 / gdp[c] for c in ctop if c in gdp}
lead_h = max(ph, key=ph.get); lead_g = max(pg, key=pg.get)
s = prs.slides.add_slide(BLANK)
frame(s, "Which states budget most for digital",
      f"{cname(ctop[0])} budgets the most, {avg[ctop[0]]:,.0f} million dollars a year. Among the top fifteen, "
      + (f"{cname(lead_h)} spends the most both per head and as a share of its economy." if lead_h == lead_g else
       f"{cname(lead_h)} spends the most per head and {cname(lead_g)} the largest share of its economy."),
      BFOOT + "Average a year over the years recorded, less any pale year. "
      + (f"Pale bar: a {YEARS[-1]} under half the country's other years, likely not yet fully recorded. " if THIN else "")
      + "Population and GDP: World Bank, latest year.")
CY0, RH3 = 2.25, 0.278
COLX = {"name": 0.6, "bar": 2.75, "yrs": 7.55, "ph": 9.35, "pg": 11.15}
for k, lbl in (("bar", "Average a year, US$ millions"), ("yrs", " ".join(YEARS)), ("ph", "US$ per head"), ("pg", "% of GDP")):
    text(s, COLX[k], 1.9, 2.6, 0.28, lbl, 11, color=FAINT, bold=True)
amax = avg[ctop[0]]
phx, pgx = max(ph.values()), max(pg.values())
for i, c in enumerate(ctop):
    y = CY0 + i * RH3
    text(s, COLX["name"], y, 2.05, RH3, cname(c), 12, color=INK, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    bw = 4.0 * avg[c] / amax
    br = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(COLX["bar"]), Inches(y + 0.04), Inches(bw), Inches(RH3 - 0.08))
    br.fill.solid(); br.fill.fore_color.rgb = rgb(SRC_COL["budget"]); br.line.fill.background(); br.shadow.inherit = False
    text(s, COLX["bar"] + bw + 0.06, y, 0.7, RH3, f"{avg[c]:,.0f}", 11, color=INK2, anchor=MSO_ANCHOR.MIDDLE)
    ym = max(bcy[c].values())                                     # three small bars, the country's own scale
    for j, yr in enumerate(YEARS):
        v = bcy[c].get(yr, 0)
        if not v: continue
        h = (RH3 - 0.06) * v / ym
        b_ = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(COLX["yrs"] + 0.12 + j * 0.42), Inches(y + RH3 - 0.03 - h),
                                Inches(0.3), Inches(h))
        b_.fill.solid(); b_.fill.fore_color.rgb = rgb(GOLD[0] if (c, yr) in THIN else GOLD[2 + (j == 2)])
        b_.line.fill.background(); b_.shadow.inherit = False
    for k, d, mx, fmt in (("ph", ph, phx, lambda v: f"{v:,.2f}" if v < 10 else f"{v:,.1f}"), ("pg", pg, pgx, lambda v: f"{v:.2f}")):
        if c not in d: continue
        hi = c == max(d, key=d.get)
        tw = 1.1 * d[c] / mx
        tr = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(COLX[k]), Inches(y + 0.1), Inches(max(tw, 0.02)), Inches(RH3 - 0.2))
        tr.fill.solid(); tr.fill.fore_color.rgb = rgb(ACCENT if hi else "B5B1A8"); tr.line.fill.background(); tr.shadow.inherit = False
        text(s, COLX[k] + tw + 0.06, y, 0.6, RH3, fmt(d[c]), 11, color=INK if hi else INK2, bold=hi, anchor=MSO_ANCHOR.MIDDLE)
print("budgets: thin", THIN, "| top", [(c, round(avg[c])) for c in ctop[:5]], "| per head", lead_h, "| GDP", lead_g)

# --- B4: the sectors digital finance leaves behind (Bill, 2026-12-01): all sources, against the whole ---
NEG = [("Social protection", "Social protection", "8A8A80"), ("Agriculture, fisheries and rural development", "Agriculture", "5C5C55"),
       ("Local and territorial government", "Local government", "2E2E2A"), ("Environment", "Environment", ACCENT)]
st_ = collections.defaultdict(lambda: collections.defaultdict(float))
for r in INYEARS: st_[r["sector"]][r["type"]] += usd(r)
ALL = sum(sum(d.values()) for d in st_.values())
negv = {k: sum(st_[k].values()) for k, _, _ in NEG}
negp = sum(negv.values()) / ALL
bud_c = {k: len({c for c in bcy if any(r["sector"] == k for r in BUD if r["country"] == c)}) for k, _, _ in NEG}
env_b = st_["Environment"]["budget"]
if negp > 0.02:
    print(f"WARNING: neglected-sectors slide subtitle: share {negp:.1%}, environment budget {env_b:,.0f}")
s = prs.slides.add_slide(BLANK)
frame(s, "The sectors digital finance leaves behind",
      f"Social protection, agriculture, local government and the environment together get {100 * negp:.1f}% of digital "
      f"finance. States budget US${env_b:,.0f} million for the environment's digital needs, across three years and all of Africa.",
      f"All sources, {YEARS[0]} to {YEARS[-1]}, as recorded to {AS_AT}; commitments, not disbursements. Sector: the "
      "ministry or agency a budget line sits with, or the sector a commitment serves.")
# left: 1,000 squares, each a thousandth of all digital finance; the four sectors last, in their own colours
GCOL, GROW, SQ, GAP = 40, 25, 0.13, 0.025
GX0, GY0 = 0.6, 2.05
counts = [max(1, round(1000 * negv[k] / ALL)) for k, _, _ in NEG]
cols = ["D8D5CC"] * (1000 - sum(counts))
for (k, _, col), n_ in zip(NEG, counts): cols += [col] * n_
for i, col in enumerate(cols):
    r_, c_ = divmod(i, GCOL)
    q = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(GX0 + c_ * (SQ + GAP)), Inches(GY0 + r_ * (SQ + GAP)), Inches(SQ), Inches(SQ))
    q.fill.solid(); q.fill.fore_color.rgb = rgb(col); q.line.fill.background(); q.shadow.inherit = False
text(s, GX0, GY0 + GROW * (SQ + GAP) + 0.05, 4.2, 0.3,
     f"Each square: a thousandth of all digital finance, US${ALL / 1000:,.0f} million", 11, color=FAINT)
text(s, GX0 + GCOL * (SQ + GAP) - 2.6, GY0 + GROW * (SQ + GAP) + 0.03, 2.6, 0.3,
     f"These four: {sum(counts)} squares", 12, color=ACCENT, bold=True, align=PP_ALIGN.RIGHT)
# right: each sector, its total by source, and how many states budget for it at all
RX0, RY0, RW_ = 7.15, 2.05, 3.3
text(s, RX0, RY0 - 0.02, 3.0, 0.28, "US$ millions, 2024 to 2026", 11, color=FAINT, bold=True)
text(s, 11.2, RY0 - 0.02, 1.55, 0.28, "States budgeting", 11, color=FAINT, bold=True, align=PP_ALIGN.RIGHT)
nmax = max(negv.values())
src4 = ["budget", "aid", "other African finance", "other non-African finance"]
for i, (k, lbl, col) in enumerate(NEG):
    y = RY0 + 0.45 + i * 0.95
    sw = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(RX0), Inches(y + 0.06), Inches(0.2), Inches(0.2))
    sw.fill.solid(); sw.fill.fore_color.rgb = rgb(col); sw.line.fill.background(); sw.shadow.inherit = False
    env = k == "Environment"
    text(s, RX0 + 0.3, y, 3.5, 0.32, lbl, 16, color=ACCENT if env else INK, bold=True)
    text(s, 11.2, y, 1.55, 0.32, [(f"{bud_c[k]}", {"bold": True, "size": 16}), (f" of {len(bcy)}", {"color": FAINT})],
         13, align=PP_ALIGN.RIGHT)
    x = RX0 + 0.3
    for t in src4:
        v = st_[k][t]
        if v < 0.5: continue
        w = RW_ * v / nmax
        b_ = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.4), Inches(w), Inches(0.26))
        b_.fill.solid(); b_.fill.fore_color.rgb = rgb(SRC_COL[t]); b_.line.color.rgb = rgb(PAPER); b_.line.width = Pt(1)
        b_.shadow.inherit = False
        x += w
    text(s, x + 0.08, y + 0.38, 1.0, 0.3, f"{negv[k]:,.0f}", 13, color=INK, bold=True)
x = RX0 + 0.3; y = RY0 + 0.45 + 4 * 0.95 + 0.02                    # source key, only those present
for t in [t for t in src4 if any(st_[k][t] >= 0.5 for k, _, _ in NEG)]:
    sw = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.05), Inches(0.16), Inches(0.16))
    sw.fill.solid(); sw.fill.fore_color.rgb = rgb(SRC_COL[t]); sw.line.fill.background(); sw.shadow.inherit = False
    lb = NAMES[t].replace("National budgets", "Budgets")
    text(s, x + 0.22, y, 1.4, 0.26, lb, 10.5, color=INK2); x += 0.22 + 0.068 * len(lb) + 0.2
print("neglected:", {l: round(negv[k]) for k, l, _ in NEG}, f"{negp:.2%}", "| budgeting states", bud_c, "| squares", counts)

# Bill's running order (2026-11-24; sources before uses, v3 of 2026-11-25): the whole picture, then the rise and its reality check
ORDER = ["Corpus joins up", "Where the data comes from", "Where the money comes from", "Who the money comes from", "Where the money goes", "Who pays for what", "The foundations", "The rise of African finance", "But the rise", "Where the money lands", "What states budget for", "Digital budgets sit across government", "Which states budget most", "The sectors digital finance leaves behind"]
lst = prs.slides._sldIdLst
rank = [next((i for i, t in enumerate(ORDER) if sl.shapes[0].text_frame.text.startswith(t)), 99) for sl in prs.slides]
ids = list(lst)
for sid in ids: lst.remove(sid)
for _, sid in sorted(zip(rank, ids), key=lambda p_: p_[0]): lst.append(sid)
prs.save(OUT)
print("saved", OUT, "| x", round(mult, 2), "|", n, "topics")
for t in order: print(NAMES[t], [round(yt[(y, t)]) for y in YEARS])
for k in topics: print(TOPIC.get(k, k), round(sum(tt[k].values())), {NAMES[t]: round(100*tt[k][t]/sum(tt[k].values())) for t in src})
