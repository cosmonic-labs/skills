# Desktop MCP contract

Each Desktop release updates `contracts/mcp-tools.json` here. Capture the released
server's initialization, tool, resource, and prompt schemas, review the diff with
the product skills, and include it in the shared repository version bump.

This snapshot was copied unchanged from agent-integrations v1.3.1 at commit
`7d4cdeedfcfb4c71a3e297dc0a7444649fc83962`. It identifies Desktop server version
`0.5.31` and contains 36 tools. Its embedded skill descriptions are historical
server output, not the current skill catalog.

The snapshot's comment refers to `scripts/capture-contract.py` in
agent-integrations. Moving that capture workflow to write this public destination
is a downstream migration task. Do not run the old script against the read-only
source checkout. This branch preserves the released snapshot without contacting
a live Desktop instance.

`python3 scripts/lint.py` checks every product skill tool name against the snapshot.
Live server drift and argument-schema tests still belong in the release pipeline.
Base and interface skill files cannot call product MCP tools. This contract is
the deliberate repository-level exception to that skill-shelf rule.
