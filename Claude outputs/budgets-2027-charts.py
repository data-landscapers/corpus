"""Charts for the 'African budgets for 2027' post on data-landscapers.io (first drawn 2026-12-17).

    python "Claude outputs/budgets-2027-charts.py" --out DIR [--date 2026-12-17]

Three PNGs, from budgets/budgets-all-countries.csv and corpus-logs/fy2027-discovery.csv, and the
figures the post quotes on stdout. COMPARABLE is the rule the post states: at least 80% of the 2026
line count, where 2026 itself is at least half of 2025. 2026 is the figure first budgeted
(appropriated, else proposed, else revised) and 2027 the proposal, so MDG, MRT and SYC differ a
little from `budget_usd`, which takes the latest stage. Both years convert at the 2026 rate.
"""
import argparse, collections, csv, datetime, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--date", default=str(datetime.date.today()))
a = ap.parse_args()
D = datetime.date.fromisoformat(a.date)
AS_AT = f"{D.day} {D:%B %Y}"
INK, INK2, FAINT, RULE, PAPER = "#1A1A18", "#4A4A44", "#75756C", "#D8D5CC", "#FAF8F4"
RED, BLUE, GOLD, NONE = "#C84B2F", "#1A63A8", "#D9A23A", "#DDDAD1"
plt.rcParams["font.family"] = "Calibri"


def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


rows = load("budgets/budgets-all-countries.csv")
disc = load("corpus-logs/fy2027-discovery.csv")
NAME = {r["ISO-3 Code"]: r["Country Name"] for r in load("lookups/country-reference.csv")}
NAME.update(COD="DR Congo", CAF="Central African Rep.", COG="Congo", CIV="Côte d'Ivoire", GMB="Gambia",
            STP="São Tomé & Príncipe", CPV="Cabo Verde")
num = lambda s: float(s) if s else 0.0
share = lambda r: 1 if r["scope_confidence"] == "whole" else 0.5
LATEST = ("audited", "actual", "released", "revised", "appropriated", "proposed")
FX = {}
for r in rows:
    if r["report_year"] == "2026" and num(r["budget_usd"]) > 1e5:
        FX.setdefault(r["currency"], num(next(r[s] for s in LATEST if r[s])) * share(r) / num(r["budget_usd"]))


def usd(r):
    """US$ million, at the 2026 rate, half for a line only partly digital."""
    order = ("proposed",) if r["report_year"] == "2027" else ("appropriated", "proposed", "revised")
    return num(next((r[s] for s in order if r[s]), "")) / FX[r["currency"]] * share(r) / 1e6


n = collections.Counter((r["country"], r["report_year"]) for r in rows)
start = {r["country"]: r["fy_start"][5:7] for r in rows}
CAL = sorted(c for c in start if start[c] == "01")
HAVE = [c for c in CAL if n[c, "2027"]]
COMP = [c for c in HAVE if n[c, "2027"] >= .8 * n[c, "2026"] and n[c, "2026"] >= .5 * n[c, "2025"]]
st = {r["iso3"]: r["status"] for r in disc}
assert {c for c in CAL if st[c] == "published"} == set(HAVE), "register and table disagree"
tot = {c: [sum(usd(r) for r in rows if r["country"] == c and r["report_year"] == y) for y in ("2026", "2027")] for c in COMP}
print("tracked", len(start), {m: sorted(c for c in start if start[c] == m) for m in ("04", "07")})
print("calendar", len(CAL), "| with digital lines", len(HAVE), "| comparable", len(COMP), COMP)
print("nothing online", [c for c in CAL if st[c] == "tabled"], "| not tabled", [c for c in CAL if st[c] == "not tabled"])
for c in HAVE:
    if c not in COMP: print("  partial", c, [n[c, y] for y in ("2025", "2026", "2027")])
for c in COMP: print("  ", c, [round(v, 1) for v in tot[c]], f"{100 * (tot[c][1] / tot[c][0] - 1):+.0f}%")
s = [sum(tot[c][i] for c in COMP) for i in (0, 1)]; z = [s[i] - tot["ZMB"][i] for i in (0, 1)]
print("all", s, f"{100*(s[1]/s[0]-1):+.1f}%", "less ZMB", z, f"{100*(z[1]/z[0]-1):+.1f}%")


def frame(title, sub, note):
    f = plt.figure(figsize=(13.333, 7.5), dpi=150, facecolor=PAPER)
    f.text(.045, .945, title, size=31, weight="bold", color=INK, va="top")
    f.text(.045, .862, sub, size=16, color=INK2, va="top", linespacing=1.3)
    f.add_artist(plt.Line2D([.045, .955], [.115, .115], color=RULE, lw=1))
    f.text(.045, .103, note, size=11, color=FAINT, va="top", linespacing=1.3)
    f.text(.045, .03, f"Source: Data Landscapers, National budgets table, {AS_AT}", size=11, weight="bold", color=INK)
    f.text(.955, .03, "corpus.data-landscapers.io", size=11, color=FAINT, ha="right")
    return f


def save(f, name):
    f.savefig(os.path.join(a.out, f"budgets-2027-{name}-{a.date}.png"), facecolor=PAPER); plt.close(f)


# 1. When the fiscal year starts
COL = {"01": RED, "04": BLUE, "07": GOLD}
f = frame("When Africa's budget years begin",
          f"{len(CAL)} of the {len(start)} countries we track budget by the calendar year. The rest start in April or July.",
          "Ethiopia's year starts on 8 July. Grey: Eritrea and Sudan, for which we hold no budget documents, and Western Sahara. "
          "Circles mark small island states.\nBoundaries imply no view on any territory's status.")
ax = f.add_axes([.03, .13, .47, .67]); ax.set_aspect(1.02); ax.axis("off")
geo = json.load(open(os.path.join(ROOT, "lookups/africa.geojson"), encoding="utf-8"))
for ft in geo["features"]:
    c, g = ft["properties"]["iso3"], ft["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    col = COL.get(start.get(c), NONE)
    for p in polys: ax.add_patch(Polygon(p[0], closed=True, fc=col, ec=PAPER, lw=.8))
    if c in ("SYC", "MUS", "COM", "STP", "CPV"):
        big = max((p[0] for p in polys), key=len)
        ax.plot(sum(q[0] for q in big) / len(big), sum(q[1] for q in big) / len(big), "o", ms=9, color=col, mec=PAPER, mew=1)
ax.set_xlim(-26, 60); ax.set_ylim(-36, 38.5)
y = .80
for m, lab, w in (("01", "1 January", 3), ("04", "1 April", 3), ("07", "July", 3)):
    cs = sorted((NAME[c] for c in start if start[c] == m))
    f.add_artist(Rectangle((.53, y - .030), .012, .026, fc=COL[m], transform=f.transFigure))
    f.text(.552, y - .001, f"{lab}: {len(cs)} countries", size=17, weight="bold", color=INK, va="top")
    per = -(-len(cs) // w)
    for i, name in enumerate(cs):
        f.text(.552 + .14 * (i // per), y - .046 - .0255 * (i % per), name, size=12.5, color=INK2, va="top")
    y -= .046 + .0255 * per + .022
save(f, "fiscal-years")

# 2. 2026 against 2027
P26, P27 = "#D9A23A", "#7A4E0C"
order = sorted(COMP, key=lambda c: -tot[c][1])
f = frame("Digital budgets, 2026 and 2027",
          "Zambia's more than doubles. Angola's falls by a fifth. Take Zambia out and the other eleven together barely move.",
          "US$ millions: 2026 as first budgeted, 2027 as proposed, both at 2026 exchange rates and not adjusted for inflation. Lines only partly digital count at half.\n"
          "* Cameroon and Congo print programme totals only, so their figures are rougher.")
ax = f.add_axes([.15, .135, .68, .60]); ax.set_facecolor(PAPER)
for i, c in enumerate(order):
    for v, dy, col in ((tot[c][0], -.2, P26), (tot[c][1], .2, P27)):
        ax.barh(i + dy, v, .36, color=col)
        ax.text(v + 2.5, i + dy, f"{v:.0f}" if v >= 20 else f"{v:.1f}", va="center", size=11, color=INK2)
    ax.text(-4, i, NAME[c] + ("*" if c in ("CMR", "COG") else ""), ha="right", va="center", size=14, color=INK)
    ch = 100 * (tot[c][1] / tot[c][0] - 1)
    ax.text(365, i, f"{ch:+.0f}%".replace("-", "−"), ha="right", va="center", size=14, color=INK, weight="bold" if abs(ch) >= 50 else "normal")
ax.text(365, -.95, "Change", ha="right", va="center", size=13, weight="bold", color=FAINT)
ax.set_xlim(0, 340); ax.set_ylim(len(order) - .5, -.6); ax.axis("off")
for x, col, lab in ((.15, P26, "2026"), (.215, P27, "2027 (proposed)")):
    f.add_artist(Rectangle((x, .754), .012, .022, fc=col, transform=f.transFigure))
    f.text(x + .017, .765, lab, size=13, color=INK2, va="center")
save(f, "comparison")


# 3. Notable changes: named lines, each the sum of the rows its test matches
def pick(c, y, *keys, head=""):
    m = [r for r in rows if r["country"] == c and r["report_year"] == y and r["admin_head"].startswith(head)
         and (not keys or any(k.lower() in r["line_name"].lower() for k in keys))]
    return sum(usd(r) for r in m)


I = [("Zambia", "Customs system maintenance (Asycuda)", pick("ZMB", "2026", "asycuda"), pick("ZMB", "2027", "asycuda")),
     ("DR Congo", "Population identification operations", *(pick("COD", y, "Opérations d'identification de la population") for y in ("2026", "2027"))),
     ("Zambia", "Digital ID and public services", pick("ZMB", "2026", "INRIS", "Development and Implementation of the Gove"), pick("ZMB", "2027", "Digitilisation of Public Services")),
     ("Zambia", "Health data systems", pick("ZMB", "2026", "Primary Health Services - Data Management Systems"), pick("ZMB", "2027", "Primary Health Services - Data Management Systems")),
     ("Zambia", "Cyber Security Agency", pick("ZMB", "2026", "Zambia Cyber Security Agency"), pick("ZMB", "2027", head="22 ")),
     ("Angola", "Defence communications system", *(pick("AGO", y, "Sistema De Comunicações Da Mga") for y in ("2026", "2027"))),
     ("Angola", "Earth observation", *(pick("AGO", y, "Sistema De Observação Da Terra") for y in ("2026", "2027"))),
     ("DR Congo", "Cyber defence council security spending", *(pick("COD", y, "Dépenses sécuritaires") for y in ("2026", "2027"))),
     ("Angola", "National broadband network", *(pick("AGO", y, "Rede Nacional De Banda Larga") for y in ("2026", "2027"))),
     ("Angola", "Main data centre and national cloud", *(pick("AGO", y, "Centro De Dados Principal") for y in ("2026", "2027")))]
I.sort(key=lambda t: t[2] - t[3])
for t in I: print("  ", t[0], t[1], round(t[2], 1), "->", round(t[3], 1), f"{t[3]-t[2]:+.1f}")
f = frame("What is behind the changes",
          "More for customs, identity and health systems in Zambia, and for identity in DR Congo.\nCuts to data centres, broadband and Earth observation in Angola.",
          "US$ millions, change from 2026 as first budgeted to 2027 as proposed, at 2026 exchange rates. Zambia's digital ID line replaces separate 2026 lines for the\n"
          "identity system and government e-payments. Its Cyber Security Agency was a Cabinet Office grant in 2026. A selection: Cameroon and Congo, which print programme totals only, are left out.")
ax = f.add_axes([.42, .135, .40, .60]); ax.set_facecolor(PAPER)
for i, (c, lab, v0, v1) in enumerate(I):
    d = v1 - v0
    ax.barh(i, d, .58, color=BLUE if d > 0 else RED)
    ax.text(d + (1 if d > 0 else -1), i, f"{d:+.0f}".replace("-", "−"), va="center", ha="left" if d > 0 else "right", size=13, weight="bold", color=INK)
    ax.text(-.94, i, c, transform=ax.get_yaxis_transform(), size=14, weight="bold", color=INK, va="center")
    ax.text(-.72, i, lab, transform=ax.get_yaxis_transform(), size=14, color=INK2, va="center")
    ax.text(1.17, i, "new" if v0 == 0 else f"{v0:.1f}", transform=ax.get_yaxis_transform(), size=13, color=INK2, va="center", ha="right")
    ax.text(1.30, i, f"{v1:.1f}", transform=ax.get_yaxis_transform(), size=13, color=INK2, va="center", ha="right")
for x, t in ((1.17, "2026"), (1.30, "2027")):
    ax.text(x, -.95, t, transform=ax.get_yaxis_transform(), size=13, weight="bold", color=FAINT, va="center", ha="right")
ax.axvline(0, color=FAINT, lw=1); ax.set_xlim(-32, 50); ax.set_ylim(len(I) - .5, -.6); ax.axis("off")
save(f, "changes")
