"""Where the node tests find node.

Node is not installed on this machine, so the four tests that run the page's own
JavaScript (catalogue first screen, catalogue export, title index, alerts Worker)
skipped every night from August to 2026-12-12. A portable Node lives in the
gitignored `.tools/node/` at the repo root; node on PATH wins if there is one.
`NODE` is None when neither exists, and the tests skip as before.
"""
from __future__ import annotations
import shutil
from pathlib import Path

_PORTABLE = Path(__file__).resolve().parent.parent / ".tools" / "node" / "node.exe"

NODE: str | None = shutil.which("node") or (str(_PORTABLE) if _PORTABLE.is_file() else None)
