#!/usr/bin/env python3
r"""weekly-spend.py — plan points and Exa calls by process, a week at a time (R216).

    python scripts/weekly-spend.py                 last whole week, printed
    python scripts/weekly-spend.py 2026-12-21      the week of that Monday
    python scripts/weekly-spend.py --write         add every whole week not yet in the CSV (from 2026-12-07)

Writes `corpus-manage/weekly-spend.csv`, one row a process a week. Run by CYCLE.md's log close: idle
until a week has ended. The transcripts are night-spend.py's, day sessions included, and a night
belongs to its evening's date, so a week is Monday evening's night to Sunday's.

- `points` are list-price dollars over night-spend.py's POINT_USD.
- `agent_runs`, `searches` and `fetches` are Exa calls counted from the transcripts. `exa_usd` prices
  them at Exa's list of December 2026, not from a bill: a failed call is counted and a free
  allowance is not deducted.
- `admitted` is `ingested` in OSINT's sweep-stats.csv; blank where a process admits nothing itself.
"""
import collections, csv, datetime as dt, importlib.util, os, re, sys

HERE = os.path.dirname(os.path.realpath(__file__))
spec = importlib.util.spec_from_file_location("ns", os.path.join(HERE, "night-spend.py"))
ns = importlib.util.module_from_spec(spec); spec.loader.exec_module(ns)
OUT = os.path.join(HERE, "..", "corpus-manage", "weekly-spend.csv")
STATS = r"C:\OSINT\osint-logs\sweep-stats.csv"
FIRST = dt.date(2026, 12, 7)
PRICE = {"agent_run": 0.10, "web_search_exa": 0.007, "web_fetch_exa": 0.001}  # medium effort; $ a call
COLS = ["week", "process", "points", "agent_runs", "searches", "fetches", "exa_usd", "admitted"]


def process(proj, first, is_main):
    k = ns.cat(proj, first, is_main)
    if k == "O sweeps":
        names = [s for s in re.findall(r"SWEEP-[A-Z]+(?:-[A-Z]+)*", first) if s != "SWEEP-CYCLE"]
        return names[0] if names else "O sweeps, unnamed"
    return re.sub(r"^([CO] other).*", r"\1", k, flags=re.S)


def monday(d):
    return d - dt.timedelta(days=d.weekday())


def admitted(week):
    c = collections.Counter()
    with open(STATS, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if monday(dt.date.fromisoformat(r["date"])) == week:
                c[r["sweep"]] += int(r["ingested"] or 0)
    return c


def table(weeks):
    use = {w: collections.defaultdict(collections.Counter) for w in weeks}
    unpriced = collections.Counter()
    since = dt.datetime.combine(min(weeks), dt.time(8), dt.timezone.utc)
    for proj, is_main, p in ns.transcripts(since):
        first, seen, tools = ns.read(p, unpriced)
        k = process(proj, first, is_main)
        for t, usd in seen.values():
            w = monday(ns.night(t))
            if w in use: use[w][k]["usd"] += usd
        for t, name in tools.values():
            w, call = monday(ns.night(t)), name.split("__")[-1]
            if w in use and "exa" in name.lower() and call in PRICE: use[w][k][call] += 1
    rows = []
    for w in weeks:
        adm = admitted(w)
        for k in set(use[w]) | {s for s in adm if adm[s]}:
            u = use[w][k]
            exa = sum(u[c] * PRICE[c] for c in PRICE)
            rows.append([w.isoformat(), k, f"{u['usd'] / ns.POINT_USD:.2f}", u["agent_run"], u["web_search_exa"],
                         u["web_fetch_exa"], f"{exa:.2f}", adm[k] if k.startswith("SWEEP") else ""])
    rows.sort(key=lambda r: (r[0], -float(r[2])))
    ns.warn(unpriced)
    return rows


def main():
    args = [a for a in sys.argv[1:] if a != "--write"]
    last = monday(ns.night(dt.datetime.now(dt.timezone.utc))) - dt.timedelta(days=7)
    if "--write" not in sys.argv:
        for r in [COLS] + table([monday(dt.date.fromisoformat(args[0])) if args else last]):
            print("{:<11}{:<42}{:>7}{:>11}{:>9}{:>8}{:>8}{:>9}".format(*map(str, r)))
        return 0
    have = set()
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8", newline="") as fh:
            have = {r["week"] for r in csv.DictReader(fh)}
    weeks = [w for w in (FIRST + dt.timedelta(days=7 * i) for i in range((last - FIRST).days // 7 + 1))
             if w.isoformat() not in have]
    if not weeks:
        print("weekly-spend: no whole week owed")
        return 0
    rows = table(weeks)
    new = not os.path.exists(OUT)
    with open(OUT, "a", encoding="utf-8", newline="") as fh:
        out = csv.writer(fh, lineterminator="\n")
        if new: out.writerow(COLS)
        out.writerows(rows)
    print(f"weekly-spend: {len(weeks)} week(s), {len(rows)} rows added to corpus-manage/weekly-spend.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
