#!/usr/bin/env python3
"""Bump VERSION, the marketplace, every plugin manifest, and every skill metadata.version together."""

import json
import re
import sys

from lint import ROOT, SEMVER, files, frontmatter

if len(sys.argv) != 2 or not SEMVER.fullmatch(sys.argv[1]):
    sys.exit("Usage: python3 scripts/bump-version.py X.Y.Z")
version = sys.argv[1]
previous = (ROOT / "VERSION").read_text().strip()
if tuple(map(int, version.split("."))) <= tuple(map(int, previous.split("."))):
    sys.exit("The new version must be greater than VERSION.")

updates = {}
for path in files(ROOT):
    if path.name in {"plugin.json", "marketplace.json"}:
        data = json.loads(path.read_text())
        data["version"] = version
        updates[path] = json.dumps(data, indent=2) + "\n"
    elif path.name == "SKILL.md" and "version" in frontmatter(path).get("metadata", {}):
        # Preserve skill prose and YAML layout. Only edit the metadata mapping.
        text = path.read_text()
        opening, head, body = text.split("---", 2)
        head, count = re.subn(r'^  version:.*$', f'  version: "{version}"', head, flags=re.M)
        if count != 1:
            sys.exit(f"Cannot locate metadata.version in {path}; no files changed.")
        updates[path] = opening + "---" + head + "---" + body
updates[ROOT / "VERSION"] = version + "\n"
for path, text in updates.items():
    path.write_text(text)
print(f"Updated {len(updates)} files to {version}. Run python3 scripts/lint.py next.")
