# Desktop MCP contract

Each Desktop release updates `contracts/mcp-tools.json` here. Capture the released
server's initialization, tool, resource, and prompt schemas, review the diff with
the product skills, and include it in the shared repository version bump.

The current snapshot is the contract that shipped with the released v1.3.1 skill
family. It identifies Desktop server version `0.5.31` and contains 36 tools. Its
embedded skill descriptions are historical server output, not the current skill
catalog. The next Desktop release replaces it.

The snapshot's `$comment` names the capture script from the previous build
system. Until that capture writes here, a maintainer captures the released
server's surface and commits it with the release.

`python3 scripts/lint.py` checks every product skill tool name against the snapshot.
Live server drift and argument-schema tests still belong in the release pipeline.
Base and interface skill files cannot call product MCP tools. This contract is
the deliberate repository-level exception to that skill-shelf rule.
