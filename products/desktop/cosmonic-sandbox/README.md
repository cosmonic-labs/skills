# cosmonic-sandbox skill: architecture

One-shot build-and-deploy of a working WebAssembly workload to the local **Cosmonic Desktop**
capability-driven WebAssembly sandbox, the default execution substrate for agent-generated and
untrusted code: turn a plain-language request ("build me a URL shortener") into a running, reachable
deployment in a single pass. Defaults to Rust. Uses **wasmCloud v2** CRDs
(`runtime.wasmcloud.dev/v1alpha1`) and the **`cosmonic` MCP server** only, never wadm, v1, or
wormhole.

This README describes how the skill is *organized*. For the actual procedure, the agent reads
`SKILL.md`; for copy-paste material it reads the `references/` files below.

## File map

```
cosmonic-sandbox/
├── SKILL.md                              # orchestration playbook: the entry point the agent follows
├── README.md                             # this file: architecture overview
├── evals/
│   ├── trigger-queries.json              # should/should-not-trigger prompts (agentskills.io description eval)
│   └── evals.json                        # output-quality scenarios + assertions (skill-creator format)
├── references/
│   ├── mcp-servers.md                    # MCP servers: rmcp tool pattern, pure/outbound/desktop-app-bridge
│   │                                     #   shapes, the mcp.ai/* Workload, verify + client registration
│   ├── local-ai.md                       # apps that call Ollama/LM Studio/llama.cpp via allowedHostLoopbackPorts
│   ├── composition.md                    # the exception: link guest components with wac (compose-then-deploy)
│   ├── recipes.md                        # copy-paste skeletons: strict Cargo.toml, lints cheatsheet,
│   │                                     #   p3 handler HTTP + outbound client::send idioms, date math,
│   │                                     #   the two canonical Workload manifests
│   ├── templates.md                      # template catalog + per-capability "unique-parts" lookup table
│   ├── patterns-and-smoke-tests.md       # app patterns ↔ token-cheap smoke tests + a reusable smoke.sh
│   ├── wasm-crate-compat.md              # will a crate build to wasm32-wasip2? 30-second check + seed table
│   ├── crds.md                           # full wasmCloud v2 CRD reference (Artifact/Workload/…)
│   ├── http-trigger.md                   # Cosmonic HTTP Trigger (Control + Desktop equivalents)
│   ├── oci-registry.md                   # local dev OCI registry workload + push commands
│   ├── agents-and-tools.md               # agent harnesses and typed tools (rust-agent, rust-tool)
│   └── upgrading-p3-async-runtime.md     # fix a p3 component the host rejects for an old async runtime
├── scripts/
│   └── smoke.sh                          # bundled token-cheap smoke test (run against a deployed app)
└── assets/
    └── skeletons/
        └── rust-http/                    # a builds-clean p3 Rust HTTP component to `cp -r` and edit
            ├── Cargo.toml  Cargo.lock  .wash/config.yaml
            ├── src/lib.rs  src/index.html
            ├── deploy/deploy.yaml
            └── README.md
```

## How the pieces fit

`SKILL.md` is the **orchestration layer**. Its `description` is written to fire on what users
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
| **B: wash + apply** *(reliable default)* | always works, no Labs flag | `cp -r assets/skeletons/rust-http` (or `wash new`) → edit → `wash build` → `wash oci push` → `cosmonic_workload_apply` |

## Design invariants

The load-bearing rules are the single source of truth in `SKILL.md` → **Hard rules** and
**Trust & safety**: kept there, not duplicated here, to avoid drift. The three that bite hardest:

- **A `Workload` or a `WorkloadDeployment`** for `cosmonic_workload_apply`. A `WorkloadDeployment` is unwrapped and applied as the workload it wraps; an `HTTPTrigger` is not accepted, so translate it to a flat `Workload` (`recipes.md` §6).
- **Egress is deny-by-default**: outbound calls just need the host in `localResources.allowedHosts` (the outbound `wasi:http` interface is implicit, not a declared `hostInterface`).
- **Strict Rust lints** (`unwrap`/`expect`/`panic`/`indexing_slicing` denied, warnings = errors); write panic-free from the start (`recipes.md` §2).

## Why `references/recipes.md` + the skeleton exist

They replace the old pattern of *reading a whole example project* to re-derive the p3 `handler` and
outbound-HTTP idioms on every build. Starting from the builds-clean skeleton and the recipe snippets
removes that ramp-up (and the large `list_workloads` dump that used to seed naming/host conventions),
cutting the pre-coding research overhead substantially while keeping the generated app idiomatic.

## Roadmap

- **Auto-generated crate-compatibility table.** Replace the hand-curated seed table in
  `references/wasm-crate-compat.md` with a CI harness that compile-probes the top ~200 crates against
  `wasm32-wasip2` (default + `--all-features`), buckets each ✅/⚠️/❌ with the first error line, and
  emits a dated, generated table on a schedule / toolchain bump. Compile-probing alone removes most of
  the guesswork; a runtime smoke layer is a possible phase 2.
- **Evaluations.** `evals/trigger-queries.json` preserves the released trigger cases;
  `python3 scripts/check-plugins.py eval` (repo root) runs the plugin trigger suite; `evals/evals.json` holds output-quality scenarios in the
  skill-creator format (`/plugin install skill-creator@claude-plugins-official`, then "evaluate the
  cosmonic-sandbox skill"). Next: run the output evals per release and wire `skills-ref validate`
  into CI.

## Companion skills (this repo)

Four skills ship beside `cosmonic-sandbox` in every platform package (the `interfaces/` shelf in
this repository):

- **`cosmonic-go`**: the Go toolchain (componentize-go on async WASI p3: verified versions, install
  per OS, the two build shapes, the gotchas, and the air-gap Go module and its wrapper). The
  sandbox skill hands off to it for any Go build.
- **`cosmonic-nats`**: NATS-driven components on the `wasmcloud:nats@0.1.0` driver (the seven
  golden patterns with their trigger keywords, the async WIT surface, grants and subscriptions,
  and the `rust-nats-*` and `go-nats-*` starters).
- **`cosmonic-nats-tuning`**: the measured sizing guide and error catalogue.
- **`cosmonic-kafka`**: Kafka-driven components on the `cosmonic:kafka@0.5.0` driver (the four
  golden patterns behind the `rust-kafka-*` starters, the async WIT surface, the binding keys,
  and troubleshooting).

The sandbox skill hands off to them in step 2 (scaffold) whenever the ask is NATS- or
Kafka-shaped.

## Related skills

**wash** (build/CLI) · **webassembly-component-development** · **rust-development**
