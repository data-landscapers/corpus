#!/usr/bin/env python3
r"""close-apps.py — free the laptop's memory at the start of the night's poll.

*(Bill, 2026-12-02.)* On 2026-12-02 the render's catalogue step crashed when memory ran
short with two Claude Code sessions, the Claude desktop app, Obsidian and Dropbox open.
`poll-loop.py` runs this once a night, on the window's first tick, before any tab of its own
is open.

- **Claude Code** (the CLI's `claude.exe`): every session is ended, except any in this
  process's own ancestry. A session's transcript is on disk, so `/resume` brings it back.
- **The Claude desktop app** (also `claude.exe`, from `WindowsApps`): ended outright, every
  process of it *(Bill, 2026-12-02)*.
- **Obsidian, Excel and Word**: asked to close, as the window's close button would, then
  ended after `GRACE` seconds. Obsidian saves as it types. **Excel or Word still open then is
  holding unsaved changes on its save prompt, and ending it discards them** *(Bill,
  2026-12-02: force them too)*; the line names each one forced, and Office's AutoRecover may
  hold a copy.

    python scripts/close-apps.py            # close them
    python scripts/close-apps.py --dry-run  # say what it would close; touch nothing

Prints one line. Exit 0 always: a failure to close something is reported, never a stop.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

GRACE = 30
FORCE = ["claude.exe", "claude-desktop"]     # ended outright
POLITE_THEN_FORCE = ["Obsidian.exe", "EXCEL.EXE", "WINWORD.EXE"]   # asked, then ended
OFFICE = ["EXCEL.EXE", "WINWORD.EXE"]   # forced only when holding unsaved work
LABEL = {"claude.exe": "Claude Code", "claude-desktop": "Claude desktop", "Obsidian.exe": "Obsidian",
         "EXCEL.EXE": "Excel", "WINWORD.EXE": "Word"}


def ps(command: str) -> str:
    p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return p.stdout.strip()


def processes() -> list[dict]:
    out = ps("Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,ExecutablePath "
             "| ConvertTo-Json -Compress")
    every = json.loads(out) if out else []
    every = every if isinstance(every, list) else [every]
    wanted = {n.lower() for n in FORCE + POLITE_THEN_FORCE}
    # This process's ancestry: never end the chain the poll itself runs under.
    parent = {p["ProcessId"]: p["ParentProcessId"] for p in every}
    mine, pid = set(), os.getpid()
    while pid and pid not in mine:
        mine.add(pid)
        pid = parent.get(pid)
    found = [p for p in every if (p["Name"] or "").lower() in wanted and p["ProcessId"] not in mine]
    for p in found:  # the desktop app is claude.exe too: told apart by where it is installed
        if "\\windowsapps\\" in (p.get("ExecutablePath") or "").lower():
            p["Name"] = "claude-desktop"
    return found


def alive(pids: list[int]) -> list[int]:
    if not pids:
        return []
    out = ps("Get-Process -Id " + ",".join(map(str, pids)) +
             " -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id")
    return [int(x) for x in out.split() if x.isdigit()]


def ask(pids: list[int]) -> None:
    """Close the main window, as the close button does; the app decides whether to go."""
    if pids:
        ps("Get-Process -Id " + ",".join(map(str, pids)) +
           " -ErrorAction SilentlyContinue | ForEach-Object { [void]$_.CloseMainWindow() }")


def end(pids: list[int]) -> None:
    for pid in pids:
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Close memory-heavy apps before the night's poll.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        found = processes()
    except Exception as exc:  # noqa: BLE001 - a report, never a stop
        print(f"close-apps: could not list processes ({exc})")
        return 0
    by = {}
    for p in found:
        key = next(n for n in LABEL if n.lower() == p["Name"].lower())
        by.setdefault(key, []).append(p["ProcessId"])
    if not by:
        print("close-apps: nothing open")
        return 0
    if args.dry_run:
        print("close-apps (dry run): would close " +
              ", ".join(f"{LABEL[k]} ({len(v)})" for k, v in by.items()))
        return 0

    force = [pid for n in FORCE for pid in by.get(n, [])]
    end(force)
    asked = [pid for n in POLITE_THEN_FORCE for pid in by.get(n, [])]
    ask(asked)
    if asked:
        time.sleep(GRACE)
    held = {n: alive(by.get(n, [])) for n in POLITE_THEN_FORCE}
    end([pid for pids in held.values() for pid in pids])

    line = "close-apps: closed " + ", ".join(f"{LABEL[k]} ({len(v)})" for k, v in by.items())
    lost = [LABEL[n] for n in OFFICE if held.get(n)]
    if lost:
        line += " · forced with unsaved work: " + ", ".join(lost)
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
