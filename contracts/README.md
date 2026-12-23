# Desktop MCP contract

`mcp-tools.json` is a snapshot of the tools, resources, and prompts that Cosmonic
Desktop's `cosmonic` MCP server exposes. It identifies Desktop server version
`0.5.31` and lists 36 tools. The skill descriptions embedded in it are not this
repository's skill catalog.

`scripts/lint.py` uses the snapshot to check that every `cosmonic_*` tool name in a
product skill exists on the server. WebAssembly, brand, and interface skills cannot
name product MCP tools at all, so this contract is the one place outside
`products/` where those names appear.

The snapshot changes when a Desktop release changes the server's surface, in the
same pull request as any product skill updates that depend on it.
