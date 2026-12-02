#!/usr/bin/env python3
"""test_usage.py — a poll, the day after it, and the reset arithmetic, against temp files."""
import datetime as dt
import json
import os
import tempfile

import usage as u

with tempfile.TemporaryDirectory() as td:
    u.OUT, u.PENDING, u.PRERESET, u.MANIFEST = (os.path.join(td, n) for n in ("u.csv", "p", "r", "m"))

    def sweep(stamp, week):
        with open(u.MANIFEST, "w", encoding="utf-8") as fh:
            json.dump({"usage": {"start": {"time_utc": stamp, "seven_day": week}}}, fh)

    at = lambda s: dt.datetime.strptime(s, u.STAMP)
    sweep("2026-12-04 21:00", 5)
    u.handover(at("2026-12-04 22:30"), 11)
    u.end(at("2026-12-05 00:30"), 14)
    sweep("2026-12-05 21:00", 20)
    u.handover(at("2026-12-05 22:00"), 25)
    u.handover(at("2026-12-05 22:05"), 26)          # a second call adds nothing
    new, day, old = u.rows()
    assert (old["OSINT usage"], old["OSINT time"], old["CORPUS usage"], old["CORPUS time"], old["End"]) \
        == ("6", "1:30", "3", "2:00", "14"), old
    assert (day["Type"], day["Start"], day["CORPUS usage"], day["End"]) == ("Day", "14", "6", "20"), day
    assert (new["Type"], new["OSINT usage"], new["End"]) == ("Poll", "5", ""), new

assert u.used(90, 4) == "~4" and u.used(90, 4, 93) == "7" and u.used(None, 4) == ""
assert u.budget(at("2026-12-02 13:00")) == "84"      # Wednesday
assert u.budget(at("2026-12-04 21:00")) == "14"      # Friday
assert u.budget(at("2026-12-03 21:00")) == "14"      # Thursday after the reset
assert u.budget(at("2026-12-03 18:00")) == "98"
print("test_usage: ok")
