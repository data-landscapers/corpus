## How we check

Every source link in the catalogue is checked by a script, up to a hundred links every ten minutes overnight. A link that works is checked again after 30 days. Requests to one website are spaced five seconds apart.

A link is dead when the page is gone (HTTP 404 or 410) or its domain no longer exists, on two checks at least seven days apart. One failure is not enough, because websites have outages: a site that fails on most of its links at once is treated as down, and those failures do not count. A site that blocks the check, times out or returns a server error is recorded as unchecked, and is never marked dead.

## What happens to the evidence

We read every document when it is added to the catalogue and record what it says. A dead link does not undo that: the document's catalogue entry stays, and the findings that cite it in reports, the bulletin and the maturity assessment still stand.

For each dead link we look for a copy in the Internet Archive's Wayback Machine, taken as close as possible to the date the document was published. Where one exists, the entry's link is replaced by the archived copy and the original address is kept in its notes. Where none exists, the original link stays and is listed here. Reports link to sources through the catalogue, so their citations take the archived copy at the next build.

## The download

The CSV lists every link found dead, with the catalogue's columns plus two of its own. `recorded_dead` is the date of the check that confirmed it, and `archive_url` is the archived copy, left empty where the Wayback Machine has none. A link stays on this list after it is replaced, so a change of link is always on the record.

<!-- download: scripts/catalogue.py puts the CSV button and the counts here -->
