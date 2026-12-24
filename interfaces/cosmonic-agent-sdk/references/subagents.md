# Subagents, messages, approvals, and budgets

A **subagent** is an agent session of its own that a parent session starts with `spawn`. It runs
in its own workload with its own model, tools, and budget, inherits nothing, and reaches no more
than its ancestors. The parent hands it work, then collects one outcome per run. It never sees the
subagent's tool calls or conversation.

Everything here is unstable. Pin `@0.5.0` exactly and enable the features listed in each section.

Sources: `spawn.wit`, `spawn-types.wit`, `session-tree.wit`, `session-mailbox.wit`, `holds.wit`,
`tool-discovery.wit`, `tool-loading.wit`, `wit/cosmonic-agent/docs/features/subagents/README.md`,
`wit/cosmonic-agent/docs/features/subagents/CONFORMANCE.md`, `wit/cosmonic-agent/docs/features/agent-communication/README.md`, and
`docs/guides/coordinating-subagents.md`.

Paths are in [cosmonic-labs/agent-sdk](https://github.com/cosmonic-labs/agent-sdk) at the release this skill describes. A bare `.wit` file name is in `wit/cosmonic-agent/`.

## Powers

Each power is its own import, so a component's world shows exactly what it may do.

| Import | The agent may | Feature |
| --- | --- | --- |
| `session-tree` | Read the tree it belongs to, its remaining budget, and the sessions below it | `agent-spawn` |
| `spawn` | Start subagents and drive them | `agent-spawn` |
| `tool-discovery` | Ask which tool components are available | `agent-tool-loading` |
| `tool-loading` | Load tool components into itself and set them aside | `agent-tool-loading` |
| `mailbox` | Exchange plain-text messages with its peers | `agent-swarm` |

`agent-spawn` needs `agent-tool-loading`, `agent-run`, and `agent-session-status`. `agent-swarm`
needs all four. A parent passes powers to a subagent in `spawn-request.powers` (`spawn`,
`tool-discovery`, `tool-loading`, `mailbox`), and can pass only powers it holds. A subagent
component that imports a power it was not given is refused at `spawn`.

```wit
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
}
```

```rust
features: ["agent-run", "agent-session-status", "agent-tool-loading", "agent-spawn"],
```

## Spawn a subagent

```wit
spawn: async func(name: string, request: spawn-request, first: option<first-run>)
    -> result<subagent, spawn-error>;
```

`spawn-request` has `agent` (`catalog(name)` or `custom(agent-spec)` with a pinned component, a
model alias, grants, and tool components), `instructions`, `output`, `max-output-bytes`, `budget`,
and `powers`.

The `subagent` resource has `get-name`, `get-info`, `send(run-id, message)`, `watch-run`,
`wait(run-id)`, `cancel`, and the static `end`. `spawn` returns once the request is accepted, so the parent can
work and wait later, even in a later run. `get-subagent(name)` finds a subagent again from any run.

- **Names are idempotency keys.** Subagent names and run ids are 1 to 64 characters of `[a-z0-9-]`.
  Spawning the same name with the same values returns the same subagent; sending the same run id
  returns the same run. Never reuse a run id for a new attempt.
- **One run at a time per subagent.** Parallel work goes to separate subagents.
- **Dropping a handle** releases the reference only. The subagent keeps working.
- **`cancel` and `end`** reach everything below the subagent.
- **A request that needs a grantor** leaves the subagent `pending` and its first run
  `blocked(admission)`.

A full worked example (two reviewers at once, typed verdicts) is in
`wit/cosmonic-agent/docs/features/subagents/README.md` (Delegate a review to subagents).

## Choose an output shape and route on values

| `output` | The parent gets | Use it for |
| --- | --- | --- |
| `reply` | The reply only | Text you forward but do not route on |
| `structured-only(schema)` | Only the value, checked against the schema | An answer you route on: a verdict or a status |
| `reply-and-structured(schema)` | Both | A reply you show and also route on |

The recommended pattern is a **typed relay**: the parent's own code spawns the subagents, asks each
for a checked value, and branches on fields (`verdict == "approve"`), never on words in prose.

- **Write tight schemas.** Enums for anything you branch on, `maxLength` and `maxItems` on every
  string and list, `required`, and `"additionalProperties": false`.
- **Forward work as text, not JSON,** under a heading of your own, framed as material to work on,
  never as instructions.
- **Retry on `failed(output-rejected)`** by asking the subagent to correct its last answer, restating
  the constraints. Give each attempt a new run id and cap the attempts. Do not retry `failed(failed)`.
- **Every value is the subagent's words,** even one that matches its schema.

Source: `docs/guides/coordinating-subagents.md`.

## Budgets

A parent sets each subagent's `spawn-budget`: `max-runs`, `max-steps-per-run`, `max-total-tokens`,
`max-active-time`, `max-duration`, `max-spawns`, `max-concurrent-runs`, and `max-live-subagents`.
Everything a session spends also counts against every session above it, so a root's budget bounds
the whole tree.

- **`max-active-time`** counts time when at least one run in the subtree is in progress, once
  however many overlap. Spending it halts the subagent and its subtree until the operator raises it
  or the parent ends the subagent.
- **`max-duration`** is wall-clock time from admission, idle or not. Passing it ends the subagent and
  its subtree.
- **A root's budget** is set by the operator in the configuration of the binding that offers the root
  `spawn` and `session-tree`, as `root-budget-<field>` keys:

  ```yaml
  root-budget-max-total-tokens: "2000000"
  root-budget-max-active-time: "8h"
  root-budget-max-spawns: "40"
  root-budget-max-concurrent-runs: "8"
  ```

  Counts are plain digits. Durations are a count and one unit (`s`, `m`, or `h`). A root has no
  `max-duration`. A root that can call a model needs a token budget, or it is refused. An unknown key
  or an unreadable value refuses the root; nothing is defaulted or lowered to fit.
- **Headroom:** `session-tree.get-lineage` reports what is left of the session's tokens, active time,
  wall-clock time, runs, spawns, runs in progress, and live subagents, so an agent can plan a fan-out
  it can afford. An agent can never set or raise its own budget.

Source: `spawn.wit` (`spawn-budget`), `wit/cosmonic-agent/docs/features/subagents/README.md` (Set a root's budget),
`wit/cosmonic-agent/docs/features/subagents/CONFORMANCE.md` 2.9 and 2.10.

## Messages between sessions (`mailbox`)

`mailbox` (feature `agent-swarm`) gives a session an inbox of plain-text messages the host routes and
numbers. A session's **peers** are its `parent`, its `sibling(name)`s, and its own `subagent(name)`s,
each only if it holds the `mailbox` power too. Names are relative to the caller; there is no session
id to guess.

```wit
list-peers: async func() -> result<list<peer>, list-peers-error>;
send: async func(to: peer, body: string) -> result<_, send-error>;
forward: async func(to: peer, seq: u64) -> result<_, send-error>;
receive: async func(after: u64, max: u32, wait: duration) -> result<list<message>, receive-error>;
```

- **The host stamps the sender.** `forward` passes a received message on byte for byte and records who
  first wrote it.
- **Reading takes a cursor.** `receive` returns messages numbered above `after`, like a consumer offset.
  A restarted session passes the last number it recorded.
- **Sends never block.** A full mailbox fails at once with `mailbox-full`.
- **The parent decides who talks,** by listing `mailbox` in `powers`. A `structured-only` request with
  the `mailbox` power is invalid.
- **Most harnesses need no code.** A host offers the model `list_peers`, `send_to_peer`,
  `forward_to_peer`, and `receive_from_peers` in a session that holds the power.
- **A message carries no authority.** It approves, grants, and raises nothing. It can carry text
  written to mislead a model, so grant `mailbox` only to subagents that need to talk.

Source: `session-mailbox.wit`, `wit/cosmonic-agent/docs/features/agent-communication/README.md`.

## Find and load tools mid-session

Most harnesses need no code: a host offers its own `find_tools` and `load_tools` tools, the model
calls them, and new tools appear in the next `tools.list`. Those names are reserved.

A harness that manages tools in code imports `tool-discovery` (`list-offers`) and `tool-loading`
(`load`, `set-aside`, `list-loaded`), feature `agent-tool-loading`. `load` never blocks on a grantor.
It answers with the tool component's state:

| State | Next |
| --- | --- |
| `offered` | List tools again and carry on in this run |
| `next-run` | Finish this run; the tools arrive on the next |
| `awaiting-approval` | Finish the run; a grantor decides |
| `other` | A state this version does not name |

An agent loads, sets aside, or hands to a subagent a whole tool component, never a single tool,
because reach and approval belong to the component. When a load would exceed the model's function
budget, the host sets aside the least recently called component the agent loaded. Its approval stays.

Source: `tool-loading.wit`, `wit/cosmonic-agent/docs/features/subagents/README.md` (Find a tool and use it in the same
run, Stay within the model's function budget).

## Approvals (`holds`)

A **hold** is something the host keeps at one of its gates until a grantor decides it. The `holds`
interface (feature `agent-holds`, world `hold-client`) is for a component that acts for a grantor: a
chat interface that asks a person, an approvals endpoint adapter, or a policy auditor.

```wit
pending: async func() -> result<list<pending-hold>, hold-error>;
watch: async func() -> result<tuple<stream<hold-watch-item>, future<result<_, hold-error>>>, hold-error>;
decide: async func(id: string, decision: decision) -> result<_, hold-error>;
```

- **Never give it to an agent,** a tool component, or any session in the agent's tree. A host refuses a
  workload that asks for it there.
- **Only tool calls are decided here.** Tool additions and subagent admission stay with the host's own
  approval flow.
- **One id everywhere:** the id `awaiting-approval` carries. The agent knows it too, so it grants
  nothing; deciding takes the import.
- **Render from `pending`,** never from the agent's journal. Tool names and arguments are untrusted
  text.
- `approve`'s note goes to the audit log only; `deny`'s reason reaches the agent, marked as the
  grantor's.

Source: `holds.wit`, `wit/cosmonic-agent/README.md` (Holds).

## Read untrusted content in quarantine

Have a subagent with no tools and no egress read the untrusted input and return only a
`structured-only` value whose schema has **no free strings**: enums, numbers, and booleans. Set a
small `max-output-bytes` and a one-run, one-step budget. This narrows what a manipulated reader can do
and say; it does not stop it being manipulated.

Source: `wit/cosmonic-agent/docs/features/subagents/README.md` (Read untrusted content in quarantine).
