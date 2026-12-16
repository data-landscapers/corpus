#!/usr/bin/env python3
"""finance-slides.py — the all-finance deck as a page: `/finance/all/slides/`.

    python scripts/finance-slides.py [--force]

RENDER.md Step 6, straight after `finance.py`. Builds the deck with `finance-charts-pptx.py`,
has PowerPoint export each slide as a PNG, and writes the gallery page beside them:

    site/finance/all/slides/index.html                  the gallery
    site/finance/all/slides/{slug}.png                  one per chart slide, 1960 x 1103

**The deck itself is not published** *(Bill, 2026-12-16)*: readers make their own presentations
from the PNGs, and Bill asks for the `.pptx` when he wants it (`/finance-deck`).

**Undated on purpose, like the budget CSVs before launch** *(Bill, 2026-12-15)*. Readers reuse
these images; a link to one must keep working and show the latest data, so each file keeps its
name and is overwritten. Each slide's footer carries the day it was drawn, so a copy says how old
it is. Git holds the past versions; nothing here is a citable edition (design.md §9).

**Names come from what a slide shows, not its place** (`SLUGS`): the running order has moved
several times. A slide whose title matches no prefix holds the build until one is added.

**Skipped when nothing moved**: the inputs' digest is kept in the page's `<meta name="source-digest">`
and compared before anything is drawn. The inputs are the deck's own (its docstring) and both scripts.

**Held, not published, on a WARNING** that says a subtitle's fixed claim no longer holds: the old
slides stay and the line `FINANCE-SLIDES: held` names why; the run registers a housekeeping job
to fix the claim (RENDER.md). `left out, financier not placed` is the one warning that does not
hold: it drops rows, it falsifies nothing. Exit 0 either way; exit 1 only on a real failure.

Needs PowerPoint (COM, via pywin32). It attaches to a running PowerPoint without touching what
is open there, starts it itself when COM cannot (`powerpoint()`), and quits only an instance it
started. **PowerPoint failing to start is a hold, not a failure**: the published slides stay
and `FINANCE-SLIDES: held` says so.
"""
from __future__ import annotations
import argparse, hashlib, html, os, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_lib import copy  # noqa: E402
from chrome_lib import chrome, external_links, foot, ga, styles, title_head  # noqa: E402

CORPUS = Path(__file__).resolve().parent.parent
SCRIPTS = CORPUS / "scripts"
ALL = CORPUS / "site" / "finance" / "all"
OUT = ALL / "slides"
DECK = "all-finance-slides.pptx"
SITE_BASE = "https://corpus.data-landscapers.io"
MAIN_SITE = "https://data-landscapers.io"
PNG_W, PNG_H = 1960, 1103            # the size of the 2 December post's images

# Title prefix -> file name. The title slide has none: it is in the deck, not the gallery.
SLUGS = [("Corpus joins up", "joined-up-finance"),
         ("Where the data comes from", "where-the-data-comes-from"),
         ("Where the money comes from", "where-the-money-comes-from"),
         ("Who the money comes from", "who-the-money-comes-from"),
         ("Where the money goes", "where-the-money-goes"),
         ("Who pays for what", "who-pays-for-what"),
         ("The foundations", "foundations"),
         ("The rise of African finance", "rise-of-african-finance"),
         ("But the rise", "rise-rests-on-few-deals"),
         ("Where the money lands", "where-the-money-lands"),
         ("Which states budget most", "states-that-budget-most"),
         ("What states budget for", "what-states-budget-for"),
         ("Digital budgets sit across government", "budgets-across-government"),
         ("The sectors digital finance leaves behind", "sectors-left-behind")]
TITLE_SLIDE = "Financing Digital Transformation"
HARMLESS = "WARNING: left out, financier not placed"


def source() -> Path:
    """The all-finance CSV `finance.py` has just written: undated until `BUDGETS_DATED`,
    then the newest edition (still in the tree: Step 6b moves editions to R2 after this)."""
    undated = ALL / "all-finance.csv"
    if undated.exists():
        return undated
    dated = sorted(ALL.glob("all-finance-20*.csv"))
    if not dated:
        raise SystemExit("finance-slides: no all-finance CSV in site/finance/all/")
    return dated[-1]


def digest(src: Path) -> str:
    h = hashlib.sha256()
    for p in (src, CORPUS / "lookups" / "country-reference.csv", CORPUS / "lookups" / "taxonomy.csv",
              CORPUS / "site" / "maturity" / "data" / "africa.json",
              SCRIPTS / "finance-charts-pptx.py", Path(__file__)):
        h.update(p.name.encode()); h.update(p.read_bytes() if p.exists() else b"")
    return h.hexdigest()[:16]


def old_digest() -> str:
    page = OUT / "index.html"
    if not page.exists():
        return ""
    m = re.search(r'<meta name="source-digest" content="([0-9a-f]+)">', page.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def slides(pptx: Path) -> list[tuple[str, str, str]]:
    """(slug, title, subtitle) per chart slide, in deck order; raises on an unknown title."""
    from pptx import Presentation
    out = []
    for i, s in enumerate(Presentation(str(pptx)).slides, 1):
        texts = [sh.text_frame.text.strip() for sh in s.shapes if sh.has_text_frame]
        title = texts[0] if texts else ""
        if title.startswith(TITLE_SLIDE):
            out.append(("", title, ""))
            continue
        slug = next((g for p, g in SLUGS if title.startswith(p)), None)
        if slug is None:
            raise LookupError(f"slide {i} '{title}' has no name in SLUGS")
        out.append((slug, title, texts[1] if len(texts) > 1 else ""))
    return out


def powerpoint():
    """The PowerPoint application object. COM's own launch failed with *Server execution failed*
    on 2026-12-16 where PowerPoint opened by hand worked, so on that failure PowerPoint is started
    as a click would start it, minimised, and COM attaches to it; it is quit after the export like
    any instance this script started."""
    import time, winreg, win32com.client
    try:
        return win32com.client.Dispatch("PowerPoint.Application")
    except Exception:
        pass
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\powerpnt.exe") as k:
        exe = winreg.QueryValue(k, None)
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 7                                 # SW_SHOWMINNOACTIVE: no focus taken
    subprocess.Popen([exe], startupinfo=si)
    for _ in range(30):
        time.sleep(2)
        try:
            app = win32com.client.Dispatch("PowerPoint.Application")
            app.Presentations.Count                    # a half-started instance fails here
            return app
        except Exception:
            continue
    raise RuntimeError("PowerPoint started but COM could not attach within a minute")


def export(pptx: Path, names: list[str], into: Path) -> None:
    """PowerPoint draws each slide named in `names` (blank: skip) to `into/{name}.png`."""
    import pythoncom
    pythoncom.CoInitialize()
    app = powerpoint()
    had = app.Presentations.Count                      # Bill's own, if PowerPoint is running
    pres = app.Presentations.Open(str(pptx), True, False, False)   # read-only, untitled, no window
    try:
        for i, name in enumerate(names, 1):
            if name:
                pres.Slides(i).Export(str(into / f"{name}.png"), "PNG", PNG_W, PNG_H)
    finally:
        pres.Close()
        if had == 0 and app.Presentations.Count == 0:
            app.Quit()


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>All finance: slides — Data Landscapers</title>
<meta name="description" content="Charts of all digital finance in Africa, from the Data Landscapers all finance table, redrawn whenever the data changes.">
<meta name="source-digest" content="{digest}">
<link rel="canonical" href="{base}/finance/all/slides/">
{styles}
<link rel="icon" href="{main}/assets/favicon.svg" type="image/svg+xml">
{ga}
<style>
  .fs-intro {{ max-width: 46rem; }}
  .fs-bar {{ display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; margin: 1rem 0 1.5rem; }}
  .fs-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(22rem, 1fr)); gap: 1.5rem; }}
  .fs-grid figure {{ margin: 0; }}
  .fs-grid img {{ display: block; width: 100%; height: auto; border: 1px solid var(--rule, #d8d5cc); }}
  .fs-grid figcaption {{ display: flex; justify-content: space-between; gap: 1rem; margin-top: .4rem; font-size: .9rem; }}
  .fs-grid figcaption a.dl {{ white-space: nowrap; font-family: var(--mono); font-size: .8rem; }}
</style>
</head>
<body class="mat-movement-page">
<div class="site-wrap">

{chrome}

  <main id="main">
  <div class="mat-move-wrap">

{head}

    <nav class="article-toc" aria-label="Finance views">
    <a href="../../">Non-state finance</a>
    <span class="article-toc__sep" aria-hidden="true">&middot;</span>
    <a href="../../budgets/">Budgets</a>
    <span class="article-toc__sep" aria-hidden="true">&middot;</span>
    <a href="../">All finance</a>
    </nav>

    <div class="byline">Slides &nbsp;·&nbsp; {n} charts &nbsp;·&nbsp; data to {day}</div>

    <div class="fs-intro">
{intro}
    </div>

    <div class="fs-bar">
      <a class="btn btn--sm" href="../">&larr; All finance</a>
    </div>

    <div class="fs-grid">
{figures}
    </div>

  </div>
  </main>

{foot}

</div>
</body>
</html>
"""

FIGURE = """      <figure id="{slug}">
        <a href="{slug}.png"><img src="{slug}.png?v={v}" width="{w}" height="{h}" loading="lazy" alt="{alt}"></a>
        <figcaption><span>{title}</span><a class="dl" href="{slug}.png" download>&darr; PNG</a></figcaption>
      </figure>"""


def page(rows: list[tuple[str, str, str]], dg: str) -> str:
    today = date.today()
    figs = "\n".join(FIGURE.format(slug=s, v=dg, w=PNG_W, h=PNG_H, title=html.escape(t),
                                   alt=html.escape(f"{t}. {sub}"))
                     for s, t, sub in rows if s)
    return external_links(PAGE.format(
        digest=dg, base=SITE_BASE, main=MAIN_SITE, ga=ga(),
        styles=styles(3, "country.css", "maturity.css"),
        chrome=chrome("finance", depth=3), foot=foot(depth=3),
        head=title_head("Finance", f"{SITE_BASE}/finance/all/slides/"),
        n=sum(1 for s, _, _ in rows if s), day=f"{today.day} {today:%B %Y}",
        intro=copy("datasets", "finance-slides-intro"), figures=figs))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="rebuild even if the inputs have not moved")
    a = ap.parse_args()
    copy("datasets", "finance-slides-intro")                 # a missing key fails before PowerPoint opens
    src = source()
    dg = digest(src)
    if not a.force and dg == old_digest():
        print(f"FINANCE-SLIDES: unchanged ({dg})")
        return 0
    with tempfile.TemporaryDirectory(prefix="finance-slides-") as tmp:
        tmp = Path(tmp)
        pptx = tmp / DECK
        run = subprocess.run([sys.executable, str(SCRIPTS / "finance-charts-pptx.py"), "--src", str(src),
                              "--out", str(pptx)], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", cwd=CORPUS,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if run.returncode != 0 or not pptx.exists():
            print(run.stdout[-2000:], run.stderr[-2000:], sep="\n")
            print("FINANCE-SLIDES: failed — finance-charts-pptx.py did not finish")
            return 1
        warns = [ln for ln in run.stdout.splitlines() if ln.startswith("WARNING")]
        for w in warns:
            print(w)
        holding = [w for w in warns if not w.startswith(HARMLESS)]
        if holding:
            print(f"FINANCE-SLIDES: held — {len(holding)} warning(s) above; the published slides stay as they were")
            return 0
        try:
            rows = slides(pptx)
        except LookupError as e:
            print(f"FINANCE-SLIDES: held — {e}; add it to SLUGS in finance-slides.py")
            return 0
        pngs = tmp / "png"
        pngs.mkdir()
        try:
            export(pptx, [s for s, _, _ in rows], pngs)
        except Exception as e:                                 # pywintypes.com_error: PowerPoint did not start
            print(f"FINANCE-SLIDES: held — PowerPoint could not export the slides ({e}); "
                  "the published slides stay as they were")
            return 0
        OUT.mkdir(parents=True, exist_ok=True)
        keep = {f"{s}.png" for s, _, _ in rows if s} | {"index.html"}   # the deck is not published
        for old in OUT.iterdir():                                  # a slide dropped from the deck
            if old.is_file() and old.name not in keep:
                old.unlink()
        for s, _, _ in rows:
            if s:
                (OUT / f"{s}.png").write_bytes((pngs / f"{s}.png").read_bytes())
    (OUT / "index.html").write_text(page(rows, dg), encoding="utf-8")
    print(f"FINANCE-SLIDES: built {sum(1 for s, _, _ in rows if s)} slides from {src.name} ({dg}) "
          f"-> site/finance/all/slides/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
