#!/usr/bin/env python3
"""The rewriting half of rewire-slug.py, on strings."""
import importlib.util
import os
import sys

spec = importlib.util.spec_from_file_location(
    "rw", os.path.join(os.path.dirname(os.path.abspath(__file__)), "rewire-slug.py"))
rw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rw)
O, N = "2026-01-01-old", "2025-02-02-new"
CASES = [
    ("x.csv", f"{O}-more,{O}\r\n", f"{O}-more,{N}\r\n"),
    ("x.csv", f"a,{N}|2024-01-01-z|{O},b", f"a,{N}|2024-01-01-z,b"),
    ("x.csv", f"a,{O}; {N},b", f"a,{N},b"),
    ("considered.txt", f"a\n{O}\n{N}\n", f"a\n{N}\n"),
    ("p.md", f"sources: [[{N}], [b], [{O}]]\nsee ([[{O}]])\n", f"sources: [[{N}], [b]]\nsee ([[{N}]])\n"),
    ("p.md", f"path raw/2026/{O}.md", f"path raw/2025/{N}.md"),
]
bad = [(c, got) for c in CASES if (got := rw.rewrite(c[1].encode(), O, N, c[0]).decode()) != c[2]]
for c, got in bad:
    print("FAIL", c, "->", repr(got))
print(f"{len(CASES) - len(bad)} of {len(CASES)} pass")
sys.exit(bool(bad))
