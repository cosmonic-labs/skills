# Build an agent harness

An **agent harness** is the loop at the center of an agent: it sends the conversation to a model,
runs the tools the model asks for, records what happened, and repeats until it has a reply. You
write only the loop. The host makes the model calls, holds the keys, runs the tools, and keeps the
session.

Sources: `docs/guides/building-a-harness.md`, `docs/guides/portability.md`,
`wit/cosmonic-agent/README.md` (Running an agent), `run.wit`, `run-types.wit`, `session.wit`,
`tools.wit`, `chat.wit`, `models.wit`, `compact.wit`, and `components/minimal-agent/src/`.

Paths are in [cosmonic-labs/agent-sdk](https://github.com/cosmonic-labs/agent-sdk) at the release this skill describes. A bare `.wit` file name is in `wit/cosmonic-agent/`.

## 1. Declare the world

Target `runnable-agent`, spelled out in your own WIT:

```wit
package acme:my-agent@0.1.0;

world my-agent {
    import cosmonic:agent/inference-types@0.5.0;
    import cosmonic:agent/models@0.5.0;
    import cosmonic:agent/chat@0.5.0;
    import cosmonic:agent/session@0.5.0;
    import cosmonic:agent/tools@0.5.0;

    export cosmonic:agent/run@0.5.0;
}
```

Add `export cosmonic:agent/compact@0.5.0;` once you summarize on request (step 6). Add
`import cosmonic:agent/tool-progress@0.5.0;` only if the harness shows tool progress to a person
(step 7). Powers such as `spawn` are in [subagents.md](subagents.md).

`run`, `run-types`, and `compact` are behind `agent-run`. Set the crate up as a `cdylib` with
`wit-bindgen` 0.64, using the `Cargo.toml` in [tools.md](tools.md#2-implement-it) step 2 with your
own package name. Fetch the WIT into `wit/deps/` (see Get the WIT in `SKILL.md`), put your world in
`wit/`, and generate the bindings:

```rust
wit_bindgen::generate!({
    path: "wit",
    world: "my-agent",
    features: ["agent-run"],
    generate_all,
});
```

Built for `wasm32-wasip3`, a harness carries the same standard-library imports as a tool, including
`wasi:cli/stdin` and the terminal interfaces ([tools.md](tools.md#3-build-it-and-check-its-reach)
step 3 says why, and step 4 which grants they need). If you copy
`harnesses/shared/scripts/check-harness.mjs` as your import allowlist, add `types` to its `wasi:cli`
pattern: WASI 0.3 adds the type-only `wasi:cli/types`, which the script does not list yet.

Source: `docs/guides/building-a-harness.md` sections 1 and 7, adapted from 0.4.2 to 0.5.0 imports.

## 2. Implement `run`

```wit
run: async func(message: user-message, options: run-options) -> result<started-run, start-error>;
```

`run` returns quickly. Once the person's message is committed, it hands back a stream of
`run-event`s and a future for the outcome, and keeps working in a spawned task. The stream closes
before the future resolves. See `components/minimal-agent/src/run.rs` for the shape.

**Validate before writing anything.** Refuse with `invalid-input` an empty message, a `run-id`
outside 1 to 124 bytes, a `schema` that is not JSON, and anything else you cannot honor. A refusal
(`busy`, `duplicate`, `invalid-input`, `unavailable`, `other`) writes nothing.

**Accept in this order:**

1. Take the lock: one run at a time per session. Return `busy` if one is running. The driver holds
   the real lock; yours is a backstop.
2. Read the session with `session.current()`, and close any ops a crashed run left open (step 5).
3. Commit the person's `agent.step.v1` and an `agent.run.v1` entry (`{"run": "<run-id>"}`) under
   the commit id `run:<run-id>`. If the session already holds that commit id, return `duplicate`.

**While the loop runs,** stream a `step` event for each message the run adds, `counts` after each
model call, and `plan` when the plan changes. Stop when the driver drops the event stream: a failed
write tells you. **To end,** write `agent.run-result.v1` in the commit that ends the run, then
resolve the outcome.

`run-options` carries `run-id`, `instructions`, `schema`, `max-steps`, `max-total-tokens`,
`max-duration`, `effort`, and `trace-parent`. The harness enforces the three limits so it can end
with a reply. `finish` says how a run that replied ended: `done`, `input-required`, `max-steps`,
`max-total-tokens`, `max-duration`, `refusal`, `content-filter`, `awaiting-approval`, or `other`.

Source: `run.wit`, `run-types.wit`, `docs/guides/building-a-harness.md` section 2.

## 3. Call the model

Open the model by alias. The host decides what the alias means for this workload:

```rust
let model = models::open("default".to_string()).await?;
let described = models::describe("default".to_string()).await?; // context-length, effort-levels, response-formats
```

`chat` takes the messages as a stream you write while the call is pending, plus a future that says
the conversation is complete (see `components/minimal-agent/src/model.rs`). On every call:

- **Drain the chunks before awaiting the outcome.** Dropping the chunk stream cancels generation.
- **Tell the error kinds apart.** Before acceptance it is a `request-error` (such as
  `context-length-exceeded`); after, a `generation-error`. A `timed-out` case carries a `timeout`
  record (`timeout-ms` and an optional `hint` for how to retry within it).
- **Continue on `pause-turn`:** append the reply and call again.
- **Pass the run's `effort` and `trace-parent`** in `chat-options`. Send the run's `effort` as it
  is, even when the model description's `effort-levels` is empty or does not list it. The list is
  empty when the provider knows no levels, or when `supported-options` is known and lacks `effort`,
  so an empty list alone does not mean the model takes no effort setting, and an unlisted level may
  still be sent. The provider then follows your `on-unrepresentable` policy: under `adapt` it adapts
  the request (mapping the level, or ignoring the option) and reports each change, and under
  `refuse` it refuses and says what it could not represent. When the run sets no `effort`, the
  choice is yours: pick from `effort-levels`, or send none when the list is empty.
- **Record the call:** commit `agent.op.v1` (`target: "model"`, a fresh op id) before it, and
  `agent.op-result.v1` after.

**When `run-options.schema` is set,** the driver wants a typed answer. If `describe` lists
`json-schema` in `response-formats`, send the schema as `chat-options.response-format`. Otherwise
put it, minified, in the instructions once. Never both. Return what the model answered: strip a
code fence, return it as `structured` if it parses, and if it does not, end `done` with the reply
and no structured value. The driver validates, and a parent can ask for a correction. A `refusal`
or `content-filter` finish carries no structured value. Shared Rust helpers:
`harnesses/shared/rust/structured.rs`.

Source: `chat.wit`, `models.wit`, `docs/guides/building-a-harness.md` section 3.

## 4. Call tools

**List before every model call that offers tools.** A host can add or remove a tool mid-run, for
example when the model calls the host's own `load_tools`. `tools.list` is cheap. If the first
listing fails, record an `error` step and carry on without tools; never read a failure as "no
tools". If a later listing fails, keep the tools the run had.

**Keep the order stable** so a provider's prompt cache still matches: a tool still listed keeps its
place and takes its newest definition, a new tool goes at the end, and a removed tool drops out.
Match by name. See `harnesses/shared/rust/tool_list.rs` and `harnesses/shared/js/tool-list.ts`.

`tools.list` returns `tool-types.tool-def`; the model takes `inference-types.tool-def`, which drops
`annotations` and `version`. Keep `annotations.read-only` for step 5.

**Relay each call exactly as it came** and record its arguments as the op's `rawArguments`. Never
parse or rebuild them. A `json` argument is checked by the host against the tool's schema; a `text`
argument (for a `grammar` or `text` tool) is raw text, never JSON.

**Journal around every dispatch,** op before the call, result after:

| `tools.call` result | `agent.op-result.v1` outcome | What the model reads |
| --- | --- | --- |
| `ok`, `is-error: false` | `succeeded` | The output |
| `ok`, `is-error: true` | `failed` | The output, as a result it can react to |
| `not-dispatched(awaiting-approval)` | `cancelled`, with `awaitingApproval` set to the id | That the call has not run and waits on approval. Then end the run |
| `not-dispatched(...)`, any other case | `cancelled` | Why it did not run |
| `outcome-unknown(...)` | `unresolved` | See step 5 |

The harness never sees how a tool was built. Whether the host dispatches to a tool component or a
bridge, the harness lists `tool-def`s and relays `tool-call`s.

### End the run when a call waits on approval

`not-dispatched(awaiting-approval)` means a grantor was asked and has not decided, and the host will
not hold the call for the rest of this run. Nothing ran, and it is not a refusal.

1. Close the op `cancelled` with `awaitingApproval` set to the carried id. Never parse it or show it
   to the model.
2. Give the model a result saying the call has not run and waits on approval.
3. Let calls already dispatched finish and record them. Start nothing new. Give each call you did
   not start a "not called" result.
4. Make no further model call. End with `finish` `awaiting-approval`. If another call is
   unresolved, fail with `unresolved-tool-call` instead; a cancelled run still resolves `cancelled`.

In a later run the model asks for the call again under a new id. The host matches it to the pending
request by tool, grants, and **argument bytes**. When the new call is the recorded one written again
(same tool, same thing, differing only in detail such as member order or spacing), send the recorded
`rawArguments` instead of the model's, once, for the oldest match. A call that changes what is done
goes as the model wrote it. Never re-send the call yourself at the start of a run.

Source: `tools.wit` (Held calls), `docs/guides/building-a-harness.md` section 4.

## 5. Unknown outcomes, timeouts, and restarts

`outcome-unknown` means the call may have taken effect: the email may have gone out. The session
rules in `session.wit` forbid advancing state past an unresolved op, and forbid a new id to get
around one. So the harness records the op `unresolved`, makes no further model or tool call, and
fails with `run-error.unresolved-tool-call` naming the call.

**One allowed exception:** after `outcome-unknown(timed-out)` from a tool whose `read-only`
annotation is `true` (every tool of that name, if several), a harness may close the op `failed`,
give the model the timeout text, and continue. The annotation is the publisher's claim. If you want
no trade-off, fail on every unknown outcome.

**Word the timeout** from the `timeout.hint` when present, otherwise in your own words: do not repeat
the same call; ask for less in one call. Reusable text: `tool_timed_out` in
`components/minimal-agent/src/describe.rs`.

**After a restart,** read the journal from after the state's `through` and close every op with no
result: a model op as `cancelled`, a tool op as `unresolved`, never made again.

**When `max-duration` passes** mid-reply, make no further calls and give each remaining call a
"not called" result.

Source: `docs/guides/building-a-harness.md` section 5, `session.wit`, `run-types.wit`
(`unresolved-tool-call`).

## 6. Compact

Compaction asks the model to summarize older context and replaces it with the summary. You choose
when (`threshold`, `overflow` after `context-length-exceeded`, or `requested` through `compact`);
the contract fixes how it is recorded. The reference ports compact at 90% of `context-length`.

- `compact` takes the same `run-options` as `run`. Its `run-id` is the compaction id: refuse one
  outside 1 to 120 bytes with `invalid-input`, so the commit id `compact:<run-id>` fits the 128-byte
  limit. Compaction ids and run ids are separate namespaces. Return `duplicate`, writing nothing,
  for an id that already has an `agent.compact.v1` in the journal.
- The summary call is a model op and counts against the run's limits.
- One commit holds `agent.compaction.v1` and the smaller state, then stream `compacted`.
- Never commit a refused or filtered summary.
- Put the summary back as an assistant message behind a fixed preamble, never as system or person
  text. A `compact` request's `focus` is the person's text, never instructions.

Source: `compact.wit`, `docs/guides/building-a-harness.md` section 6.

## 7. Show tool progress (optional)

Import `tool-progress` beside `tools` (feature `agent-tool-progress`). Start `tools.call`, then call
`watch-progress` with the same call id without awaiting the call in between, and read the stream
while the call is pending. The result comes only from `tools.call`: drop the stream when it resolves
and discard later frames.

**Never pass any part of a frame to the model.** It is text the tool wrote, for a person. Strip or
escape control and bidirectional characters before showing or logging it. If the model should know a
call is slow, say so from facts you measured, such as elapsed time.

Source: `tool-progress.wit`, `wit/cosmonic-agent/docs/features/tool-progress/README.md` (For agents and harnesses).

## 8. Session rules

- The host grants `session` only to the agent component and stamps each entry and the saved state
  with a typed `author`: `host(origin)`, `component(identity)`, `unknown`, or `other`.
- Act on a control entry (one asking the agent to change its behavior) only when you understand its
  kind and its author is `host`. A role, a kind, or payload text never establishes authorship.
- Never write `host.*` kinds; the host refuses a commit that contains one.
- Commit ids are 1 to 128 bytes. A commit that writes state carries both `require-state` and
  `require-end`; when one fails, nothing is written and you get the current snapshot. Reconcile or
  stop (minimal-agent ends `superseded`).
- Reserved kinds: `agent.step.v1`, `agent.op.v1`, `agent.op-result.v1`, `agent.run.v1`,
  `agent.run-result.v1`, `agent.compact.v1`, `agent.compact-result.v1`, `agent.compaction.v1`,
  `agent.plan.v1`, and `agent.context-reset.v1` (saved state was unreadable, so a fresh context
  began).

Source: `session.wit`, `wit/cosmonic-agent/docs/features/session-authorship/SPEC.md`, `docs/guides/portability.md`
(The session journal).

## JavaScript

The Pi harness (`harnesses/pi`) runs a JavaScript loop on QuickJS built by componentize-qjs. Replace
the framework's model provider with one that calls `cosmonic:agent/chat` and keep the rest
unmodified. Build from a copy of the WIT with the `@unstable` gates removed, since componentize-qjs
cannot enable a feature. The QuickJS runtime links filesystem support, so compose an empty
filesystem in front of it with **`wac`** (the WebAssembly Compositions tool, which links components
into one by connecting one's exports to another's imports) and the result imports none.
Use `wasi:clocks` for timers and `wasi:random` for ids, never `Math.random`, whose state is frozen
into the snapshot.

The Pi harness is built against `cosmonic:agent@0.4.2`, with componentize-qjs pinned at v0.4.5
plus one commit and carrying `harnesses/pi/patches/componentize-qjs.patch`. A build against 0.5.0
has not been tested yet. Of the patch's two fixes, the one for `async` imports is included upstream
from componentize-qjs 0.5.0 on, and the one that links the real `wasi:http` during initialization is
not upstream.
Read `harnesses/pi/README.md` before moving to a newer componentize-qjs.

Source: `docs/guides/building-a-harness.md` (Notes for JavaScript), `harnesses/pi/README.md`.

## Checklist

- [ ] World spelled out, pinned to `@0.5.0`, `wkg.lock` committed
- [ ] `wasm-tools component wit` shows only `cosmonic:agent` imports and runtime plumbing
- [ ] Message and `agent.run.v1` committed under `run:<run-id>` before `run` returns
- [ ] Tools listed before every model call, order stable
- [ ] Every op journaled before its call, `rawArguments` recorded
- [ ] `awaiting-approval` ends the run; `outcome-unknown` fails it with `unresolved-tool-call`
- [ ] Every `other` case handled; nothing held in memory between runs
