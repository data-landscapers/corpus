#!/usr/bin/env python3
"""gallery_lib.py — a dataset's chart deck as a page of images.

`publish()` builds the deck with its `*-charts-pptx.py`, has PowerPoint export each slide as a PNG,
and writes the gallery page beside them. Used by `data-centres-slides.py` and `incident-slides.py`;
`finance-slides.py` predates it and keeps its own copy, so a change to the page is made in both.

The deck is not published. The images are undated and overwritten, each footer giving the day it was
drawn. Names come from what a chart shows (`slugs`: title prefix -> file name), and an unknown title
holds the build. Skipped when the inputs' digest is unchanged; held, not published, on a WARNING
from the deck script or when PowerPoint cannot start. Returns 1 only on a real failure.
"""
from __future__ import annotations
import hashlib, html, os, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_lib import copy  # noqa: E402
from chrome_lib import chrome, external_links, foot, ga, styles, title_head  # noqa: E402
from slides_lib import PNG_W, PNG_H, export  # noqa: E402

CORPUS = Path(__file__).resolve().parent.parent
SCRIPTS = CORPUS / "scripts"
SITE_BASE = "https://corpus.data-landscapers.io"
MAIN_SITE = "https://data-landscapers.io"


def digest(inputs: list[Path]) -> str:
    h = hashlib.sha256()
    for p in [*inputs, CORPUS / "site" / "maturity" / "data" / "africa.json", SCRIPTS / "slides_lib.py", Path(__file__)]:
        h.update(p.name.encode()); h.update(p.read_bytes() if p.exists() else b"")
    return h.hexdigest()[:16]


def old_digest(out: Path) -> str:
    page = out / "index.html"
    if not page.exists():
        return ""
    m = re.search(r'<meta name="source-digest" content="([0-9a-f]+)">', page.read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def charts(pptx: Path, slugs: list, title_slide: str | None) -> list[tuple[str, str, str]]:
    """(slug, title, subtitle) per slide, in deck order; raises on an unknown title."""
    from pptx import Presentation
    out = []
    for i, s in enumerate(Presentation(str(pptx)).slides, 1):
        texts = [sh.text_frame.text.strip() for sh in s.shapes if sh.has_text_frame]
        title = texts[0] if texts else ""
        if title_slide and title.startswith(title_slide):
            out.append(("", title, ""))
            continue
        slug = next((g for p, g in slugs if title.startswith(p)), None)
        if slug is None:
            raise LookupError(f"slide {i} '{title}' has no name in SLUGS")
        out.append((slug, title, texts[1] if len(texts) > 1 else ""))
    return out


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}: charts — Data Landscapers</title>
<meta name="description" content="{description}">
<meta name="source-digest" content="{digest}">
<link rel="canonical" href="{url}">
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

{nav}    <div class="byline">{n} charts &nbsp;·&nbsp; data to {day}</div>

    <div class="fs-intro">
{intro}
    </div>

    <div class="fs-bar">
      <a class="btn btn--sm" href="../">&larr; {title}</a>
    </div>

{figures}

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


def publish(*, label: str, path: str, title: str, description: str, intro: str, slugs: list,
            command: list[str], inputs: list[Path], title_slide: str | None = None, force: bool = False,
            sections: list | None = None, copies: dict | None = None) -> int:
    """`path` is the page's address under the site, `intro` its key in content/datasets.md, `command`
    the deck script and its arguments (`--out` is added), `inputs` what a redraw depends on.
    `sections`, [(anchor, heading, slugs)], parts one page under a jump bar and replaces `slugs`.
    `copies`, {slug: address under the site}, redraws an image at an address it used to have."""
    if sections:
        slugs = [p for _, _, ss in sections for p in ss]
    intro_html = copy("datasets", intro)                       # a missing key fails before PowerPoint opens
    out = CORPUS / "site" / path
    dg = digest(inputs)
    if not force and dg == old_digest(out):
        print(f"{label}: unchanged ({dg})")
        return 0
    with tempfile.TemporaryDirectory(prefix="charts-") as tmp:
        tmp = Path(tmp)
        pptx = tmp / "deck.pptx"
        run = subprocess.run([sys.executable, *command, "--out", str(pptx)], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", cwd=CORPUS,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if run.returncode != 0 or not pptx.exists():
            print(run.stdout[-2000:], run.stderr[-2000:], sep="\n")
            print(f"{label}: failed — {Path(command[0]).name} did not finish")
            return 1
        warns = [ln for ln in run.stdout.splitlines() if ln.startswith("WARNING")]
        for w in warns:
            print(w)
        if warns:
            print(f"{label}: held — {len(warns)} warning(s) above; the published charts stay as they were")
            return 0
        try:
            rows = charts(pptx, slugs, title_slide)
        except LookupError as e:
            print(f"{label}: held — {e}; add it to SLUGS")
            return 0
        pngs = tmp / "png"
        pngs.mkdir()
        try:
            export(pptx, [s for s, _, _ in rows], pngs)
        except Exception as e:                                 # pywintypes.com_error: PowerPoint did not start
            print(f"{label}: held — PowerPoint could not export the charts ({e}); the published charts stay as they were")
            return 0
        out.mkdir(parents=True, exist_ok=True)
        named = [r for r in rows if r[0]]
        keep = {f"{s}.png" for s, _, _ in named} | {"index.html"}
        for old in out.iterdir():                              # a chart dropped from the deck
            if old.is_file() and old.name not in keep:
                old.unlink()
        for s, _, _ in named:
            (out / f"{s}.png").write_bytes((pngs / f"{s}.png").read_bytes())
            if s in (copies or {}):
                (CORPUS / "site" / copies[s]).write_bytes((pngs / f"{s}.png").read_bytes())
    today, url = date.today(), f"{SITE_BASE}/{path}/"
    def grid(part):
        figs = "\n".join(FIGURE.format(slug=s, v=dg, w=PNG_W, h=PNG_H, title=html.escape(t), alt=html.escape(f"{t}. {sub}"))
                         for s, t, sub in part)
        return f'    <div class="fs-grid">\n{figs}\n    </div>'
    nav, figs = "", grid(named)
    if sections:
        sep = '\n    <span class="article-toc__sep" aria-hidden="true">&middot;</span>\n'
        nav = ('    <nav class="article-toc" aria-label="Charts by sector">\n'
               + sep.join(f'    <a href="#{i}">{html.escape(h)}</a>' for i, h, _ in sections) + "\n    </nav>\n\n")
        figs = "\n\n".join(f'    <h2 class="section-heading" id="{i}">{html.escape(h)}</h2>\n'
                           + grid([r for r in named if r[0] in {g for _, g in ss}]) for i, h, ss in sections)
    (out / "index.html").write_text(external_links(PAGE.format(
        digest=dg, url=url, main=MAIN_SITE, ga=ga(), title=html.escape(title), description=html.escape(description),
        styles=styles(3, "country.css", "maturity.css"), chrome=chrome("datasets", depth=3), foot=foot(depth=3),
        head=title_head(title, url), n=len(named), day=f"{today.day} {today:%B %Y}", intro=intro_html, figures=figs, nav=nav)),
        encoding="utf-8")
    print(f"{label}: built {len(named)} charts ({dg}) -> site/{path}/")
    return 0
