#!/usr/bin/env python3
"""data-centres-slides.py — the data-centres deck as a page: `/datasets/data-centres/slides/`.

    python scripts/data-centres-slides.py [--force]

RENDER.md Step 6, straight after `datasets.py` (whose change log the deck reads). Builds the deck
with `data-centres-charts-pptx.py`, has PowerPoint export each slide as a PNG, and writes the
gallery page beside them:

    site/datasets/data-centres/slides/index.html        the gallery
    site/datasets/data-centres/slides/{slug}.png        one per chart slide, 1960 x 1103

The twin of `finance-slides.py`, and every rule there holds here: the deck is not published; the
images are undated and overwritten, each footer giving the day it was drawn; names come from what
a slide shows (`SLUGS`), and an unknown title holds the build; skipped when the inputs' digest is
unchanged; held, not published, on a WARNING that a subtitle's fixed claim no longer holds, or when
PowerPoint cannot start. `DC-SLIDES: held` is a housekeeping job (RENDER.md). Exit 1 only on a real
failure.
"""
from __future__ import annotations
import argparse, hashlib, html, os, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_lib import copy  # noqa: E402
from chrome_lib import chrome, external_links, foot, ga, styles, title_head  # noqa: E402
from slides_lib import PNG_W, PNG_H, export  # noqa: E402

CORPUS = Path(__file__).resolve().parent.parent
SCRIPTS = CORPUS / "scripts"
SRC = CORPUS / "outputs" / "datasets" / "data-centres" / "data-centres.csv"
DC = CORPUS / "site" / "datasets" / "data-centres"
CHANGES = DC / "data-centres-changes.csv"
OUT = DC / "slides"
DECK = "data-centres-slides.pptx"
SITE_BASE = "https://corpus.data-landscapers.io"
MAIN_SITE = "https://data-landscapers.io"

# Title prefix -> file name. The title slide has none: it is in the deck, not the gallery.
SLUGS = [("Corpus tracks", "tracked-daily"),
         ("Where the data centres are", "where-the-data-centres-are"),
         ("When Africa’s data centres opened", "when-they-opened"),
         ("The pipeline", "pipeline-by-country"),
         ("Capacity", "capacity"),
         ("Who controls the capacity", "who-controls-capacity"),
         ("Who controls", "who-controls"),
         ("The hyperscalers", "hyperscalers"),
         ("Chinese involvement", "chinese-involvement"),
         ("Can a backup stay at home", "backup-at-home"),
         ("Localise to the region", "backup-in-the-region")]
TITLE_SLIDE = "Africa’s Data Centres"


def digest() -> str:
    h = hashlib.sha256()
    for p in (SRC, CHANGES, CORPUS / "site" / "maturity" / "data" / "africa.json",
              SCRIPTS / "data-centres-charts-pptx.py", SCRIPTS / "slides_lib.py", Path(__file__)):
        h.update(p.name.encode()); h.update(p.read_bytes() if p.exists() else b"")
    return h.hexdigest()[:16]


def old_digest() -> str:
    page = OUT / "index.html"
    if not page.exists():
        return ""
    m = re.search(r'<meta name="source-digest" content="([0-9a-f]+)">', page.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def slides(pptx: Path) -> list[tuple[str, str, str]]:
    """(slug, title, subtitle) per slide, in deck order; raises on an unknown title."""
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


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Data centres: slides — Data Landscapers</title>
<meta name="description" content="Charts of Africa's data centres, from the Data Landscapers data centres table, redrawn whenever the data changes.">
<meta name="source-digest" content="{digest}">
<link rel="canonical" href="{base}/datasets/data-centres/slides/">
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

    <div class="byline">Slides &nbsp;·&nbsp; {n} charts &nbsp;·&nbsp; data to {day}</div>

    <div class="fs-intro">
{intro}
    </div>

    <div class="fs-bar">
      <a class="btn btn--sm" href="../">&larr; Data centres</a>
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
        chrome=chrome("datasets", depth=3), foot=foot(depth=3),
        head=title_head("Data centres", f"{SITE_BASE}/datasets/data-centres/slides/"),
        n=sum(1 for s, _, _ in rows if s), day=f"{today.day} {today:%B %Y}",
        intro=copy("datasets", "data-centres-slides-intro"), figures=figs))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="rebuild even if the inputs have not moved")
    a = ap.parse_args()
    copy("datasets", "data-centres-slides-intro")          # a missing key fails before PowerPoint opens
    dg = digest()
    if not a.force and dg == old_digest():
        print(f"DC-SLIDES: unchanged ({dg})")
        return 0
    with tempfile.TemporaryDirectory(prefix="dc-slides-") as tmp:
        tmp = Path(tmp)
        pptx = tmp / DECK
        run = subprocess.run([sys.executable, str(SCRIPTS / "data-centres-charts-pptx.py"), "--src", str(SRC),
                              "--changes", str(CHANGES), "--out", str(pptx)], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", cwd=CORPUS,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if run.returncode != 0 or not pptx.exists():
            print(run.stdout[-2000:], run.stderr[-2000:], sep="\n")
            print("DC-SLIDES: failed — data-centres-charts-pptx.py did not finish")
            return 1
        warns = [ln for ln in run.stdout.splitlines() if ln.startswith("WARNING")]
        for w in warns:
            print(w)
        if warns:
            print(f"DC-SLIDES: held — {len(warns)} warning(s) above; the published slides stay as they were")
            return 0
        try:
            rows = slides(pptx)
        except LookupError as e:
            print(f"DC-SLIDES: held — {e}; add it to SLUGS in data-centres-slides.py")
            return 0
        pngs = tmp / "png"
        pngs.mkdir()
        try:
            export(pptx, [s for s, _, _ in rows], pngs)
        except Exception as e:                                 # pywintypes.com_error: PowerPoint did not start
            print(f"DC-SLIDES: held — PowerPoint could not export the slides ({e}); "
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
    print(f"DC-SLIDES: built {sum(1 for s, _, _ in rows if s)} slides ({dg}) -> site/datasets/data-centres/slides/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
