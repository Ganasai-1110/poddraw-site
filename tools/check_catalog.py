#!/usr/bin/env python3
"""Sanity check before publishing: right format, enough shows, https only."""
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
shows = d.get("shows", [])
assert d.get("version") == 1, "bad version"
assert d.get("generated"), "missing generated"
assert len(shows) >= 5000, f"too few shows: {len(shows)}"
bad = [s["f"] for s in shows if not s.get("f", "").startswith("https://")]
assert not bad, f"{len(bad)} non-https feeds"
print("ok", d["generated"], len(shows))
