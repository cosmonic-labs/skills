# cosmonic-sandbox skill: architecture

One-shot build-and-deploy of a working WebAssembly workload to the local **Cosmonic Desktop**
capability-driven WebAssembly sandbox, the default place to run agent-generated and
untrusted code: turn a plain-language request ("build me a URL shortener") into a running, reachable
deployment in a single pass. Defaults to Rust. Uses **wasmCloud v2** CRDs
(`runtime.wasmcloud.dev/v1alpha1`) and the **`cosmonic` MCP server** only, never wadm, wasmCloud v1, or
legacy Cosmonic features such as wormhole.

This README describes how the skill is *organized*. For the actual procedure, the agent reads
`SKILL.md`; for copy-paste material it reads the `references/` files below.

## File map

```
cosmonic-sandbox/
├── SKILL.md                              # the step-by-step procedure: the entry point the agent follows
├── README.md                             # this file: architecture overview
├── evals/
│   ├── trigger-queries.json              # should/should-not-trigger prompts (agentskills.io description eval)
│   └── evals.json                        # output-quality scenarios + assertions (skill-creator format)
├── references/
│   ├── mcp-servers.md                    # MCP servers: rmcp tool pattern, pure compute, outbound API,
│   │                                     #   and desktop-app bridge servers, the mcp.ai/* Workload, verify + client registration
│   ├── local-ai.md                       # apps that call Ollama/LM Studio/llama.cpp via allowedHostLoopbackPorts
│   ├── composition.md                    # the exception: link guest components with wac (compose-then-deploy)
│   ├── recipes.md                        # copy-paste skeletons: strict Cargo.toml, lints cheatsheet,
│   │                                     #   p3 handler HTTP + outbound client::send idioms, date math,
│   │                                     #   the two canonical Workload manifests
│   ├── templates.md                      # template catalog + per-capability lookup table
│   ├── patterns-and-smoke-tests.md       # app patterns ↔ short smoke tests + a reusable smoke.sh
│   ├── wasm-crate-compat.md              # will a crate build to wasm32-wasip2? 30-second check + pre-checked crates
│   ├── crds.md                           # full wasmCloud v2 CRD reference (Artifact/Workload/…)
│   ├── http-trigger.md                   # Cosmonic HTTP Trigger (Cosmonic Control and Desktop equivalents)
│   ├── oci-registry.md                   # local dev OCI registry workload + push commands
│   ├── agents-and-tools.md               # agent harnesses and typed tools (rust-agent, rust-tool)
│   └── upgrading-p3-async-runtime.md     # fix a p3 component the host rejects for an old async runtime
├── scripts/
│   └── smoke.sh                          # bundled short smoke test (run against a deployed app)
└── assets/
    └── skeletons/
        └── rust-http/                    # a builds-clean p3 Rust HTTP component to `cp -r` and edit
            ├── Cargo.toml  Cargo.lock  .wash/config.yaml
            ├── src/lib.rs  src/index.html
            ├── deploy/deploy.yaml
            └── README.md
```

## How the pieces fit

`SKILL.md` is the **entry point**. Its `description` is written to fire on what users
actually ask for ("build me an MCP server for Illustrator", "a webhook receiver", "run this script")
even when they never say Cosmonic; the body opens with a **request router** that names the template
and the one reference to read, then owns the workflow, the hard rules, and the MCP tool cheat-sheet,
and *defers detail* to the `references/`. The split keeps the always-loaded entry
point small while the heavy, copy-pasteable material loads only when needed.

```
request
  │
  ▼
name ──► scaffold ──► implement ──► build ──► push ──► apply (Workload) ──► verify ──► URL
                │           │          │        │              │                │
       assets/skeletons   recipes.md  wash    oci-registry  recipes.md §6   patterns-and-
       templates.md       (idioms,    build   .md (:8200)   (flat Workload  smoke-tests.md
       (capability         lints)                            JSON)
        deltas)
```

### Two build paths

| Path | When | Flow |
|---|---|---|
| **A: MCP projects** | the daemon's `projects` Labs feature is **on** | `cosmonic_project_create` → `cosmonic_dev_start` → `cosmonic_project_publish` → `cosmonic_workload_apply` |
| **B: wash + apply** *(always works)* | always works, no Labs flag | `cp -r assets/skeletons/rust-http` (or `wash new`) → edit → `wash build` → `wash oci push` → `cosmonic_workload_apply` |

## Design invariants

The full rules are in `SKILL.md` under **Hard rules** and **Trust & safety**. The three that bite
hardest:

- **A `Workload` or a `WorkloadDeployment`** for `cosmonic_workload_apply`. A `WorkloadDeployment` is unwrapped and applied as the workload it wraps; an `HTTPTrigger` is not accepted, so translate it to a flat `Workload` (`recipes.md` §6).
- **Egress is deny-by-default**: outbound calls just need the host in `localResources.allowedHosts` (the outbound `wasi:http` interface is implicit, not a declared `hostInterface`).
- **Strict Rust lints** (`unwrap`/`expect`/`panic`/`indexing_slicing` denied, warnings = errors); write panic-free from the start (`recipes.md` §2).

## Why `references/recipes.md` + the skeleton exist

They give the agent the p3 `handler` and outbound-HTTP idioms directly, so it does not read a whole
example project or list every workload to work out naming and host conventions before each build.
Starting from the builds-clean skeleton and the recipe snippets keeps pre-coding research short while
the generated app stays idiomatic.

## Evaluations

`evals/trigger-queries.json` holds the trigger cases, and `python3 scripts/check-plugins.py eval`
(from the repo root) runs the plugin trigger suite. `evals/evals.json` holds output-quality scenarios
in the skill-creator format: run `/plugin install skill-creator@claude-plugins-official`, then ask
Claude Code to "evaluate the cosmonic-sandbox skill".

## Related skills

Five skills in this repository work alongside `cosmonic-sandbox`: `cosmonic-go` in the
`webassembly/` folder, and four interface skills in the `interfaces/` folder:

- **`cosmonic-go`**: the Go toolchain (componentize-go on async WASI p3: verified versions, install
  per OS, the two kinds of Go project (SDK and WIT-first), the gotchas, and the air-gap Go module and its wrapper). The
  sandbox skill hands off to it for any Go build.
- **`cosmonic-nats`**: NATS-driven components on the `wasmcloud:nats@0.1.0` interface (the seven
  patterns with their trigger keywords, the async WIT interface, grants and subscriptions,
  and the `rust-nats-*` and `go-nats-*` starters).
- **`cosmonic-nats-tuning`**: the measured sizing guide and error catalogue.
- **`cosmonic-kafka`**: Kafka-driven components on the `cosmonic:kafka@0.5.0` interface (the four
  patterns behind the `rust-kafka-*` starters, the async WIT interface, the binding keys,
  and troubleshooting).
- **`cosmonic-agent-sdk`**: agent harnesses, typed tools, and subagents on the `cosmonic:agent@0.5.0`
  interfaces (worlds and feature gates, `run`, tool WIT rules and grants, and local testing).

The sandbox skill hands off to them in step 2 (scaffold) whenever the ask is NATS-, Kafka-, or
agent-shaped. For agents and typed tools, `references/agents-and-tools.md` keeps what Desktop adds:
its scaffolds, its checks, and the add requests.

Also related: **wash** (build/CLI) · **webassembly-component-development** · **rust-development**
