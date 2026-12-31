#!/usr/bin/env python3
"""chrome_lib.py — the site header, the Corpus nav and the footer. One copy.

    from chrome_lib import chrome, foot
    CHROME = chrome("finance", depth=1)     # site/finance/index.html
    FOOT   = foot(depth=1)

`depth` is how many directories the page sits below `site/`, and decides the
relative path to `assets/`: the home page is 0, `site/finance/index.html` is 1,
`site/countries/ZAF/finance.html` is 2. Everything else on the page is a
site-absolute URL and does not care.

**Why this exists.** The same header was written out five times — in `home.py`,
`country.py`, `topic-page.py`, `catalogue.py` and `finance.py` — differing only in
that path and in which nav item carries `class="active"`. On 2026-08-19 Bill
noticed the Data Landscapers header was missing from the Finance page and present
everywhere else: `finance.py` had been given a cut-down chrome when it was a shell
(a bare logo image and a single nav link), and when the page stopped being a shell
nobody went back for it. That is the failure mode of five copies, and it will
happen again on the next one — a copy nothing compares against does not announce
that it has fallen behind.

The nav is the site's own structure and belongs in code rather than in
`content/`: it is not prose, it does not want an editor, and a wrong link here is
a 404 rather than a sentence that reads badly.
"""
from __future__ import annotations

import hashlib
import html
import re
import urllib.parse
from datetime import date
from pathlib import Path

SITE_BASE = "https://corpus.data-landscapers.io"
MAIN_SITE = "https://data-landscapers.io"

# label -> href, in the order they appear. Countries & Regions and Topics are
# sections of the home page; Finance, Catalogue and Methodology are pages of their own
# (Bill, 2026-08-19 — before that the last three were home-page anchors too).
NAV = [
    # Bulletin leads and Maturity, the map, follows it since 2026-10-17 (Bill).
    # Progress returned after Maturity on 2026-10-20 and left for good on 2026-11-29
    # (R164): each maturity page now says what changed in the last twelve months.
    ("Bulletin", f"{SITE_BASE}/bulletin/"),
    ("Maturity", f"{SITE_BASE}/maturity/"),
    # A page of its own since 2026-08-24 (Bill), so the nav points at it rather
    # than at the home page's anchor. `/countries/` used to hold the 54
    # per-country folders and no index, which is why it was one of the three
    # dead links this file's own note warned a private copy would accumulate.
    #
    # **Renamed from "Countries" on 2026-09-02** (Bill): the region matrix moved
    # to the bottom of this same page rather than getting an address of its own,
    # so the label now names both halves of what `/countries/` holds. The URL is
    # unchanged — `active` matching below keys on the "countries" prefix rather
    # than the full label so every existing caller still lights this item up.
    # Back to "Countries" on 2026-11-25 (Bill), at the Who's Who launch: eight items
    # want the room, and the page title still names both halves.
    ("Countries", f"{SITE_BASE}/countries/"),
    # A page of its own since 2026-08-24 (Bill), the same move the countries
    # matrix made that morning: `/topics/` held the 48 topic and category
    # folders and no index, so the one URL a reader would guess 404'd while
    # every page beneath it resolved.
    ("Topics", f"{SITE_BASE}/topics/"),
    # Finance left the bar for Datasets on 2026-09-22 and took its place back on 2026-10-22
    # (Bill); Datasets is reached from the three-bar menu and the home page.
    ("Finance", f"{SITE_BASE}/finance/"),
    # Launched 2026-11-25 (Bill); live unlinked and `noindex` from 2026-11-20.
    # Back in the bar on 2026-12-03 (Bill), opening on Data centres.
    ("Datasets", f"{SITE_BASE}/datasets/data-centres/"),
    # Launched 2026-11-25.
    ("Who's Who", f"{SITE_BASE}/whos-who/"),
    ("Catalogue", f"{SITE_BASE}/catalogue/"),
    # Renamed from "Method" at /method/ on 2026-08-27 (Bill); /method/ keeps a
    # redirect stub because it sat in every published page's baked chrome.
    ("Methodology", f"{SITE_BASE}/methodology/"),
]

# The key a page passes as `active`, matched case-insensitively against the
# *start* of the label rather than the whole of it — "countries" against
# "Countries & Regions" — so a caller naming a nav item's old one-word label
# still lights it up after a rename. A page that is not in the nav at all — a
# country page, a topic page — passes whichever section it belongs under, or
# None.
# label -> path on the main site. Pairs rather than bare slugs since 2026-08-27:
# the Lab merged into Writing upstream (nav item removed here the same day), and
# Writing's label became "Work in progress" while its path stayed /writing/ —
# so label and path can no longer be derived from one another.
_MAIN_NAV = [
    ("Work in progress", "writing"),
    ("Portfolio", "portfolio"),
    ("About", "about"),
    # Contact and Search left the main site's nav on 2026-09-11 (Bill); both paths
    # keep a redirect stub upstream because pages rendered before then still link them.
]


# The Google Analytics 4 measurement ID — the same property as the main site
# (`_config.yml` → `google_analytics`), so both sites report into one stream
# and the hostname dimension separates them. Change it there and here together.
GA_ID = "G-BF3X4N6YML"


def ga(ga_id: str = GA_ID) -> str:
    """The GA4 tag, ready to drop into a page's <head>.

    The same snippet the main site carries in `_includes/google-analytics.html`,
    minus the Jekyll templating. It lives here for the reason everything in this
    file does: eight head templates would otherwise each carry a copy, and the
    ninth would be written without one. Templates take it as a `{ga}` field —
    never paste it inline, because the JS braces collide with `str.format`."""
    return f"""<script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{ga_id}');
</script>"""


# The three-bar menu at the right of the header (Bill, 2026-09-28). `site-menu.yml` is a
# byte-for-byte copy of data-landscapers `_data/site_menu.yml`, which is canonical;
# `SITE-MENU-FROM` names the commit and `lint-shared-assets.py` reports drift. The markup
# below must stay the same shape as that repo's `_includes/site-menu.html`.
SITE_MENU = Path(__file__).resolve().parent / "site-menu.yml"


def site_menu() -> str:
    """The header's three-bar menu: a <details>, so it opens without script. The script only
    closes it on a click outside or on Escape."""
    import yaml
    items = yaml.safe_load(SITE_MENU.read_text(encoding="utf-8"))

    def tree(xs, pad):
        out = [f"{pad}<ul>"]
        for x in xs:
            link = f'<a href="{html.escape(x["url"])}">{html.escape(x["label"])}</a>'
            if x.get("children"):
                out += [f"{pad}  <li>{link}", tree(x["children"], pad + "    "), f"{pad}  </li>"]
            else:
                out.append(f"{pad}  <li>{link}</li>")
        out.append(f"{pad}</ul>")
        return "\n".join(out)

    return f"""      <details class="site-menu" id="site-menu">
        <summary aria-label="Menu"><span></span><span></span><span></span></summary>
        <nav class="site-menu__panel" aria-label="Site menu">
{tree(items, "          ")}
        </nav>
      </details>
      <script>
        (function () {{
          var m = document.getElementById('site-menu');
          document.addEventListener('click', function (e) {{ if (m.open && !m.contains(e.target)) {{ m.open = false; }} }});
          document.addEventListener('keydown', function (e) {{ if (e.key === 'Escape' && m.open) {{ m.open = false; m.querySelector('summary').focus(); }} }});
        }})();
      </script>"""


def assets(depth: int) -> str:
    return "../" * depth + "assets"


# The served asset tree, for reading the bytes a `?v=` is taken over. `styles()`
# and `script()` are handed a *relative* href and cannot find the file from it,
# so the one absolute path lives here rather than in each builder.
ASSETS_DIR = Path(__file__).resolve().parents[1] / "site" / "assets"


def asset_version(path) -> str:
    """A short digest of an asset's bytes, for a `?v=` on the URL referencing it.

    **A stylesheet or script at a fixed URL is cached by the reader's browser, and
    a corrected one at the same URL is not fetched.** That is not a theory, and it
    has now cost twice. On 2026-08-22 the bulletin's filter shipped with a fault,
    was fixed, was deployed, and went on failing for Bill because
    `bulletin-filter.js` was the same URL it had been ten minutes earlier. On
    2026-09-07 the catalogue's subtitle moved off the `.hero` class `home.css`
    owns; GitHub Pages gives HTML `max-age=600` and CSS `max-age=14400`, so the
    new markup arrived within ten minutes and the rule that styles it did not, and
    the page served an unstyled paragraph for four hours. Both times everything on
    the server was right and the page was wrong.

    A **content** hash rather than a build stamp, so a sheet that did not change
    keeps its URL and stays cached: the refetch is paid for only when the bytes
    move. A query string is invisible to a static host (GitHub Pages serves the
    file and ignores it), so no filename and no link anywhere else changes.

    Where the asset cannot be read the URL is left bare rather than stamped with a
    guess: a build that cannot open the file it is linking should link it plainly
    and let the 404 be visible."""
    try:
        return "?v=" + hashlib.sha1(Path(path).read_bytes()).hexdigest()[:8]
    except OSError:
        return ""


# The default for `version=`, distinguishable from an explicit `None`. `None` is
# the opt-out and has to stay reachable: the PDF pass resolves the same sheets as
# `file://` URIs, where a query string is part of the filename and the read fails.
_DIGEST = object()


def _versioner(version):
    if version is _DIGEST:
        return lambda sub, name: asset_version(ASSETS_DIR / sub / name)
    if not version:
        return lambda sub, name: ""
    return lambda sub, name: version(name)


def styles(depth: int = 1, *extra: str, base: str | None = None,
           version=_DIGEST) -> str:
    """The stylesheet links, in load order, for a page `depth` below `site/`.

    `main.css` is a byte-identical copy of the website's and carries the whole
    house style; `corpus.css` follows it with the handful of rules only this
    site needs. **The order is the contract** — corpus.css overrides main.css
    (the sticky header, for one) and does nothing if it loads first.

    Pass any page-type sheet as `extra`: `styles(2, "report.css")`. Those come
    last and hold layout for that page type only, never identity
    (documentation/house-style.md → Where style lives).

    This exists for the same reason `chrome()` does. The link tags were written
    out in six builders, and when `corpus.css` was split out of `main.css` on
    2026-08-24 every one of them needed the same second line — which is exactly
    the edit that gets made in five places and missed in the sixth.

    `base` replaces the computed relative prefix outright, for the one caller
    that cannot use one: `render.py` cuts each document twice, and the PDF pass
    hands WeasyPrint `file://` URIs because a relative href has nothing to be
    relative to.

    **Every served page carries `?v=<digest>` on every sheet, by default** *(Bill,
    2026-09-07)*. It used to be a hook `render.py` alone passed in, which left the
    reports cache-safe and the eight other builders not, and that is the failure
    `asset_version` records. A default is what makes the *next* builder safe
    without anyone having to remember. Pass `version=None` to switch it off, which
    the PDF pass does because its hrefs are `file://` URIs; a callable taking the
    filename still works, for a caller that wants a suffix of its own."""
    root = base if base is not None else assets(depth)
    sheets = ["main.css", "corpus.css", *extra]
    ver = _versioner(version)
    return "\n".join(
        f'<link rel="stylesheet" href="{root}/css/{s}{ver("css", s)}">'
        for s in sheets)


def script(name: str, depth: int = 1, *, base: str | None = None,
           version=_DIGEST) -> str:
    """A `<script src>` for `assets/js/<name>`, versioned the way `styles()` is.

    Three builders wrote this tag out by hand for `datatable.js`, which is the
    shape the header and the stylesheet links were in before this file existed and
    carries the same consequence: a corrected table script stays cached for four
    hours on `/finance/` and on every country and region finance page.

    `catalogue.py` keeps a stamp of its own for `catalogue-data.js`. That is a
    build payload under `site/catalogue/` rather than a shared asset, and it is not
    on this path."""
    root = base if base is not None else assets(depth)
    return f'<script src="{root}/js/{name}{_versioner(version)("js", name)}"></script>'


def chrome(active: str | None = None, depth: int = 1, *,
           base: str | None = None, screen_only: bool = False) -> str:
    """The masthead and the Corpus nav, ready to drop into a page template.

    **Bulletin is an ordinary nav item now** *(Bill, 2026-08-21)*. It used to be added on the
    home page alone, behind a `bulletin=True` flag, because it linked `/#bulletin` — an anchor
    that exists on no other page. It is a page of its own at `/bulletin/` now, so it belongs in
    the same list as everything else and reaches every page in the site.

    `base` overrides the relative path to `assets/`, as in `styles()`, for the
    PDF pass. `screen_only` adds the class that `report.css` hides in print: a
    rendered document carries its own `.print-masthead` on page one instead,
    because a sticky screen header does not survive pagination.

    **`render.py` came onto this on 2026-08-24** *(house-style-review §2)*. It
    had grown a chrome of its own — no main-site row, a logo pointing at the
    corpus home rather than the website, and three links to pages that do not
    exist (`/data/`, `/regions/`, `/countries/`, all 404 on every bulletin and
    every report since they were written). Two copies of a nav is one nav and
    one liability; the liability was the one nobody was reading.

    **The hamburger is the website's markup, character for character** *(2026-09-11)*.
    `main.css` hides `.site-nav` below 900px on the assumption that `.nav-toggle` is
    there to open it; this header had never carried one, so on a phone every Corpus
    page lost the main-site row entirely.

    **The three-bar menu replaced that toggle on 2026-09-28** *(Bill)*. It sits after the
    main-site row on every screen and lists every page of both sites (`site_menu()`); below
    900px the row hides and the menu is the way to it. The Corpus row stays as it was."""
    a = (active or "").strip().lower()
    hdr = " screen-only" if screen_only else ""
    root = base if base is not None else assets(depth)

    main_links = "\n".join(
        f'        <a href="{MAIN_SITE}/{path}/">{label}</a>' for label, path in _MAIN_NAV)

    items = NAV
    corpus_links = "\n".join(
        '      <a href="%s"%s>%s</a>'
        % (href, ' class="active"' if a and label.lower().startswith(a) else "", label)
        for label, href in items)

    return f"""  <header class="site-header{hdr}">
    <div class="site-header__inner">
      <a href="{MAIN_SITE}/" class="site-logo">
        <img src="{root}/logo.png" alt="Data Landscapers" class="site-logo__img">
        <span class="site-logo__text">Data Landscapers
          <span class="site-logo__sub">Mapping Africa&rsquo;s data landscape</span>
        </span>
      </a>
      <nav class="site-nav" id="site-nav" aria-label="Main navigation">
        <a href="{SITE_BASE}/" class="active">Corpus</a>
{main_links}
      </nav>
{site_menu()}
    </div>
  </header>

  <nav class="corpus-nav{hdr}" aria-label="Corpus navigation">
    <div class="corpus-nav__inner">
{corpus_links}
    </div>
  </nav>"""


# ---------------------------------------------------------------------------
# The feedback ask
# ---------------------------------------------------------------------------

# The datasets, in the order their heads list them (Bill, 2026-12-03). The page's own is its title.
DATASET_TABS = (("finance/", "Finance"), ("datasets/data-centres/", "Data centres"),
                ("datasets/institution-hosting/", "Institution hosting"),
                ("datasets/cyber-incidents/", "Cyber incidents"),
                ("datasets/internet-shutdowns/", "Shutdowns &amp; Outages"),
                ("datasets/digital-trade-protocol/", "Digital trade protocol"),
                ("datasets/sector-systems/", "Health systems"),
                ("datasets/sector-systems-education/", "Education systems"))


def title_head(title: str, url: str, buttons: str = "") -> str:
    """The Maturity pages' head over a dataset *(Bill, 2026-12-03)*: *Datasets*, then title and
    ⓘ with the other datasets beside it, and feedback and any buttons on the right."""
    about, panel = info(title)
    tabs = " ".join(f'<a href="{SITE_BASE}/{path}">{label}</a>'
                    for path, label in DATASET_TABS if label != title and f"{SITE_BASE}/{path}" != url)
    return f"""    <style>.mat-move-wrap > .byline {{ margin-top: 0; margin-bottom: .5rem; padding: 0; border: 0; }}
      .mat-move-wrap .mat-tabs {{ display: flex; flex-wrap: wrap; gap: .25rem 1.5rem; }}
      .ds-kicker {{ margin: 0 0 -.4rem; padding-top: .25rem; font: 500 .72rem var(--mono); text-transform: uppercase; letter-spacing: .1em; color: var(--accent); }}</style>
    <div class="report-head mat-move-head" data-dt-above>
    <p class="ds-kicker">Datasets</p>
    <div class="mat-head">
      <div class="mat-titlebar">
        <h1 class="mat-title">{title}{about}</h1>
        <nav class="mat-tabs" aria-label="Datasets">{tabs}</nav>
      </div>
      <div class="mat-buttons">
        {feedback(title, url)}{buttons}
      </div>
    </div>
    </div>
    {panel}"""


# Where reader feedback goes (Bill, 2026-09-10). A role address rather than a
# personal one, and that is the whole point: this string is baked into every
# report PDF's colophon, and a published edition is never re-cut, so the address
# has to be one that survives being handed to somebody else. It is also what
# lets the destination become a form later without invalidating a citation.
FEEDBACK_TO = "info@data-landscapers.io"

# The visible text (Bill, 2026-09-10). Four words, and the order is deliberate:
# the positive first, the correction second. "Something wrong on this page?"
# collects corrections and nothing else, because a reader who found the page
# useful is not the audience it names — and which reports are worth building
# more of is the more valuable of the two answers.
FEEDBACK_LABEL = "Useful? Wrong? Tell us"

# The prompt the reader sees in their own compose window, where they have
# already decided to write, rather than on the page where it would be clutter.
# The last clause is the one that earns its place: nobody volunteers what they
# used a page *for*, and it is the only thing here that says which of the 54
# countries and 38 topics are worth more of the week.
FEEDBACK_PROMPT = "Wrong, missing, or useful — and if you used it, what for:"


def feedback(what: str, url: str) -> str:
    """The feedback link, for placing immediately before a page's `<h1>`.

    `what` names the page in the mail subject ("Kenya", "Catalogue", a report
    title); `url` is the page's canonical address, repeated in the body because
    a subject line is the first thing a forwarded mail loses.

    **Before the h1, not inside a flex row with it.** A float placed ahead of the
    heading sits on its first line whatever block encloses it, needs nothing of the
    wrapper, and is shorter than any `h1` on the site, so it can never overflow one.
    Every page head is `.article-header` since 2026-09-11 (there were four
    wrappers), but the catalogue's is a grid and places the ask itself.

    The mailto carries a subject and a body, so what arrives is already labelled
    with the page it is about. That is the whole reason this is not a form: a
    form needs a third-party backend, a dependency and a spam surface, and buys
    nothing over this except a captcha."""
    return f'<a class="feedback-ask" href="{feedback_href(what, url)}">{FEEDBACK_LABEL}</a>'


BOM = "\ufeff".encode("utf-8")


def with_bom(body: bytes) -> bytes:
    """**Every CSV the site publishes starts with a UTF-8 byte-order mark** *(Bill,
    2026-11-20)*. Excel opens a CSV without one in the local code page and turns every
    *é* in a name into two characters. One helper, so a new writer has one thing to call;
    `scripts/lint-csv-bom.py` fails the render on a site CSV without it, and a browser
    download is cut with `'\ufeff' +` in its script."""
    return body if body.startswith(BOM) else BOM + body


def feedback_href(what: str, url: str) -> str:
    """The `mailto:` itself, with the page named in the subject and repeated in
    the body — a subject line is the first thing a forwarded mail loses.

    `&amp;` rather than a bare `&`: every caller drops this into an HTML
    attribute, and `external_links()` re-reads those tags afterwards."""
    q = urllib.parse.quote
    subject = q(f"Corpus feedback — {what}")
    body = q(f"Page: {url}\n\n{FEEDBACK_PROMPT}\n\n")
    return f"mailto:{FEEDBACK_TO}?subject={subject}&amp;body={body}"


def feedback_row(what: str, url: str) -> str:
    """The same ask as a colophon `<dt>`/`<dd>` pair, for a rendered document.

    **A report gets both this and the header link, and that is deliberate.** The
    header link is what a reader who disagrees on page one uses; this is what a
    reader who has just finished thirty-seven sections uses, holding the most
    formed opinion of the document they will ever have and already looking at
    the block that tells them how to cite it. It is also the only one of the two
    that survives into the PDF, which is read away from the browser that would
    action a `mailto` — hence the address in plain sight rather than behind a
    label."""
    return (f'          <dt>Feedback</dt><dd><a href="{feedback_href(what, url)}">'
            f'{FEEDBACK_TO}</a></dd>\n')


INFO_MD = Path(__file__).resolve().parents[1] / "content" / "info.md"


def info_entry(key: str) -> str:
    """One `## Heading` section of `content/info.md`, its Markdown as written, matched to `key`
    ignoring case; a missing key is a build error. Also how a page takes text Bill edits that
    is not its popover, such as the Who's Who disclaimer *(Bill, 2026-11-20)*."""
    entries = {h.strip().lower(): b.strip()
               for h, b in re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)",
                                      INFO_MD.read_text(encoding="utf-8"), re.M | re.S)}
    import indicators_lib  # the counts the text names are emitted from the frame (R169)
    return indicators_lib.fill_counts(entries[key.lower()])


def info_html(key: str) -> str:
    """`info_entry` as HTML, for text set on the page itself."""
    import markdown
    return markdown.markdown(info_entry(key), extensions=["sane_lists"])


def info(key: str) -> tuple[str, str]:
    """The ⓘ beside a page title and the panel it opens: `(button, panel)`.

    **One explanation per page type, all in `content/info.md`** *(Bill, 2026-10-21)*, each under
    a `## Heading` matched to `key` ignoring case. The button goes inside the `<h1>`; the panel
    goes after it, since a block may not sit in a heading. The panel is a native `popover`, so it
    opens, closes on Esc or an outside click, and takes the keyboard with no script. A key with
    no entry is a build error, not a page without its explanation."""
    import markdown
    text = info_entry(key)
    # A list may follow its lead-in line directly, as people write one; Markdown wants a blank
    # line first and otherwise prints the dashes inside the paragraph.
    text = re.sub(r"^(?![-*] |\d+\. )(.+)\n(?=[-*] |\d+\. )", r"\1\n\n", text, flags=re.M)
    pid = "info-" + re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")
    button = (f'<button type="button" class="info-btn" popovertarget="{pid}" '
              f'aria-label="About this page">i</button>')
    # Every link in the panel opens a new tab, our own pages too *(Bill, 2026-10-21)*, so the
    # reader keeps the page the panel explains. `external_links()` leaves a stated target alone.
    body = re.sub(r"<a ", '<a target="_blank" rel="noopener" ',
                  markdown.markdown(text, extensions=["sane_lists"]))
    panel = (f'<div class="info-pop" id="{pid}" popover>\n'
             f'<button type="button" class="info-pop__close" popovertarget="{pid}" '
             f'popovertargetaction="hide" aria-label="Close">&times;</button>\n'
             f'{body}\n</div>')
    return button, panel


def foot(depth: int = 1, year: int | None = None) -> str:
    """The footer. `depth` is unused today — the footer holds no relative paths —
    and is taken anyway so that a caller need not know that, and so adding one
    later is a change here rather than at five call sites.

    **The company holds the licence, and the two links are gone** *(Bill, 2026-09-09)*.
    `Bill Anderson /` named a person beside the company that is the licensor; and the link row
    repeated what is already above it — the masthead logo goes to `data-landscapers.io` and
    Methodology is a nav item on every page. A footer that restates the header is furniture.

    **The main site carries this footer word for word** *(Bill, 2026-09-11)*: its layout
    dropped the name and its LinkedIn and GitHub row the same day. Change one, change both."""
    return f"""  <footer class="site-footer">
    <div class="site-footer__inner">
      <p class="site-footer__copy"><a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> {year or date.today().year} Data Landscapers Ltd &nbsp;·&nbsp; Registered in the UK · Co. No. 16040544</p>
    </div>
  </footer>"""



# ---------------------------------------------------------------------------
# External links open in a new tab
# ---------------------------------------------------------------------------

# The hosts that count as *this site* — a link to one of these is navigation
# and stays in the tab the reader is already in. Everything else is somebody
# else's page and gets `target="_blank"`.
#
# `data-landscapers.io` is in the list on purpose. It is the same site family:
# the masthead logo, the main-site nav row and the footer link all point at it,
# and those are the reader's way *back*, not a departure. A rule that opened
# them in a new tab would spawn one every time somebody clicked the logo. One
# constant, so the judgement sits in one place if it is ever the wrong one.
INTERNAL_HOSTS = {
    "corpus.data-landscapers.io",
    "data-landscapers.io",
    "www.data-landscapers.io",
}

# Opening tags only. `href` is matched in either quote style; an `href` built by
# JavaScript (the catalogue's result rows, `datatable.js`'s source column) is a
# string concatenation rather than an attribute and does not match — both of
# those already write their own `target`, which is also why the already-has-one
# test below leaves such tags alone.
_A_TAG = re.compile(r"<a\b[^>]*>", re.I)
_HREF = re.compile(r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
_TARGET = re.compile(r"\btarget\s*=", re.I)
_REL = re.compile(r"""\brel\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)


def is_external(href: str) -> bool:
    """Does this href leave the site?

    Absolute `http(s)` and protocol-relative URLs whose host is not one of
    `INTERNAL_HOSTS`. Everything else is not: a relative path, a fragment, a
    `mailto:` or `tel:` (which open no tab at all), and the site's own absolute
    URLs — which are everywhere, because the chrome and every cross-page link
    are written site-absolute."""
    u = href.strip()
    if u.startswith("//"):
        host = u[2:]
    else:
        m = re.match(r"(?i)https?://(.*)", u)
        if not m:
            return False
        host = m.group(1)
    host = host.split("/")[0].split("?")[0].split("#")[0].split("@")[-1]
    return host.split(":")[0].lower() not in INTERNAL_HOSTS


def external_links(html: str) -> str:
    """Give every external anchor in a finished page a `target` and a `rel`.

    **A post-pass over the whole document, not a rule in each emitter.** The
    site writes anchors from nine places — six page builders, `render.py`'s two
    passes, and the Markdown converter that turns a report's source links into
    HTML. The last of those is inside a library: there is no call site that
    would reach it. So the rule goes at the end, where the page is a single
    string and every anchor in it is visible at once, and a tenth emitter
    inherits it by calling this rather than by remembering a convention.

    `rel="noopener"` travels with `target="_blank"` and is not optional:
    without it the opened page gets a `window.opener` handle back onto ours.
    `noreferrer` is deliberately *not* added — a publisher we send a reader to
    should be able to see where that reader came from.

    An anchor that already states a `target` is left exactly as it is: the two
    JavaScript-drawn tables set their own, and an emitter that one day wants
    `_self` on an outbound link should be able to say so and be believed."""
    def fix(m: "re.Match[str]") -> str:
        tag = m.group(0)
        href = _HREF.search(tag)
        if href is None:
            return tag
        url = href.group(1) if href.group(1) is not None else href.group(2)
        if not is_external(url):
            return tag
        if _TARGET.search(tag):
            return tag
        rel = _REL.search(tag)
        add = ' target="_blank"'
        if rel is None:
            add += ' rel="noopener"'
        else:
            vals = (rel.group(1) if rel.group(1) is not None else rel.group(2)).split()
            if "noopener" not in [v.lower() for v in vals]:
                tag = tag[:rel.start()] + 'rel="%s"' % " ".join(vals + ["noopener"]) + tag[rel.end():]
        # Before the closing `>`, dropping whatever whitespace preceded it.
        return tag[:-1].rstrip() + add + ">"

    return _A_TAG.sub(fix, html)


if __name__ == "__main__":
    print(chrome("finance", depth=1))
    print(foot(depth=1))
