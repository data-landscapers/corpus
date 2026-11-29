#!/usr/bin/env python3
"""progress-forward.py — the retired Progress pages, each forwarded to what took its job.

    python scripts/progress-forward.py          -> site/reports/*/*-progress.html,
                                                   site/topics/*/*-progress.html, site/progress/

**Progress retired for good on 2026-11-29** *(Bill, strategic review 8, R153 and R164)*. Each
country's maturity page now says what changed in an indicator's last twelve months, which was
Progress's one real job. The pages are cited and bookmarked, so each address stays and forwards:

- a country's report to its maturity page, `/maturity/countries/{iso}/`;
- a region's report to the region's news, saying regions are not assessed (R165);
- a topic's report to the topic's first indicator on the maturity map;
- the two tables, `/progress/` and `/progress/countries/`, to the map.

The published PDF editions stay in R2 and no new one is cut. Run at RENDER Step 6c, after
`maturity-site.py` has written the map data this reads; it writes the same bytes every run.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chrome_lib import SITE_BASE  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
MAP_DATA = SITE / "maturity" / "data" / "maturity.json"


def stub(path: Path, url: str, text: str) -> bool:
    """Write the forwarding page; True if it changed."""
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Moved — Data Landscapers</title>
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={url}">
<link rel="canonical" href="{url}">
</head>
<body>
<p>{text} <a href="{url}">Go there</a>.</p>
</body>
</html>
"""
    if path.exists() and path.read_text(encoding="utf-8") == page:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8", newline="")
    return True


def first_indicator() -> dict[str, str]:
    """`{taxonomy key: first studied indicator id}`, in the map's own order. Map ids are
    `{key}--{indicator}`, so a topic's slug finds its indicators by prefix."""
    data = json.loads(MAP_DATA.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for topic in data["topics"]:
        for ind in topic["indicators"]:
            key = ind["id"].split("--")[0]
            if ind.get("studied") and key not in out:
                out[key] = ind["id"]
    return out


def main() -> int:
    retired = "The progress reports were retired on 29 November 2026."
    wrote = seen = 0
    for path in sorted((SITE / "reports").glob("*/*-progress.html")):
        unit = path.parent.name
        seen += 1
        if unit.startswith("X"):
            wrote += stub(path, f"{SITE_BASE}/reports/{unit}/{unit}-monthly.html",
                          f"{retired} Regions are not assessed for maturity.")
        else:
            wrote += stub(path, f"{SITE_BASE}/maturity/countries/{unit.lower()}/",
                          f"{retired} This country's maturity page says what changed in the "
                          f"last twelve months.")
    first = first_indicator()
    for path in sorted((SITE / "topics").glob("*/*-progress.html")):
        key = path.parent.name.replace("-", ".", 1)
        iid = first.get(key)
        seen += 1
        wrote += stub(path, f"{SITE_BASE}/maturity/" + (f"#{iid}" if iid else ""),
                      f"{retired} The topic's indicators are on the maturity map.")
    for sub in ("", "countries/"):
        seen += 1
        wrote += stub(SITE / "progress" / sub / "index.html", f"{SITE_BASE}/maturity/",
                      f"{retired} Every country is compared on the maturity map.")
    print(f"progress-forward: {seen} retired pages, {wrote} rewritten -> forwarding to maturity")
    return 0


if __name__ == "__main__":
    sys.exit(main())
