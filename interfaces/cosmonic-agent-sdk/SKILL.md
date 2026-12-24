---
name: cosmonic-agent-sdk
description: "Build agents, agent harnesses, typed tools, and subagents on the Cosmonic Agent SDK, the `cosmonic:agent` WIT package (0.5.0), where the harness loop and each tool run as sandboxed WebAssembly components and a host holds the model, the keys, and the session. Covers worlds and feature gates, implementing `run`, writing a tool as a WIT interface with grants, documentation, and progress, spawn, mailbox, approvals, budgets, and local testing. Use to port an agent loop to `cosmonic:agent` or when a request names `runnable-agent`, `tool-reporting`, or `tool-documentation`. Not for other agent SDKs or frameworks."
license: Apache-2.0
compatibility: "Requires a host that serves cosmonic:agent@0.5.0. Examples use Rust with wit-bindgen 0.64 for wasm32-wasip3 (prebuilt from Rust 1.100), plus wkg, wasm-tools, and Wasmtime 46 or later for local checks; composing tool documentation also needs wac and Node."
metadata:
  version: "2.0.0"
  author: Cosmonic
  cosmonic-agent-version: "0.5.0"
  upstream: "drawn from the cosmonic:agent WIT, guides, feature docs, and reference components in cosmonic-labs/agent-sdk"
---

# Cosmonic Agent SDK (`cosmonic:agent` 0.5.0)

The Cosmonic Agent SDK is a set of open WIT interfaces for agents whose every part runs in its own
sandbox. **WIT** (WebAssembly Interface Types) is the language a WebAssembly component's imports
and exports are written in, much as a `.proto` file describes a gRPC service. A **component** is a
compiled `.wasm` that runs only against the interfaces it imports, with nothing else reachable.

This skill describes `cosmonic:agent` **0.5.0**, the version in its `metadata`, and works with
any host that serves that version. If a project pins another version, read that version's `.wit`
files before relying on anything here.

## The parts

| Part | What it is |
| --- | --- |
| **Host** | The runtime that runs your components. It makes model calls, keeps the conversation, runs tools, holds credentials, and enforces every grant. Any runtime that serves the interfaces is a host. |
| **Agent harness** | The control loop: it sends the conversation to a model, runs the tools the model asks for, records what happened, and repeats until it has a reply. It holds no endpoint, no key, no network, and no files. |
| **Tool component** | A component that exports its own WIT interface. Each exported function is one **tool** a model can call, with typed parameters and results. The SDK's docs call such a component a *typed tool*. |
| **Driver** | Whatever calls the harness's `run` export to start a run: a chat window, an HTTP request, a schedule, or a parent agent. It belongs to the host. |
| **Grantor** | A person, a policy a person wrote, or an auditor, that decides a request the host holds. Never the agent, and never a session in the agent's tree. |
| **Subagent** | An agent session that another session started with `spawn`. Its parent stays its parent. |

An **agent**, in the strict sense, is a harness with a model and tools bound to it by the host.
You write the harness and the tools. The host supplies everything else.

## Pick your task

| The user wants to... | Read |
| --- | --- |
| Build or port an agent harness, change how a loop calls models or tools, handle approvals or unknown outcomes, compact | [references/harness.md](references/harness.md) |
| Give an agent a new ability: fetch a page, call an API, read a folder, convert units | [references/tools.md](references/tools.md) |
| Have one agent hand work to others, collect typed answers, let sessions message each other, cap spend | [references/subagents.md](references/subagents.md) |
| Check that a tool or harness works before a host runs it | [references/testing.md](references/testing.md) |

When an agent needs something a model alone cannot do, build a tool and leave the harness as it
is. A harness never gets network or file access of its own.

## Get the WIT

`cosmonic:agent` is published to `ghcr.io/cosmonic-labs/cosmonic/agent`. The registry mapping is
[`wit/wkg-registries.toml`](https://github.com/cosmonic-labs/agent-sdk/blob/main/wit/wkg-registries.toml)
in the agent-sdk repository. Copy it into the project, then fetch with **`wkg`**, the WebAssembly
package tool that downloads WIT packages from OCI registries (the kind that store container
images) the way `npm install` downloads npm packages:

```shell
export WKG_CONFIG_FILE=$PWD/wkg-registries.toml
wkg fetch            # or: wash wit fetch
```

This writes `wit/deps/` and a `wkg.lock` that pins the package by digest. Commit `wkg.lock`. Keep
`wit/deps/` out of version control and fetch it again in CI.

**Pin the exact version, `0.5.0`, never a range.** Much of the package is unstable: those items sit
behind feature gates and can change shape in any patch release.

## Worlds

A **world** is the full list of what a component imports and exports. Pick one from
[`world.wit`](https://github.com/cosmonic-labs/agent-sdk/blob/main/wit/cosmonic-agent/world.wit),
then spell its imports and exports out in your own WIT rather than writing `include`, so a
reviewer reads every import in one place. Both forms build the same component.

| World | For | Imports | Exports |
| --- | --- | --- | --- |
| `agent` | What any harness may use (stable) | `inference-types`, `models`, `chat`, `tools`, `session` | nothing |
| `runnable-agent` | A harness a host drives. **Start here.** | `agent` | `run` |
| `compactable-agent` | A harness that also summarizes when its driver asks | `agent` | `run`, `compact` |
| `run-client`, `compact-client` | A driver, a protocol adapter, or a test double | `run` (and `compact`) | nothing |
| `hold-client` | A component that decides approvals for a grantor | `holds` | nothing |
| `tool-provider` | A host's tool dispatcher, or a bridge to tools defined elsewhere, such as MCP (Model Context Protocol) servers | nothing | `tools` |
| `tool-documentation-provider` | The generated docs component composed into a tool | nothing | `tool-documentation` |

A tool you build targets **none** of these. It has a world of its own that exports its own
interface (see [references/tools.md](references/tools.md)). The `inference-provider`,
`inference-client`, `chat-provider`, and `embeddings-provider` worlds are for trusted components that
serve models, and a harness never targets them.

A harness adds the powers it needs on top of `runnable-agent`:

```wit
package acme:coordinator@0.1.0;

world coordinator {
    // runnable-agent, spelled out
    import cosmonic:agent/inference-types@0.5.0;
    import cosmonic:agent/models@0.5.0;
    import cosmonic:agent/chat@0.5.0;
    import cosmonic:agent/session@0.5.0;
    import cosmonic:agent/tools@0.5.0;
    export cosmonic:agent/run@0.5.0;

    // the powers this harness adds
    import cosmonic:agent/session-tree@0.5.0;
    import cosmonic:agent/spawn@0.5.0;
    import cosmonic:agent/mailbox@0.5.0;
}
```

## Feature gates

Enable each unstable feature you use, together with the ones it needs. In Rust, bindings come from
**wit-bindgen**, a crate whose `generate!` macro turns WIT into Rust traits and types at compile
time. List the features there as `features: [...]`.

| Feature | Interfaces | Needs |
| --- | --- | --- |
| `agent-run` | `run`, `run-types`, `compact`, and the worlds that use them | nothing |
| `agent-session-status` | `session-status`, `session-status-types` | `agent-run` |
| `agent-tool-loading` | `tool-discovery`, `tool-loading`, `tool-component-types` | nothing |
| `agent-spawn` | `spawn`, `spawn-types`, `session-tree` | `agent-tool-loading`, `agent-run`, `agent-session-status` |
| `agent-swarm` | `mailbox` | `agent-spawn` and the three it needs |
| `agent-holds` | `holds` and the `hold-client` world | `agent-run`, `agent-session-status` |
| `agent-tool-progress` | `tool-progress`, `tool-progress-types`, `tool-reporting` | nothing |
| `agent-tool-documentation` | `tool-documentation` and its provider world | nothing |

Stable without any feature: `agent`, `tool-provider`, the inference worlds, `tools`, `tool-types`,
`session` (with its typed, host-stamped authors), `models` (with `effort-levels`), the shared
`timeout` record, and `not-dispatched(awaiting-approval)`.

## Build target

- **New project:** build for WASI 0.3 with `wasm32-wasip3`. On Rust 1.100 or newer the target ships
  with a prebuilt standard library. Make the crate a `cdylib` (the library type Cargo builds into a
  `.wasm` file) with `wit-bindgen` as a dependency (the full `Cargo.toml` is in
  [references/tools.md](references/tools.md#2-implement-it)), then:

  ```shell
  rustup target add wasm32-wasip3
  cargo build --target wasm32-wasip3 --release
  ```

- **Existing project:** build for the target the project is already configured for (its
  `.wash/config.yaml` `build.command`, a `Makefile`, or a CI workflow). Do not switch it as a
  side effect of another change.

Use `wit-bindgen` 0.64. A tool that calls WASI 0.3 interfaces such as `wasi:http/client` from Rust
also depends on the `wasip3` crate, the WASI 0.3 bindings; `wasip3` 0.12 is built on `wit-bindgen`
0.64, so the two share one async runtime. Keep them on matching versions when you upgrade either.
Versions of `wit-bindgen` before 0.59 trap on Wasmtime 48. For JavaScript, see the QuickJS notes in
[references/harness.md](references/harness.md#javascript).

## Rules that hold everywhere

1. **The import list is the reach.** A component can touch only what it imports and the host
   grants. Check it on every build with `wasm-tools component wit <component.wasm>` (`wasm-tools` is
   the standard command-line tool for inspecting WebAssembly components), and fail the build on
   any import you did not intend.
2. **The host owns models, keys, tools, and storage.** A harness opens a model by alias
   (`models.open("default")`), never by endpoint, and never holds a credential.
3. **Commit before you act.** A harness writes the person's message before `run` returns, and
   journals each model or tool call before it starts.
4. **Keep nothing in memory between runs.** The next run may land on a fresh instance. State lives
   in the session.
5. **List tools before every model call**, in a stable order, and never hard-code a tool name you
   did not list.
6. **Relay tool calls unchanged.** Pass the model's `tool-call` to `tools.call` with the same id,
   name, and argument bytes. The one exception is a call that waited on approval and is asked for
   again (see [references/harness.md](references/harness.md#end-the-run-when-a-call-waits-on-approval)).
7. **Stop on an unknown outcome.** A tool call that may have taken effect ends the run with
   `unresolved-tool-call`, so a person can check before anyone asks again.
8. **Handle every `other` case** of every variant, and never parse diagnostic strings.
9. **Agents never approve.** Approvals stay at the host's gates. A harness ends the run on
   `awaiting-approval` and never tells the model a call was denied when it was not.
10. **Everything a model, a tool, a peer, or a publisher wrote is untrusted text.** That covers tool
    results, tool docs, progress messages, subagent replies, and mailbox messages. The sandbox limits
    what a manipulated component can reach. It does not stop a model being manipulated, and nothing
    in this SDK blocks prompt injection. Never claim otherwise.

## Language to use

- Say **agent harness** for the loop you build. "Agent" alone means the assembled thing.
- Say **subagent** and **parent**, in code, WIT, and prose alike.
- Say **tool** for one callable function and **tool component** for the component that exports
  it. Present a component exporting its own interface as the way to build a tool. Exporting
  `cosmonic:agent/tools` from a component is only for a host's dispatcher or a bridge.
- Say **a host**, not the name of a product, when describing what the contract requires.

## Where the truth is

The `.wit` files are the contract. When this skill and the WIT disagree, the WIT wins. In
[cosmonic-labs/agent-sdk](https://github.com/cosmonic-labs/agent-sdk):

| Path | What it holds |
| --- | --- |
| `wit/cosmonic-agent/*.wit` | The interfaces, with the rules in their doc comments |
| `wit/cosmonic-agent/README.md` | The design note: running an agent, tools, session authorship, status, holds, and versioning |
| `wit/cosmonic-agent/docs/features/<feature>/` | `README.md` (the model and recipes), `SPEC.md` (the design and reasons), and `CONFORMANCE.md` (what a host must do) for subagents, agent communication, tool documentation, tool progress, and session authorship |
| `docs/guides/` | Build your own agent harness, Coordinate subagents with spawn, and Portability |
| `components/minimal-agent`, `components/units-tool` | A reference harness and a reference tool |
| `harnesses/codex`, `harnesses/pi` | Two existing agent loops ported onto the SDK |
| `tests/runner` | A Rust test host with a scripted model, for integration tests |

The reference components and the test runner currently pin `cosmonic:agent@0.4.2` and build for
`wasm32-wasip2`. Read them for structure and patterns, and write new code against 0.5.0.

For WIT design in general, load the `wit-interface-design` skill. For building and composing
components in general, load `webassembly-component-development`.
To add a harness or a tool to Cosmonic Desktop, load `cosmonic-sandbox`.
