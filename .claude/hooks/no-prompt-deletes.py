#!/usr/bin/env python3
r"""no-prompt-deletes.py — refuse, never prompt, a deletion Claude Code would stop to ask about.

A PreToolUse hook on Bash and PowerShell, for every session and sub-agent in this tree.

**Why** *(2026-12-01)*: Claude Code's own deletion check asks the user even under
`--dangerously-skip-permissions`, and an unattended cycle then waits for a human. On the night of
30 November a maturity sub-agent ran `rmdir /c/scratch_p` at 02:08 and the cycle sat until Bill
answered at 04:09. Two shapes trigger it: a deletion whose path is outside the working tree, and
one whose path is a shell variable or substitution the check cannot resolve (memory:
never-prompt-bill). This hook denies both before the check runs; a denial is an error the agent
reads and works past, so nothing waits.

**Allowed**: `rm`, `rmdir`, `rd`, `del`, `erase`, `unlink`, `Remove-Item` and its aliases on
literal paths that are relative, or under `C:\CORPUS`, `C:\CORPUS\manage` or Claude's temp
tree (`%TEMP%\claude`). Everything else that deletes is refused with a reason saying so.

Exit 0 always; the decision is the JSON on stdout.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
import tempfile

VERBS = {"rm", "rmdir", "rd", "del", "erase", "unlink", "remove-item", "ri"}
TEMP = os.path.join(tempfile.gettempdir(), "claude")
ROOTS = [r"C:\CORPUS", r"C:\CORPUS\corpus-manage",
         r"C:\OSINT\prepared", r"C:\OSINT\osint-new-queue", TEMP]
DYNAMIC = re.compile(r"[$%`]")


def norm(p: str) -> str:
    """`/c/x/y`, `C:/x/y` or `C:\\x\\y` to `c:\\x\\y`, lower case."""
    p = p.strip("'\"")
    m = re.match(r"^/([a-zA-Z])(/|$)(.*)", p)
    if m:
        p = f"{m.group(1)}:\\{m.group(3)}"
    if p.startswith("~"):
        p = os.path.expanduser(p)
    return os.path.normpath(p.replace("/", "\\")).lower()


def inside(p: str) -> bool:
    n = norm(p)
    return any(n == r.lower() or n.startswith(r.lower().rstrip("\\") + "\\") for r in ROOTS)


def absolute(p: str) -> bool:
    p = p.strip("'\"")
    return bool(re.match(r"^([a-zA-Z]:|/|\\\\|~)", p))


def why(command: str) -> str | None:
    for seg in re.split(r"\|\||&&|[;|\n]", command):
        try:
            words = shlex.split(seg, posix=True)
        except ValueError:
            words = seg.split()
        while words and words[0] in ("sudo", "command", "builtin", "&"):
            words = words[1:]
        if not words or os.path.basename(words[0]).lower() not in VERBS:
            continue
        raw = seg.split(None, 1)[1] if len(seg.split(None, 1)) > 1 else ""
        if DYNAMIC.search(raw):
            return (f"`{seg.strip()}` deletes a path held in a variable, which Claude "
                    "Code stops to ask about even in bypass mode, and an unattended run would wait "
                    "for Bill. Use a literal path, or leave the file: scratch is cleared anyway.")
        for w in words[1:]:
            if w.startswith("-") and not absolute(w):
                continue
            if absolute(w) and not inside(w):
                return (f"`{seg.strip()}` deletes outside C:\\CORPUS, the share and the scratchpad, "
                        "which Claude Code stops to ask about even in bypass mode, and an "
                        "unattended run would wait for Bill. Leave it, and work in the scratchpad.")
    return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    reason = why(command)
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
