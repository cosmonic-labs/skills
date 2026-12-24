# Agent harnesses and typed tools (Cosmonic Agent SDK)

Two kinds of project are built for **agents** rather than for people calling a URL:

- An **agent harness** is the code that runs an agent's loop: it takes a person's message, calls
  a model, runs the tools the model asks for, and repeats until the model answers. Template
  `rust-agent`.
- A **typed tool** is one capability an agent can call: a component that exports its own WIT
  interface, where each exported function is one tool. Template `rust-tool`.

Both are built on the Cosmonic Agent SDK, the `cosmonic:agent` WIT package (public at
<https://github.com/cosmonic-labs/agent-sdk>). Desktop 0.5.35 serves `cosmonic:agent` **0.5.0** and
still runs harnesses built on 0.4.x. The `cosmonic-agent-sdk` skill holds the host-neutral detail
at 0.5.0: worlds and feature gates, implementing `run`, the rules a tool's WIT follows, grants, and
local testing. Load it for that, and use this page for what Desktop adds: its scaffolds, its
checks, and how the person adds the result. **Neither is a workload.** Desktop runs an agent
harness only inside an agent session it builds itself, and loads a typed tool into a session from
its tool catalog. So the usual loop changes at the end: there is no dev loop, no Workload to apply,
and no URL to hand back. The last step is asking the person to add the result, which they do in
Desktop.

**Jump to:** [which one](#which-one) · [agent harness](#agent-harness-rust-agent) ·
[typed tool](#typed-tool-rust-tool) · [ask the person to add it](#ask-the-person-to-add-it) ·
[gotchas](#gotchas)

## Which one

| The user asks for… | Template |
|---|---|
| An agent itself: "build me an agent that answers like a ship's navigator", "an agent that reviews my PRs", "my own agent harness", anything naming the Agent SDK or `cosmonic:agent` | `rust-agent` |
| One capability an agent can use: "build a tool that converts temperatures", "a tool which looks up time zones", "a typed tool" | `rust-tool` |
| Tools for an outside assistant (Claude, ChatGPT, Cursor), a "tool server", an existing app's API exposed as tools | **not these**: `rust-mcp` (`references/mcp-servers.md`) |

When an agent needs something it cannot do with a model alone (fetch a page, read a file, call an
API), build that as a typed tool and keep the harness as it is. The harness never gets network or
file access of its own.

## Agent harness (`rust-agent`)

The scaffold is `components/minimal-agent` from agent-sdk: about 2,000 lines of Rust that build
to a ~330 KB component. It imports the model (by the alias `default`), the tools the session
grants and the session store, and exports `cosmonic:agent/run`, which only Desktop calls. In
Desktop 0.5.35 its world pins `cosmonic:agent@0.4.2`, which Desktop still runs, so a change to what
the agent says or does needs no version change. A harness written against 0.5.0 targets the
`runnable-agent` world (see `cosmonic-agent-sdk`, `references/harness.md`) and keeps to the rules
below.

**What to edit**

- `SYSTEM_PROMPT` in `src/conversation.rs`: the instruction the model gets on every run. A
  persona ("answer like a ship's navigator") or a job description goes here, and for most
  requests it is the only change needed.
- `src/turn.rs`: the loop (call the model, run tool calls, repeat; stops after eight model calls
  by default). Change it only when the request is about how the agent works, not what it says.
- Leave `wit/world.wit`, `wit/deps/`, and `wkg.lock` alone.

**The rules it must keep**

- **Import no network and no files.** Desktop checks the harness's imports against an allowlist
  when it is added and refuses one that imports outgoing HTTP (`wasi:http/client`), sockets or
  the filesystem. Do not add crates that pull those in (`reqwest`, `std::fs`, `std::net`). The
  allowlist is the `cosmonic:agent` model, tools, and session interfaces (`inference-types`,
  `models`, `chat`, `tools`, and `session`, plus the type-only `tool-types` and `run-types`), all
  at one version, 0.4.x or 0.5.x, then `wasi:clocks`, `wasi:random`, and the `wasi:cli`/`wasi:io`
  0.2 imports Rust's standard library brings in.
- **Keep to the `runnable-agent` imports.** At 0.5.0, Desktop admits no other `cosmonic:agent`
  import in a harness, so one that imports `spawn`, `session-tree`, `mailbox`, `tool-loading`,
  `tool-discovery`, `tool-progress`, or `holds` is refused. A session can offer subagents and tool
  discovery to the model as tools, so a harness needs no code for them.
- **Build for `wasm32-wasip2`.** Desktop admits `wasi:cli` imports only at 0.2. A `wasm32-wasip3`
  build imports `wasi:cli` at 0.3 and is refused, even though `cosmonic-agent-sdk` suggests that
  target for new projects on other hosts.
- **Export `cosmonic:agent/run` exactly once**, and nothing else except an optional
  `cosmonic:agent/compact` and one `wasi:http/handler`.
- It names no model endpoint and holds no API key. The session decides the model.

**Build**

```bash
cargo build --target wasm32-wasip2 --release
# component: target/wasm32-wasip2/release/<name_underscore>.wasm
cargo test    # the parts of a run that need no host
```

`wit/deps/` ships with the scaffold, so the build needs no registry access. To fetch it again,
from the project: `WKG_CONFIG_FILE=$PWD/wkg-registries.toml wash wit fetch` (the variable tells
`wash` that `cosmonic:*` packages live under `ghcr.io/cosmonic-labs/`). A project not scaffolded
by Desktop (cloned from agent-sdk) builds with
`WKG_CONFIG_FILE=$PWD/../../wit/wkg-registries.toml wash build` instead.

**Push**

`cosmonic_project_publish(project_id, reference="<NAME>:0.1.0", confirm=true)` builds if needed,
pushes to the built-in registry (`oci.localhost:8200/apps/<NAME>:0.1.0`), and returns the image
pinned by digest. Its notes say the draft is not for applying; do not apply it. By hand:
`wash oci push --insecure oci.localhost:8200/apps/<NAME>:0.1.0 <component>.wasm`.

## Typed tool (`rust-tool`)

The scaffold is `components/units-tool` from agent-sdk: a temperature converter whose whole
interface is `wit/units.wit`. Replace the example with the user's tool: rename the package,
interface and world in the WIT, and update `src/lib.rs` (the `generate!` world and the `use
bindings::exports::<ns>::<pkg>::<iface>` path) to match.

**The rules a typed tool's WIT must follow.** The host builds the model's view of the tool from
the WIT, so follow the tool rules in `cosmonic-agent-sdk` (`references/tools.md`, step 1): each
exported function is one tool, its doc comment (`///`) says what it does and when to use it, it
takes one record whose field comments describe the arguments, it uses real types rather than a
`string` of JSON, and it returns a `result` whose `err` tells the model what to change. Desktop
adds:

- **The world sets what the tool can access.** A world that imports nothing can access nothing. A tool that calls a
  web API imports `wasi:http/client@0.3.0`, and one that reads a folder imports
  `wasi:filesystem`; Desktop then decides which hosts or folder those imports can touch when the
  tool is added. Import only what the tool needs.
- Export nothing from `cosmonic:agent`, and do not name the interface `tool` (Desktop refuses an
  interface by that name).
- **Leave out progress reporting.** Desktop 0.5.35 does not serve `cosmonic:agent/tool-reporting`
  (0.5.0's tool progress), so it refuses a tool that imports it.
- Rust's standard-library `wasi:cli` imports (`stdin` and the terminal interfaces) need no grant on
  Desktop, so a tool asks only for hosts and a folder.

**Build the component and its WIT package.** A built component keeps its types but not its doc
comments, so the descriptions travel in a separate WIT package built from the same `wit/`:

```bash
cargo build --target wasm32-wasip2 --release
wasm-tools component wit wit --wasm -o <NAME>-wit.wasm
# without wasm-tools: wash wit build --output-file <NAME>-wit.wasm
```

**Push both**, and note each digest:

```bash
# the component (or cosmonic_project_publish with reference="tools/<NAME>:0.1.0", confirm=true)
wash oci push -o json --insecure oci.localhost:8200/tools/<NAME>:0.1.0 \
  target/wasm32-wasip2/release/<name_underscore>.wasm
# the WIT package
wash oci push -o json --insecure oci.localhost:8200/tools/wit/<NAME>:0.1.0 <NAME>-wit.wasm
```

Do not edit Desktop's tool catalog file (`toolsets.yaml`) yourself: Desktop manages it, and the
person adds a tool in Desktop (below).

## Ask the person to add it

Only the person adds an agent or a tool, in Desktop, after reviewing what it can access. You file a
request; Desktop shows it to them; nothing is added until they select **Add**. You cannot approve
a request, and there is no setting that skips the review.

**An agent harness:**

```text
cosmonic_agent_add_request(image="oci.localhost:8200/apps/<NAME>:0.1.0@sha256:…",
                           name="<Display name>", project_id="<id>")
```

**A typed tool:**

```text
cosmonic_tool_add_request(image="oci.localhost:8200/tools/<NAME>:0.1.0@sha256:…",
                          wit="oci.localhost:8200/tools/wit/<NAME>:0.1.0@sha256:…",
                          name="<name>", title="<Title>", summary="<one sentence>",
                          hosts=[], folder=false, project_id="<id>")
```

- `image` (and `wit`) must be pinned by digest: the person reviews those exact bytes. Use the
  digest `cosmonic_project_publish` or `wash oci push -o json` returned.
- A tool's `name` is 1 to 32 lowercase letters, digits, or `-`. `hosts` lists only the hosts it
  calls (empty for a tool that imports no network); `folder=true` only for a tool that imports
  `wasi:filesystem`. These are what you say it needs: the person sees them and decides.
- An agent takes no `hosts`, `folder`, or `wit`: a harness gets no network or files of its own.

The call returns a request `id` with `state: "pending"`. Then **end your turn** and tell the person
in plain words: "Cosmonic Desktop is showing a **Waiting for you** card (bottom right). Select
**Review**, check what it imports and what it can access, then select **Add agent** (or **Add tool**)."

Desktop runs the same checks as its manual dialogs: an agent's imports against the allowlist
above, a tool's preview of what it can access and the tool definitions an agent receives. When it
refuses, the person sees why and can **Decline**, which records Desktop's reason.

Read the outcome later with `cosmonic_add_request_status(id)`:

| `state` | Meaning | Next |
|---|---|---|
| `pending` | The person has not answered yet. | Wait; do not file it again. |
| `added` | Added; `addedAs` is the name it was added under. | An agent: start a session with it in **Agents**. A tool: it appears in **Add tools yourself…** when a session starts. |
| `declined` | Not added; `note` says why. | When the note starts "Desktop's check refused it", fix what it names, push with a new tag, and file a new request. When it says the person declined it, stop: tell the user, and file again only if they ask. |
| `replaced` | Only on a request an older Desktop answered: a newer request with the same name took its place. | Follow the newer request. |

Filing the same request twice returns the one already waiting. A different request with the same
name (a rebuild) waits beside the earlier one and changes nothing about it: the person sees both
and picks. So file a rebuild only when it is needed, and tell the user which one to add.

A request only ever adds something new. To change an agent or tool that is **already added**, do
not file a request: push with a new tag and tell the person to update the agent's image in
**Settings → Sandboxed agents**, or to remove the tool in **Settings → Tools** and add the new
version (a request under the same tool name is refused while the old one is there).

### When the request tools are missing (older Desktop)

If `cosmonic_agent_add_request` is not in your tool list, Desktop predates requests and the person
adds the result by hand. End your turn by handing them the exact values.

**An agent harness:**

1. Open **Agents**, select the agent chooser (the **Agent:** button, which shows the current
   agent's name), then **Add a new agent…**.
2. Enter a **Name** and, as the **Image**, the reference you pushed
   (`oci.localhost:8200/apps/<NAME>:0.1.0`, or the digest-pinned one publish returned). Select
   **Check and save**. Desktop reads the image's imports and exports and refuses it with the
   reason if it breaks the rules above.
3. Start a session with it and send a message. The model is the session's choice (a local Ollama
   by default); tool calling needs a model that supports it.

After a change, push with a new tag (`0.1.1`, …) and update the image in **Settings → Sandboxed
agents**.

**A typed tool:**

1. Open **Settings → Tools** and select **Add a tool**. Choose **Image**.
2. **Image reference**: the component, pinned by digest
   (`oci.localhost:8200/tools/<NAME>:0.1.0@sha256:…`; a tag alone is refused).
3. **WIT package**: the WIT package, pinned the same way
   (`oci.localhost:8200/tools/wit/<NAME>:0.1.0@sha256:…`). Optional, but without it the agent sees
   each function by its name alone. Desktop refuses a package that does not describe the
   component's interface.
4. **Hosts it may reach**: empty for a tool that imports no network; otherwise only the hosts it
   calls (`api.example.com`). Tick **It reads a folder you choose for each session** only for a
   tool that imports `wasi:filesystem`.
5. Optionally a **Name** (lowercase, digits, and `-`, up to 32) and **Title**. Select **Review**,
   read the tool definitions the agent will receive, then **Add tool**.

The **Component file** source takes the built `.wasm` by its full path instead of an image; the
WIT package is still an image reference. The tool then appears in **Add tools yourself…** when a
session starts, and an agent finds it with **Let the agent find tools** on.

## Gotchas

- **`cosmonic_dev_start` refuses the project** ("this component is an agent harness" / "a typed
  tool"): expected. Build with `cargo build` and push; there is nothing for the dev loop to run.
- **A request comes back `declined` with "It imports …"**, or **Check and save refuses the agent
  with it**: a dependency pulled in a network,
  socket or filesystem import. `wasm-tools component wit <component>.wasm` lists the imports;
  remove the crate or move that work into a typed tool. When it names `wasi:cli/...@0.3.0`, the
  harness was built for `wasm32-wasip3`: build it for `wasm32-wasip2`. When it names a
  `cosmonic:agent` interface such as `spawn` or `tool-progress`, remove that import.
- **The agent never calls the tool**: the model may not support tool calling, the session may
  not have the tool added, or the doc comment does not say when to use it.
- **The tool shows no descriptions**: the WIT package was not given, or was built from a
  different `wit/` than the component. Rebuild both from the same source and push both again.
- **A change does not show up**: a re-used tag. Push with a new tag; then a new request if the
  first was never added, else the update steps under [ask the person to add it](#ask-the-person-to-add-it).
- Never tell the user the sandbox stops prompt injection. It limits what a harness or tool can
  access; it does not make what a model reads trustworthy.
