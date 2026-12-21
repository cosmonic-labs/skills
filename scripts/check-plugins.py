#!/usr/bin/env python3
"""Run the installed Claude CLI against the marketplace's explicit plugin roots."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2 or sys.argv[1] not in {"validate", "eval"}:
    sys.exit("Usage: python3 scripts/check-plugins.py validate|eval")
mode = sys.argv[1]
marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
targets = [(entry["name"], ROOT / entry["source"]) for entry in marketplace["plugins"]]
if mode == "validate":
    targets.insert(0, ("marketplace", ROOT))
failed = []
for name, path in targets:
    command = ["claude", "plugin", mode, str(path)]
    if mode == "validate":
        command += ["--strict"]
    else:
        command += ["--ablation", "none", "--runs", "1", "--threshold", "1",
                    "--trust-plugin", "--no-publish", "--output-dir",
                    str(ROOT / ".eval-results" / name)]
    print(f"\n{name}: claude plugin {mode} {path.relative_to(ROOT)}", flush=True)
    result = subprocess.run(command, cwd=ROOT, check=False)
    print(f"{name}: exit {result.returncode}", flush=True)
    if result.returncode:
        failed.append(name)
if failed:
    sys.exit(f"{mode} failed: {', '.join(failed)}")
print(f"{mode} passed for all {len(targets)} targets")
