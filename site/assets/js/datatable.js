/* datatable.js — the shared data table for data-landscapers and Corpus. v8 (2026-11-26)

   **This file is canonical.** It lives in `data-landscapers/assets/shared/` and
   Corpus carries a copy at `site/assets/js/datatable.js` with a `DATATABLE-FROM`
   marker naming the commit; `Corpus/scripts/lint-shared-assets.py` reports drift.
   Change it here, never there — a fix made downstream is a fix this site never
   gets, and the next copy down reverts it in silence.

   No inline styling: every rule is in the datatable.css beside this file, over
   main.css's variables. No dataset-specific code either — everything is driven by
   data-* attributes on the container.

   Markup contract:

     <div class="dl-datatable"
          data-src="data-centres-v2-display.csv"   the CSV to fetch (required)
          data-cols="a,b,c"                        visible columns, in order (default: all)
          data-filters="country_name,sector"       columns to give a dropdown
          data-multi="system_type"                 cells holding several values, "a|b": shown
                                                   "a; b", and a filter offers each value once
          data-numeric="commitment_usd_m,year"     sort these as numbers
          data-thousands="budget_usd"              show these with thousand separators
          data-filter-all='{"aid":"Aid and non-aid"}'  a filter's unfiltered option
          data-links="url"                         render these as links
          data-link-icons='{"map":["↗","Show on the map"]}'  a link as a mark
          data-row-class="direction"               a column whose value marks its row
          data-labels='{"recipient_country":{"ZAF":"South Africa"}}'
          data-tips='{"sector":"What the money is for"}'  a column header's tooltip
          data-badges='{"sovereignty_category":{"Fully African":"green"}}'
          data-detail="description"                also show these in the row panel
          data-sort="start_year:desc"              initial sort
          data-title="Africa data centre mapping"  toolbar heading
          data-full-src="data-centres-v2.csv"      offer the full dataset too
          data-metadata-src="...-metadata.csv"     offer the field dictionary
          data-min-col-width="120"                 floor under every column
          data-col-chars='{"name":50}'             these columns this many characters wide
          data-empty="Nothing matches those filters."
          data-defer>                              build only when the page calls
                                                   window.dlDatatable.build(el)
       <noscript>...</noscript>
     </div>

   A filter can be set from the page's address: `?Country=Kenya` opens the table
   filtered to Kenya. The key is a filter column's name, matched as `data-filters`
   is; a value the column does not hold is ignored.

   **The toolbar can come from either side.** Where the page supplies a
   `.dt-controls` block — Corpus does, because its download links are dated
   editions whose filenames the page knows and the browser does not, and because a
   reader with JavaScript off still needs them — this script fills in the filters
   and the search box and leaves the rest alone. Where the page supplies none, as
   every Lab and post page does, it builds the whole bar from `data-title`,
   `data-src`, `data-full-src` and `data-metadata-src`.

   **So can the first rows.** A page may carry a `.dt-baked` block inside the
   container: a plain table of the first PAGE rows in the opening sort, written at
   build so the table reads before the CSV lands and with JavaScript off. Corpus's
   builders write one (`scripts/datatable_bake.py`, a port of the row and sort
   code here). The script shows no loading message over it and puts its own table
   in its place once the data has arrived; if the fetch fails, the block stays.

   ── v2, after Bill read the first one on screen (2026-08-19) ──────────────────

   v1 let the browser distribute the column widths. That is the wrong instrument
   for this data. With twenty columns in a 980px page the browser squeezes every
   column to its minimum content width, and a column like `project_id` — blank in
   61% of ZAF's rows, and a single unbreakable 22-character token in the rest —
   collapses to roughly one character wide and stacks vertically, setting the depth
   of every row it appears in. The header misaligned for the same reason: the two
   tables were sized independently and disagreed.

   So v2 measures the text and decides the widths itself, then fixes them:

     - Column widths are computed from the data (`columnWidth`), sized so that
       every cell fits in three lines and no word is broken, floored by the
       header's own longest word and by MIN_W, and capped at MAX_W. The
       table is then `table-layout: fixed` with an explicit <colgroup>, which the
       header and body tables share — identical widths by construction, so they
       cannot drift apart the way v1's measure-after-render sync could.
     - Every cell clamps to three lines, so row depth is uniform and the table
       scans downward cleanly.
     - The full record is one click away rather than spread sideways: clicking a
       row opens a detail panel beneath it carrying every field the columns leave
       out, in full, unclamped.
     - There is a real scrollbar above the header as well as below the body, both
       driving the same scroll. v1 had neither — the red line under the header that
       looked like one was a 2px border.

   The CSV parser is a character scan rather than a line split, because 44 cells in
   the all-Africa finance export carry newlines inside quoted fields and a
   line-splitting parser tears those rows in half without saying so.

   ── v4 (2026-10-03) ─────────────────────────────────────────────────────────

   v3 drew every row it was given, which was right for 200 data centres and froze
   the page at 11,000 budget lines: 224,451 elements, 3.6 seconds a sort. The table
   now holds every row in memory, filters, sorts and searches all of them, and
   draws PAGE at a time with a *Show 100 more* control beneath *(Bill, ruling R109)*.
   Any filter, sort or search returns to the first PAGE. One cost: the browser's
   own find does not reach a row that is not drawn. The search box does.

   ── v5 (2026-11-20) ─────────────────────────────────────────────────────────

   Three hooks for a page that drives the table rather than handing it a file,
   first used by Corpus's Who's Who, which shows nothing until the reader searches.
   None changes a table that does not use it.

     - `data-defer` keeps a container out of the load-time pass; the page builds
       it with `window.dlDatatable.build(el)` when it has the data. `data-src` may
       then be a `blob:` URL the page cut itself. A table is built once: to show
       other rows, the page replaces the container and builds the new one.
     - Every render fires `dt:render` on the container, `detail` carrying
       `headers` and `rows` — the rows as filtered and ordered, all of them and
       not only those drawn — so a page can offer the rows on screen as a download.
     - Opening a row fires `dt:detail`, `detail` carrying `row` and `cell`, the
       panel's cell, so a page can add to the panel what the CSV does not hold.

   ── v6 (2026-11-20) ─────────────────────────────────────────────────────────

   Two more for Who's Who, inert elsewhere.

     - `data-col-chars` fixes a column's width at so many characters of the text
       face, in place of the measured width: Bill asked for 50 a line for name,
       position and organisation.
     - The sticky offset counts any sticky element marked `data-dt-above`, beside the
       site's own bars, so a page's search bar outside the table can stay put with
       the table's header parked beneath it.

   ── v7 (2026-11-23) ─────────────────────────────────────────────────────────

   `data-link-icons` shows a column of on-site URLs as one mark, with its words in
   the tooltip and for a screen reader. The link opens in the same tab, and the
   search box skips the column, since every URL in it carries the site's own name.
   Inert elsewhere.

   ── v8 (2026-11-25) ─────────────────────────────────────────────────────────

   A `data-link-icons` URL on another site opens in a new tab, as every outbound
   link on both sites does; an on-site one still opens in the same tab.

   `data-row-class` names one column whose value marks its row: `Down` gives the
   row `dt-row--down`, for a page's own stylesheet to colour. The column need not
   be shown. Inert elsewhere.
*/
(function () {
  'use strict';

  var ZWSP = '​';        // zero-width space: lets a header wrap at its underscores
  var LINES = 3;          // no cell should need more than this many lines
  var FIT = 1;            // ...and this share of a column's cells must manage it
  var MIN_W = 66;         // px, before padding — narrower than this reads as a sliver
  var MAX_W = 500;        // px, the ceiling; only a column that cannot fit reaches it
  var PAGE = 100;         // rows drawn at first, and added by each "Show more"

  /* ── CSV ──────────────────────────────────────────────────────────────── */
  function parseCSV(text) {
    if (text.charCodeAt(0) === 0xFEFF) text = text.slice(1);          // strip BOM
    text = text.replace(/\r\n/g, '\n').replace(/\r/g, '\n');
    var rows = [], row = [], cur = '', inQ = false;
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (inQ) {
        if (ch !== '"') { cur += ch; }
        else if (text[i + 1] === '"') { cur += '"'; i++; }
        else { inQ = false; }
      } else if (ch === '"') { inQ = true; }
      else if (ch === ',') { row.push(cur.trim()); cur = ''; }
      else if (ch === '\n') { row.push(cur.trim()); rows.push(row); row = []; cur = ''; }
      else { cur += ch; }
    }
    if (cur !== '' || row.length) { row.push(cur.trim()); rows.push(row); }
    var headers = (rows.shift() || []).map(function (h) { return h.trim(); });
    rows = rows.filter(function (r) {
      return r.some(function (c) { return c !== ''; });
    });
    return { headers: headers, rows: rows };
  }

  /* ── small helpers ────────────────────────────────────────────────────── */
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function norm(s) {
    return String(s).toLowerCase().replace(/[\s\-\/]+/g, '_')
      .replace(/_+/g, '_').replace(/^_|_$/g, '');
  }

  function list(attr) {
    return (attr || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean);
  }

  function findCol(headers, name) {
    var n = norm(name);
    for (var i = 0; i < headers.length; i++) if (norm(headers[i]) === n) return i;
    return -1;
  }

  /* Blanks sort last in both directions — a missing amount is not a small one. */
  function numOf(v) {
    if (v == null || v === '') return null;
    var n = parseFloat(String(v).replace(/[, ]/g, ''));
    return isNaN(n) ? null : n;
  }

  /* "100 of 10,960 rows": what is drawn, of what the filters and search leave.
     Where they leave less than the file holds, the file's count follows. */
  function fmtCount(drawn, matched, total) {
    var r = matched === 1 ? ' row' : ' rows';
    var s = drawn < matched
      ? drawn.toLocaleString() + ' of ' + matched.toLocaleString() + r
      : matched.toLocaleString() + r;
    return matched < total ? s + ', filtered from ' + total.toLocaleString() : s;
  }

  /* A URL is shown as host + a trimmed tail; the full thing sits in the title. */
  function linkCell(url) {
    var label = url.replace(/^https?:\/\//, '').replace(/\/$/, '');
    if (label.length > 64) label = label.slice(0, 63) + '…';
    return '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer" title="'
      + esc(url) + '">' + esc(label) + '</a>';
  }

  /* `icon` is `[mark, words]`, from `data-link-icons`. */
  function iconCell(url, icon) {
    var away = /^https?:\/\//i.test(url) && url.split('/')[2].toLowerCase() !== location.host.toLowerCase();
    return '<a href="' + esc(url) + '"'
      + (away ? ' target="_blank" rel="noopener noreferrer"' : '')
      + ' title="' + esc(icon[1]) + '" aria-label="'
      + esc(icon[1]) + '">' + esc(icon[0]) + '</a>';
  }

  /* `data-row-class`: the row's mark from one cell, as `dt-row--{value}`. */
  function rowMark(v) {
    var n = norm(v || '').replace(/[^a-z0-9_]/g, '');
    return n ? ' dt-row--' + n.replace(/_/g, '-') : '';
  }

  function debounce(fn, ms) {
    var t;
    return function () { clearTimeout(t); t = setTimeout(fn, ms); };
  }

  /* `[[target|label]]` -> `label`, `[[target]]` -> `target`.

     Wiki-link syntax is how the source records cross-reference each other, and it
     has no business reaching a reader of a table *(Bill, 2026-08-19, having found
     `[[2025-03-06-microsoft-zaf-azure-…]]` in a description cell)*. Applied on
     display rather than only in the compile because the CSVs already published are
     dated editions and are not rewritten; until the next compile the table will
     therefore read slightly cleaner than the file it was drawn from, in five of
     1,257 rows. Unconditional, and no attribute turns it on: there is no dataset
     on either site for which showing the brackets is the wanted behaviour. */
  function dewiki(s) {
    if (s.indexOf('[[') === -1) return s;
    return s.replace(/\[\[[^\]|]*\|([^\]]+)\]\]/g, '$1').replace(/\[\[([^\]]+)\]\]/g, '$1');
  }

  /* A download link, styled as the site's button. Written as an anchor rather
     than a button with a click handler so that it survives with JavaScript
     disabled and can be copied, opened in a tab, or right-clicked like any link. */
  function downloadLink(href, label) {
    var a = document.createElement('a');
    a.className = 'btn btn--sm';
    a.href = href;
    a.setAttribute('download', '');
    a.innerHTML = '&darr; ' + esc(label);
    return a;
  }

  /* The toolbar, where the page has not supplied one. Corpus writes its own
     because its download filenames are dated editions it alone knows; the Lab
     pages give the script a bare div and expect the bar to appear. */
  function ensureControls(container) {
    var bar = container.querySelector('.dt-controls');
    if (bar) return bar;

    bar = document.createElement('div');
    bar.className = 'dt-controls';

    if (container.dataset.title) {
      var t = document.createElement('span');
      t.className = 'dt-title';
      t.textContent = container.dataset.title.trim();
      bar.appendChild(t);
    }
    var count = document.createElement('span');
    count.className = 'dt-count';
    bar.appendChild(count);

    if (container.dataset.src) bar.appendChild(downloadLink(container.dataset.src, 'CSV'));
    if (container.dataset.fullSrc) bar.appendChild(downloadLink(container.dataset.fullSrc, 'Full dataset'));
    if (container.dataset.metadataSrc) bar.appendChild(downloadLink(container.dataset.metadataSrc, 'Metadata'));

    container.insertBefore(bar, container.firstChild);
    return bar;
  }

  /* ── measuring text ───────────────────────────────────────────────────────
     A canvas gives the real advance width of a string in a given font, which a
     character count cannot: the body face is proportional, so `iiii` and `WWWW`
     are the same four characters and nowhere near the same width. The font is
     read off the rendered cells rather than assumed, so the CSS stays the one
     place the type is decided. */
  function measurer(el) {
    var cs = getComputedStyle(el);
    var size = parseFloat(cs.fontSize) || 14;
    var ctx = null;
    try { ctx = document.createElement('canvas').getContext('2d'); } catch (e) { ctx = null; }
    if (!ctx || !ctx.measureText) {
      // No canvas — a headless runner, or a browser with it switched off. Fall
      // back to the average advance of the face at this size. Cruder, but the
      // widths stay in the right order of magnitude rather than collapsing.
      return function (s) { return String(s || '').length * size * 0.52; };
    }
    var font = ctx.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
    var measure = function (s) { return ctx.measureText(String(s || '')).width; };
    measure.font = font;                                // what must be loaded for this to be true
    return measure;
  }

  function padOf(el) {
    var cs = getComputedStyle(el);
    return parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
  }

  function longestWord(s) {
    var best = '';
    String(s || '').split(/[\s\/]+/).forEach(function (w) { if (w.length > best.length) best = w; });
    return best;
  }

  /* How many lines a cell takes at a given width — greedy word wrap, the same way
     the browser does it, with `overflow-wrap: break-word` for a word too long to
     fit at all. Counting lines is the only honest way to size for depth: a
     character count cannot see that "Development Bank of Southern Africa" packs
     into three short lines while one 34-character identifier packs into none. */
  function linesAt(words, widths, spaceW, width) {
    var lines = 1, x = 0;
    for (var i = 0; i < words.length; i++) {
      var w = widths[i];
      if (x > 0 && x + spaceW + w <= width) { x += spaceW + w; continue; }
      if (x > 0) { lines++; x = 0; }
      while (w > width) { w -= width; lines++; }      // break-word takes it apart
      x = w;
    }
    return lines;
  }

  /* The width one column should get.

     The rule is stated as the thing actually wanted — *no cell should need more
     than three lines* — and solved for, rather than approximated by a character
     count. For each candidate width the sampled cells are wrapped and their lines
     counted; the answer is the narrowest width at which FIT of them come in at or
     under LINES. Binary search over [MIN_W, MAX_W], because the share fitting
     rises monotonically with width.

     FIT is 1: **a column is sized for its longest cell, not its typical one**
     *(Bill, 2026-08-19, replacing the 90th percentile v2 shipped with)*. Sizing to
     the ninth decile is sizing for the average reader rather than for the record
     in front of them, and it truncates exactly the rows most worth reading — the
     long ones. Horizontal scrolling is the cheaper cost.

     Three floors sit under it. MIN_W, below which a column reads as a sliver. The
     header's own longest word, so a label never stacks one letter per line. And
     **the longest word in the data**, because counting lines is not on its own
     enough: a cell holding the single word "Connectivity" satisfies a three-line
     rule perfectly well by breaking after "Connectivit", which is not what anyone
     means by fitting *(Bill, 2026-08-19 — the `sector` column, one character
     short)*. A word is the unit that must not be broken; the line count governs
     what happens between words. Link columns are exempt, because a URL is one
     unbreakable word 180 characters long and `word-break: break-all` is the
     correct treatment for it.
     The ceiling MAX_W is the one place truncation survives, and on this data it
     binds on `description` alone — 518 characters in a median row, which at three
     lines wants 2,600px, a column wider than the screen it would be read on. So
     description is clamped at the ceiling and carried in full in the detail panel
     as well, and every other column shows everything it holds. */
  function columnWidth(header, values, mText, mHead, pad, breakAnywhere) {
    var headMin = mHead(longestWord(header.replace(/_/g, ' '))) + 18;   // + sort arrow
    var spaceW = mText(' ');

    var cells = [], step = Math.max(1, Math.ceil(values.length / 400));
    for (var i = 0; i < values.length; i += step) {
      if (!values[i]) continue;
      var words = String(values[i]).split(/\s+/).filter(Boolean);
      cells.push({ w: words, m: words.map(mText) });
    }

    /* The word floor is taken over **every** row, not the sample the line-count
       fit uses. Sampling is sound for a percentile and wrong for a maximum: one
       long token in an unsampled row is one broken word on the page, and it was
       exactly that — a `(2026-07-09)` in a `start_year` column otherwise full of
       bare years — that got through the first version *(2026-08-19)*. Scanning
       all rows for the longest word by character count is cheap string work; only
       the handful of candidates are then measured, because character count ranks
       words well enough to shortlist but not well enough to decide. */
    var wordFloor = 0;
    if (!breakAnywhere) {
      var longest = [];
      for (var k = 0; k < values.length; k++) {
        var v = values[k];
        if (!v) continue;
        var ws = String(v).split(/[\s\/]+/);
        for (var n = 0; n < ws.length; n++) {
          if (longest.length < 6) { longest.push(ws[n]); }
          else {
            var minAt = 0;
            for (var q = 1; q < longest.length; q++) {
              if (longest[q].length < longest[minAt].length) minAt = q;
            }
            if (ws[n].length > longest[minAt].length) longest[minAt] = ws[n];
          }
        }
      }
      for (var z = 0; z < longest.length; z++) {
        var w = mText(longest[z]);
        if (w > wordFloor) wordFloor = w;
      }
      wordFloor += 1;                              // a pixel of slack for hinting
    }
    if (!cells.length) return Math.ceil(Math.max(MIN_W, headMin) + pad);

    function share(width) {
      var ok = 0;
      for (var j = 0; j < cells.length; j++) {
        if (linesAt(cells[j].w, cells[j].m, spaceW, width) <= LINES) ok++;
      }
      return ok / cells.length;
    }

    var lo = MIN_W, hi = MAX_W;
    if (share(hi) < FIT) lo = hi;                       // no width satisfies it
    else {
      for (var k = 0; k < 9 && hi - lo > 4; k++) {
        var mid = (lo + hi) / 2;
        if (share(mid) >= FIT) hi = mid; else lo = mid;
      }
      lo = hi;
    }
    return Math.ceil(Math.min(MAX_W, Math.max(lo, headMin, wordFloor, MIN_W)) + pad);
  }

  /* ── header tooltips ─────────────────────────────────────────────────── */
  /* One box for the page, fixed to the viewport so the table's scrolling edges never clip it.
     Not the native `title`: its delay is the browser's and cannot be shortened, and it never
     shows on touch. Hover or keyboard focus shows it after TIP_DELAY; a tap shows it for
     TIP_TOUCH_MS and still sorts, since the tap is also the sort. */
  var TIP_DELAY = 150, TIP_TOUCH_MS = 3000;
  var tipBox = null, tipTimer = null, tipOwner = null;

  function tipEl() {
    if (!tipBox) {
      tipBox = document.createElement('div');
      tipBox.className = 'dt-tip';
      tipBox.id = 'dt-tip';
      tipBox.setAttribute('role', 'tooltip');
      tipBox.hidden = true;
      document.body.appendChild(tipBox);
      window.addEventListener('scroll', hideTip, true);
      window.addEventListener('resize', hideTip);
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape') hideTip(); });
    }
    return tipBox;
  }

  function placeTip(th) {
    var box = tipEl(), r = th.getBoundingClientRect(), m = 8;
    box.hidden = false;
    var w = box.offsetWidth, h = box.offsetHeight;
    var left = Math.max(m, Math.min(r.left, window.innerWidth - w - m));
    var top = r.bottom + 6;
    if (top + h > window.innerHeight - m) top = Math.max(m, r.top - h - 6);
    box.style.left = left + 'px';
    box.style.top = top + 'px';
  }

  function showTip(th, after, hideAfter) {
    clearTimeout(tipTimer);
    tipTimer = setTimeout(function () {
      var box = tipEl();
      box.textContent = th.dataset.tip;
      if (tipOwner && tipOwner !== th) tipOwner.removeAttribute('aria-describedby');
      tipOwner = th;
      th.setAttribute('aria-describedby', box.id);
      placeTip(th);
      if (hideAfter) tipTimer = setTimeout(hideTip, hideAfter);
    }, after);
  }

  function hideTip() {
    clearTimeout(tipTimer);
    if (tipBox) tipBox.hidden = true;
    if (tipOwner) { tipOwner.removeAttribute('aria-describedby'); tipOwner = null; }
  }

  function addTip(th, text) {
    th.dataset.tip = text;
    th.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') showTip(th, TIP_DELAY); });
    th.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') hideTip(); });
    th.addEventListener('pointerup', function (e) { if (e.pointerType !== 'mouse') showTip(th, 0, TIP_TOUCH_MS); });
    th.addEventListener('focus', function () { showTip(th, TIP_DELAY); });
    th.addEventListener('blur', hideTip);
  }

  /* ── one table ────────────────────────────────────────────────────────── */
  function build(container) {
    var src = container.dataset.src;
    if (!src) { container.insertAdjacentHTML('beforeend', '<p class="dt-msg dt-msg--err">No data-src set.</p>'); return; }

    var emptyMsg = container.dataset.empty || 'Nothing matches those filters.';
    var labels = {};
    if (container.dataset.labels) {
      try { labels = JSON.parse(container.dataset.labels); } catch (e) { labels = {}; }
    }
    /* Header tooltips (`addTip` above): hover, focus or tap. */
    var tips = {};
    if (container.dataset.tips) {
      try { tips = JSON.parse(container.dataset.tips); } catch (e) { tips = {}; }
    }
    /* A filter's unfiltered option, where "All <column>" misreads: a yes/no column's
       "All aid" sounds like a choice of rows rather than no choice at all. */
    var filterAll = {};
    if (container.dataset.filterAll) {
      try { filterAll = JSON.parse(container.dataset.filterAll); } catch (e) { filterAll = {}; }
    }

    var controls = ensureControls(container);
    var countEl = container.querySelector('.dt-count');
    var minColW = parseFloat(container.dataset.minColWidth) || 0;
    var colChars = {};
    if (container.dataset.colChars) {
      try { colChars = JSON.parse(container.dataset.colChars); } catch (e) { colChars = {}; }
    }
    var linkIcons = {};
    if (container.dataset.linkIcons) {
      try { linkIcons = JSON.parse(container.dataset.linkIcons); } catch (e) { linkIcons = {}; }
    }
    var baked = container.querySelector('.dt-baked');       // the first rows, written at build
    var msg = document.createElement('p');
    msg.className = 'dt-msg';
    msg.textContent = 'Loading data…';
    if (!baked) container.appendChild(msg);

    fetch(src)
      .then(function (r) { if (!r.ok) throw new Error(r.status + ' ' + r.statusText); return r.text(); })
      .then(function (text) {
        var parsed = parseCSV(text);
        var headers = parsed.headers, rows = parsed.rows;

        var wanted = list(container.dataset.cols);
        var cols = wanted.length
          ? wanted.map(function (c) { return findCol(headers, c); }).filter(function (i) { return i > -1; })
          : headers.map(function (_, i) { return i; });
        /* What the detail panel shows: every field the columns leave out, plus any
           named in `data-detail`. A column can be in both — `description` is
           clamped at the ceiling in the table and needs somewhere to be read in
           full, and that somewhere is the panel it is already opening. */
        var alsoDetail = list(container.dataset.detail)
          .map(function (c) { return findCol(headers, c); })
          .filter(function (i) { return i > -1; });
        var detailCols = headers.map(function (_, i) { return i; })
          .filter(function (i) { return cols.indexOf(i) === -1 || alsoDetail.indexOf(i) > -1; });

        var numeric = {};
        list(container.dataset.numeric).forEach(function (c) {
          var i = findCol(headers, c); if (i > -1) numeric[i] = true;
        });
        var linkCols = {};
        list(container.dataset.links).forEach(function (c) {
          var i = findCol(headers, c); if (i > -1) linkCols[i] = true;
        });
        var iconFor = {};                        // column index -> [mark, words]
        Object.keys(linkIcons).forEach(function (c) {
          var i = findCol(headers, c); if (i > -1) iconFor[i] = linkIcons[c];
        });
        var markCol = container.dataset.rowClass ? findCol(headers, container.dataset.rowClass) : -1;
        var tipFor = {};                         // column index -> header tooltip
        Object.keys(tips).forEach(function (c) {
          var i = findCol(headers, c); if (i > -1) tipFor[i] = tips[c];
        });
        var labelFor = {};                       // column index -> code->label map
        Object.keys(labels).forEach(function (c) {
          var i = findCol(headers, c); if (i > -1) labelFor[i] = labels[c];
        });
        /* Thousand separators on the columns `data-thousands` names, for display only:
           the numeric sort and the search read the raw value, and so does the CSV. */
        var thousands = {};
        list(container.dataset.thousands).forEach(function (c) {
          var i = findCol(headers, c); if (i > -1) thousands[i] = true;
        });
        /* Columns `data-multi` names hold several values in a cell, parted by "|". */
        var multi = {};
        list(container.dataset.multi).forEach(function (c) {
          var i = findCol(headers, c); if (i > -1) multi[i] = true;
        });
        function parts(ci, v) { return multi[ci] ? (v || '').split('|') : [v]; }
        function holds(ci, v, want) { return multi[ci] ? parts(ci, v).indexOf(want) > -1 : v === want; }

        /* One place decides what a value looks like, so the cells, the filter
           options, the sort keys and the search all agree about it. */
        function display(ci, v) {
          if (multi[ci] && v && v.indexOf('|') > -1) {
            return v.split('|').map(function (p) { return display(ci, p); }).join('; ');
          }
          if (thousands[ci] && /^-?\d+(\.\d+)?$/.test(v)) return Number(v).toLocaleString('en-US');
          return dewiki((labelFor[ci] && labelFor[ci][v]) || v);
        }

        /* Badges: a column whose values are a small closed set worth reading as a
           status rather than as text. The mapping is given, never inferred — the
           colours carry meaning here (green for African control, red for US/CN),
           and a palette assigned by sort order would attach that meaning at
           random. A value not in the map renders as ordinary text. */
        var badges = {};
        if (container.dataset.badges) {
          try {
            var spec = JSON.parse(container.dataset.badges);
            Object.keys(spec).forEach(function (c) {
              var i = findCol(headers, c); if (i > -1) badges[i] = spec[c];
            });
          } catch (e) { badges = {}; }
        }

        var filterCols = list(container.dataset.filters)
          .map(function (c) { return findCol(headers, c); })
          .filter(function (i) { return i > -1; });
        var filterState = {};
        filterCols.forEach(function (i) { filterState[i] = ''; });

        /* The sort is a list of keys, first decides and the rest break ties: a click sorts
           on one column, a shift-click adds a column within the ones already set. */
        var sorts = [];                          // [{vi: visible column, asc: bool}]
        if (container.dataset.sort) {
          var bits = container.dataset.sort.split(':');
          var si = findCol(headers, bits[0]);
          if (si > -1 && cols.indexOf(si) > -1) {
            sorts = [{ vi: cols.indexOf(si), asc: bits[1] !== 'desc' }];
          }
        }
        var search = '';

        /* Filters preset from the address (`?Country=Kenya`), before the dropdowns are
           drawn so each opens on its value. Corpus's maturity reports link a country's
           moves this way (strategic review 8, R163). */
        if (window.URLSearchParams && location.search) {
          new URLSearchParams(location.search).forEach(function (v, k) {
            var ci = findCol(headers, k);
            if (ci > -1 && filterState.hasOwnProperty(ci)
                && rows.some(function (r) { return holds(ci, r[ci], v); })) {
              filterState[ci] = v;
            }
          });
        }

        /* ── controls: filters and search, injected before the count ─────── */
        function uniq(ci) {
          var seen = {}, out = [];
          rows.forEach(function (r) {
            parts(ci, r[ci]).forEach(function (v) {
              if (v && !seen[v]) { seen[v] = 1; out.push(v); }
            });
          });
          return out.sort(function (a, b) {
            return display(ci, a).localeCompare(display(ci, b));
          });
        }

        /* Each dropdown lists only the values found under the other filters, so a
           country chosen leaves only the topics that country has (Bill, 2026-10-26).
           A value already chosen stays listed even where the others now exclude it,
           so the reader can see why the table is empty. */
        var dropdowns = [];
        /* A long dropdown is filled when the reader first reaches for it, not at first
           draw: until then it holds its "All" option and any value chosen. The finance
           table's financier filter alone drew 302 options, which put the page over the
           3,000-element ceiling (housekeeping 59). `lint-page-weight.py` counts the same. */
        var LAZY_OPTIONS = 50;
        function fill(f) {
          if (f.lazy) {
            var c = filterState[f.ci];
            f.sel.innerHTML = '<option value="">'
              + esc(filterAll[headers[f.ci]] || ('All ' + headers[f.ci].replace(/_/g, ' '))) + '</option>'
              + (c ? '<option value="' + esc(c) + '">' + esc(display(f.ci, c)) + '</option>' : '');
            f.sel.value = c;
            return;
          }
          var present = {};
          rows.forEach(function (r) {
            for (var ci in filterState) {
              if (+ci !== f.ci && filterState[ci] && !holds(ci, r[ci], filterState[ci])) return;
            }
            parts(f.ci, r[f.ci]).forEach(function (v) { present[v] = 1; });
          });
          var chosen = filterState[f.ci];
          f.sel.innerHTML = '<option value="">'
            + esc(filterAll[headers[f.ci]] || ('All ' + headers[f.ci].replace(/_/g, ' '))) + '</option>'
            + f.values.filter(function (v) { return present[v] || v === chosen; }).map(function (v) {
                var lab = display(f.ci, v);
                if (lab.length > 60) lab = lab.slice(0, 59) + '…';
                return '<option value="' + esc(v) + '">' + esc(lab) + '</option>';
              }).join('');
          f.sel.value = chosen;
        }

        if (controls) {
          filterCols.forEach(function (ci) {
            var values = uniq(ci);
            if (values.length < 2) return;
            var sel = document.createElement('select');
            sel.className = 'dt-filter';
            sel.setAttribute('aria-label', 'Filter by ' + headers[ci]);
            var f = { ci: ci, sel: sel, values: values, lazy: values.length > LAZY_OPTIONS };
            dropdowns.push(f);
            fill(f);
            if (f.lazy) {
              var wake = function () {
                if (!f.lazy) return;
                f.lazy = false;
                fill(f);
              };
              ['mousedown', 'touchstart', 'focus', 'keydown'].forEach(function (ev) {
                sel.addEventListener(ev, wake, { passive: true });
              });
            }
            function apply() {
              filterState[ci] = sel.value;
              dropdowns.forEach(function (o) { if (o !== f) fill(o); });
              render();
            }
            sel.addEventListener('change', apply);
            /* Type-ahead on the closed dropdown: letters typed within a second of each
               other build one word, so "wor" finds World Bank (Bill, 2026-11-10). The
               browser's own type-ahead re-starts after each letter once a redraw of a
               long table outlasts its timer. A prefix match wins, else any match. */
            var typed = '', typedAt = 0, applyLater = null;
            sel.addEventListener('keydown', function (e) {
              if (e.key.length !== 1 || e.ctrlKey || e.metaKey || e.altKey) return;
              if (e.key === ' ' && !typed) return;          // space alone opens the list
              e.preventDefault();
              typed = (e.timeStamp - typedAt > 1000 ? '' : typed) + e.key.toLowerCase();
              typedAt = e.timeStamp;
              var opts = Array.prototype.slice.call(sel.options, 1), hit = null;
              opts.some(function (o) { return o.text.toLowerCase().indexOf(typed) === 0 && (hit = o); })
                || opts.some(function (o) { return o.text.toLowerCase().indexOf(typed) > -1 && (hit = o); });
              if (!hit || hit.value === sel.value) return;
              sel.value = hit.value;
              clearTimeout(applyLater);
              applyLater = setTimeout(apply, 350);          // one redraw once typing pauses
            });
            controls.insertBefore(sel, countEl);
          });

          var box = document.createElement('input');
          box.type = 'search';
          box.className = 'dt-search';
          box.placeholder = 'Search…';
          box.setAttribute('aria-label', 'Search the table');
          box.addEventListener('input', debounce(function () { search = box.value; render(); }, 140));
          controls.insertBefore(box, countEl);
        }

        /* ── shape the data ──────────────────────────────────────────────── */
        function selected() {
          var q = search.trim().toLowerCase();
          return rows.filter(function (r) {
            for (var ci in filterState) {
              if (filterState[ci] && !holds(ci, r[ci], filterState[ci])) return false;
            }
            if (!q) return true;
            for (var i = 0; i < headers.length; i++) {        // search every field,
              if (iconFor[i]) continue;                       // bar a column of on-site links
              if ((r[i] || '').toLowerCase().indexOf(q) > -1) return true;   // shown or not
            }
            return false;
          });
        }

        function compare(ci, asc, a, b) {
          var av = a[ci] || '', bv = b[ci] || '';
          if (av === '' && bv === '') return 0;
          if (av === '') return 1;                   // blanks last, either direction
          if (bv === '') return -1;
          var cmp;
          if (numeric[ci]) {
            var an = numOf(av), bn = numOf(bv);
            cmp = (an == null ? 0 : an) - (bn == null ? 0 : bn);
          } else {
            cmp = display(ci, av).localeCompare(display(ci, bv), undefined, { numeric: true });
          }
          return asc ? cmp : -cmp;
        }

        function ordered(data) {
          if (!sorts.length) return data;
          return data.slice().sort(function (a, b) {
            for (var k = 0; k < sorts.length; k++) {
              var c = compare(cols[sorts[k].vi], sorts[k].asc, a, b);
              if (c) return c;
            }
            return 0;
          });
        }

        /* ── frame ────────────────────────────────────────────────────────
           Header and body are two tables, because position:sticky on a th inside
           an overflow-x container sticks to the container, which never scrolls
           vertically — so it does not stick at all. They share an identical
           <colgroup> and an identical total width, which is what keeps them in
           register; v1 measured one against the other after render and drifted. */
        var wrap = document.createElement('div');
        wrap.className = 'dt-frame';
        wrap.innerHTML =
            '<div class="dt-sticky">'
          +   '<div class="dt-scroll-top"><div class="dt-scroll-top__inner"></div></div>'
          +   '<div class="dt-head-scroll"><table class="data-table dt-head"><colgroup></colgroup>'
          +     '<thead><tr></tr></thead></table></div>'
          + '</div>'
          + '<div class="dt-body-scroll"><table class="data-table dt-body"><colgroup></colgroup>'
          +   '<tbody></tbody></table></div>'
          + '<div class="dt-more" hidden><button type="button" class="btn btn--sm"></button></div>';
        var scrollTop = wrap.querySelector('.dt-scroll-top');
        var scrollTopInner = wrap.querySelector('.dt-scroll-top__inner');
        var headScroll = wrap.querySelector('.dt-head-scroll');
        var bodyScroll = wrap.querySelector('.dt-body-scroll');
        var headTable = wrap.querySelector('.dt-head');
        var bodyTable = wrap.querySelector('.dt-body');
        var headRow = wrap.querySelector('.dt-head tr');
        var tbody = wrap.querySelector('.dt-body tbody');
        var more = wrap.querySelector('.dt-more');
        var moreBtn = more.querySelector('button');
        container.replaceChild(wrap, baked || msg);

        /* Header cells first — the width measurement reads its fonts off them. */
        cols.forEach(function (ci, vi) {
          var th = document.createElement('th');
          th.innerHTML = esc(headers[ci]).replace(/_/g, '_' + ZWSP);
          if (tipFor[ci]) addTip(th, tipFor[ci]);
          th.tabIndex = 0;
          th.setAttribute('role', 'button');
          if (numeric[ci]) th.className = 'num';
          /* Plain: this column alone, or its direction flipped if it already is the sort.
             Shift: flip it where it stands in the list, or add it at the end. */
          function flip(add) {
            var at = -1;
            sorts.forEach(function (s, k) { if (s.vi === vi) at = k; });
            if (add) {
              if (at > -1) sorts[at].asc = !sorts[at].asc; else sorts.push({ vi: vi, asc: true });
            } else {
              sorts = [{ vi: vi, asc: (at === 0 && sorts.length === 1) ? !sorts[0].asc : true }];
            }
            render();
          }
          th.addEventListener('mousedown', function (e) { if (e.shiftKey) e.preventDefault(); });  // no text selection
          th.addEventListener('click', function (e) { flip(e.shiftKey); });
          th.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); flip(e.shiftKey); }
          });
          headRow.appendChild(th);
        });
        var caretTh = document.createElement('th');
        caretTh.className = 'dt-caret';
        caretTh.setAttribute('aria-label', 'Open the full record');
        headRow.insertBefore(caretTh, headRow.firstChild);

        /* ── widths ──────────────────────────────────────────────────────── */
        var CARET_W = 26;
        function sizeColumns() {
          var probeTr = document.createElement('tr');         // a cell to measure against
          probeTr.innerHTML = '<td>&nbsp;</td>';
          tbody.appendChild(probeTr);
          var probeTd = probeTr.firstChild;
          var mText = measurer(probeTd), mHead = measurer(headRow.cells[1] || caretTh);
          var pad = padOf(probeTd);
          /* A numeric cell is set in the mono face, which is wider a digit than the
             text face the probe measures. Measured as text, `10,170,313` came out a
             few pixels short and wrapped its last digit *(2026-10-01)*. */
          probeTd.className = 'num';
          var mNum = measurer(probeTd);
          tbody.removeChild(probeTr);

          // A character of running text, spaces included, which is what "50 a line" means.
          var PANGRAM = 'The quick brown fox jumps over the lazy dog';
          var charW = mText(PANGRAM) / PANGRAM.length;
          var widths = cols.map(function (ci) {
            if (colChars[headers[ci]]) return Math.round(colChars[headers[ci]] * charW) + pad;
            var w = columnWidth(headers[ci], rows.map(function (r) { return display(ci, r[ci]); }),
                                numeric[ci] ? mNum : mText, mHead, pad, !!linkCols[ci]);
            return minColW ? Math.max(w, minColW) : w;      // data-min-col-width is a floor
          });
          var total = widths.reduce(function (a, b) { return a + b; }, CARET_W);

          [headTable, bodyTable].forEach(function (t) {
            var cg = t.querySelector('colgroup');
            cg.innerHTML = '<col style="width:' + CARET_W + 'px">'
              + widths.map(function (w) { return '<col style="width:' + w + 'px">'; }).join('');
            t.style.width = total + 'px';
          });
          scrollTopInner.style.width = total + 'px';
          return [mText, mNum, mHead].map(function (m) { return m.font; }).filter(Boolean);
        }

        /* On a first visit the web font is still on its way when the CSV lands, so the
           text is measured in the fallback face and dates break across lines once the
           real one is drawn. Sized at once so the table shows, then again when the faces
           it was measured in have arrived *(2026-12-17)*. `load` rather than `ready`:
           `ready` can resolve before the table has asked for its faces. */
        var faces = sizeColumns();
        if (document.fonts && document.fonts.load
            && !faces.every(function (f) { return document.fonts.check(f); })) {
          Promise.all(faces.map(function (f) { return document.fonts.load(f); }))
            .then(sizeColumns, function () { /* font refused: the fallback's widths are right */ });
        }

        /* ── rows ────────────────────────────────────────────────────────── */
        function cellHtml(ci, v) {
          if (!v) return '';
          if (iconFor[ci]) return iconCell(v, iconFor[ci]);
          if (linkCols[ci]) return linkCell(v);
          var shown = display(ci, v);
          if (badges[ci]) {
            var tone = badges[ci][v] || badges[ci][shown];
            if (tone) return '<span class="dt-badge dt-badge--' + esc(tone) + '">' + esc(shown) + '</span>';
          }
          return '<span class="dt-cell">' + esc(shown) + '</span>';
        }

        var current = [];        // the rows as currently ordered, for the detail panel
        var drawn = 0;           // how many of them are in the page

        function rowHtml(r) {
          var row = current[r];
          var tds = '<td class="dt-caret"></td>';          // the mark is CSS: an element a row saved
          for (var c = 0; c < cols.length; c++) {
            var ci = cols[c];
            tds += '<td' + (numeric[ci] ? ' class="num"' : '') + '>' + cellHtml(ci, row[ci]) + '</td>';
          }
          return '<tr class="dt-row' + (markCol > -1 ? rowMark(row[markCol]) : '') + '" data-i="' + r
            + '" tabindex="0">' + tds + '</tr>';
        }

        /* The next PAGE of `current`, appended — so a row already open stays open
           and the reader's place on the page does not move. */
        function drawMore() {
          var to = Math.min(current.length, drawn + PAGE), html = [];
          for (var r = drawn; r < to; r++) html.push(rowHtml(r));
          tbody.insertAdjacentHTML('beforeend', html.join(''));
          drawn = to;
          var left = current.length - drawn;
          more.hidden = !left;
          if (left) moreBtn.textContent = 'Show ' + Math.min(PAGE, left).toLocaleString() + ' more';
          if (countEl) countEl.textContent = fmtCount(drawn, current.length, rows.length);
        }
        moreBtn.addEventListener('click', drawMore);

        /* Every filter, sort and search comes through here, and each starts again
           from the first PAGE: the order under the reader has changed, so the rows
           they had asked for more of are no longer the rows above. */
        function render() {
          current = ordered(selected());
          drawn = 0;

          Array.prototype.forEach.call(headRow.cells, function (th, i) {
            th.classList.remove('sort-asc', 'sort-desc');
            th.removeAttribute('data-rank');
            sorts.forEach(function (s, k) {
              if (s.vi !== i - 1) return;
              th.classList.add(s.asc ? 'sort-asc' : 'sort-desc');
              if (sorts.length > 1) th.setAttribute('data-rank', k + 1);
            });
          });

          if (!current.length) {
            tbody.innerHTML = '<tr class="dt-none"><td colspan="' + (cols.length + 1) + '">'
              + esc(emptyMsg) + '</td></tr>';
            more.hidden = true;
            if (countEl) countEl.textContent = fmtCount(0, 0, rows.length);
          } else {
            tbody.innerHTML = '';
            drawMore();
          }
          container.dispatchEvent(new CustomEvent('dt:render',
            { detail: { headers: headers, rows: current } }));
        }

        /* ── the detail panel ─────────────────────────────────────────────
           Every field the columns leave out, in full and unclamped. The table
           gets to stay narrow enough to read without the record losing anything:
           what is not in a column is one click below it, not absent. */
        function detailHtml(row) {
          var dl = detailCols.map(function (ci) {
            var v = row[ci];
            if (!v) return '';
            return '<dt>' + esc(headers[ci]) + '</dt><dd>'
              + (iconFor[ci] ? iconCell(v, iconFor[ci])
                 : linkCols[ci] ? linkCell(v) : esc(display(ci, v))) + '</dd>';
          }).join('');
          return '<td class="dt-detail__cell" colspan="' + (cols.length + 1) + '">'
            + (dl ? '<dl>' + dl + '</dl>' : '<p>Every field for this row is already in the table.</p>')
            + '</td>';
        }

        function toggle(tr) {
          var next = tr.nextElementSibling;
          if (next && next.classList.contains('dt-detail')) {
            next.remove();
            tr.classList.remove('dt-row--open');
            return;
          }
          var det = document.createElement('tr');
          det.className = 'dt-detail';
          var row = current[parseInt(tr.dataset.i, 10)];
          det.innerHTML = detailHtml(row);
          tr.after(det);
          tr.classList.add('dt-row--open');
          container.dispatchEvent(new CustomEvent('dt:detail',
            { detail: { row: row, cell: det.firstChild } }));
        }

        tbody.addEventListener('click', function (e) {
          if (e.target.closest('a')) return;                 // let a link be a link
          var tr = e.target.closest('.dt-row');
          if (tr) toggle(tr);
        });
        tbody.addEventListener('keydown', function (e) {
          if (e.key !== 'Enter' && e.key !== ' ') return;
          var tr = e.target.closest && e.target.closest('.dt-row');
          if (tr) { e.preventDefault(); toggle(tr); }
        });

        /* ── scrolling ───────────────────────────────────────────────────
           Three elements scroll the same axis — the mirror above the header, the
           header, and the body — and any of them may be the one the reader grabs.
           A guard stops the sync recursing. */
        var syncing = false;
        function syncFrom(el) {
          return function () {
            if (syncing) return;
            syncing = true;
            var x = el.scrollLeft;
            if (scrollTop !== el) scrollTop.scrollLeft = x;
            if (headScroll !== el) headScroll.scrollLeft = x;
            if (bodyScroll !== el) bodyScroll.scrollLeft = x;
            syncing = false;
          };
        }
        scrollTop.addEventListener('scroll', syncFrom(scrollTop));
        bodyScroll.addEventListener('scroll', syncFrom(bodyScroll));
        headScroll.addEventListener('scroll', syncFrom(headScroll));

        /* Park the sticky bits below whatever site chrome is already sticky,
           measured rather than assumed — the nav bars differ in height by page. */
        function placeSticky() {
          var top = 0;
          ['.site-header', '.corpus-nav'].forEach(function (sel) {
            var el = document.querySelector(sel);
            if (el && getComputedStyle(el).position === 'sticky') top += el.offsetHeight;
          });
          document.querySelectorAll('[data-dt-above]').forEach(function (el) {
            if (getComputedStyle(el).position === 'sticky') top += el.offsetHeight;
          });
          container.style.setProperty('--dt-top', top + 'px');
          var bar = container.querySelector('.dt-controls');
          if (bar) container.style.setProperty('--dt-bar', bar.offsetHeight + 'px');
        }
        placeSticky();
        window.addEventListener('resize', debounce(placeSticky, 120));
        /* The bar's height moves without the window's: its count grows when a filter is
           set ("266 of 11,431 rows") and pushes a button onto a second line, and a late
           web font can do the same. Left unmeasured, the scrollbar and the header sit
           hidden behind the taller bar *(2026-10-01)*. */
        var barEl = container.querySelector('.dt-controls');
        if (barEl && window.ResizeObserver) new ResizeObserver(placeSticky).observe(barEl);

        render();
      })
      .catch(function (err) {
        if (baked) container.appendChild(msg);
        msg.className = 'dt-msg dt-msg--err';
        msg.textContent = 'Could not load ' + src + ' — ' + err.message
          + '. The CSV is still downloadable from the link above.';
      });
  }

  function init() {
    document.querySelectorAll('.dl-datatable:not([data-defer])').forEach(build);
  }

  window.dlDatatable = { build: build };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
