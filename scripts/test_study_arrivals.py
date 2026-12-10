#!/usr/bin/env python3
r"""test_study_arrivals.py — `study-arrivals.py fan` never reads an earlier night's answer as tonight's.

    python scripts/test_study_arrivals.py

Housekeeping 244: answer files are named by story, so a story planned again on a later night meets
the file an earlier drafter left. `fan` takes an answer only if it was written after `plan` wrote
`calls.json`. Runs in a scratch folder; nothing under `maturity/` is touched.

Exit: 0 every case passes, 1 one fails.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("study_arrivals", os.path.join(HERE, "study-arrivals.py"))
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)


def run() -> int:
    tmp = tempfile.mkdtemp(prefix="arrivals-test-")
    keep = sa.BATCH
    try:
        sa.BATCH = tmp
        old, new = os.path.join(tmp, "old.json"), os.path.join(tmp, "new.json")
        for f in (old, new):
            with open(f, "w", encoding="utf-8") as fh:
                json.dump({"slug": os.path.basename(f), "studies": {}}, fh)
        calls = os.path.join(tmp, "calls.json")
        with open(calls, "w", encoding="utf-8") as fh:
            json.dump([{"stories": [{"key": "old", "slug": "old", "studies": {}},
                                    {"key": "new", "slug": "new", "studies": {}}]}], fh)
        now = time.time()
        os.utime(old, (now - 86400, now - 86400))   # last night's
        os.utime(calls, (now - 3600, now - 3600))   # tonight's plan
        os.utime(new, (now, now))                   # tonight's answer
        with redirect_stdout(io.StringIO()) as buf:
            got = sa.fan(sa.dt.date.today())
        out = buf.getvalue()
        line = next((ln for ln in out.splitlines() if "older than calls.json" in ln), "")
        ok = got == 0 and "1 answers" in line and "old" in line and "new" not in line
        print(f"  {'ok  ' if ok else 'FAIL'} an answer older than the plan is skipped and named; "
              f"a newer one is read")
        if not ok:
            print("       " + out.replace("\n", "\n       "))
        return 0 if ok else 1
    finally:
        sa.BATCH = keep
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(run())
