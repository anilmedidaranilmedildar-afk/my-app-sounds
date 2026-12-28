#!/usr/bin/env python3
"""Stops a commit that would change, rename or delete anything already in the repository, except by adding sounds.

Compares the staged files with HEAD. Used by .github/workflows/build-sfx-library.yml before it commits.
"""
import json, subprocess, sys

MAY_CHANGE = {"sfx-library/sounds.json", "sfx-library/build_report.json"}


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout


bad = []
for line in git("diff", "--cached", "--no-renames", "--name-status").splitlines():
    status, path = line.split("\t", 1)
    if status == "A" and path.startswith("sfx-library/") or status == "M" and path in MAY_CHANGE:
        continue
    bad.append(f"{status} {path}")

old = json.loads(git("show", "HEAD:sfx-library/sounds.json"))
new = json.loads(git("show", ":sfx-library/sounds.json"))
if new["sounds"][:len(old["sounds"])] != old["sounds"]:
    bad.append("sounds.json: an existing entry was changed, moved or removed")
if [(c["id"], c["name"]) for c in new["categories"]][:len(old["categories"])] != [(c["id"], c["name"]) for c in old["categories"]]:
    bad.append("sounds.json: an existing category was changed or removed")
if new.get("base_url") != old.get("base_url"):
    bad.append("sounds.json: base_url was changed")

if bad:
    sys.exit("NOT COMMITTED. This build may only add sounds:\n" + "\n".join(bad))
print(f"Add-only check passed: {len(old['sounds'])} sounds kept, {len(new['sounds']) - len(old['sounds'])} added.")
