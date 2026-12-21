# One source migration report

All changes are local and unstaged on `restructure/one-source`. No commit, tag,
push, or stash was made. agent-integrations was read only and remains unchanged.

## Import baseline

The supplied agent-integrations checkout is at origin/main commit
`be515b20c78953a985ed2986dced6c1dba2c01e6`, with `VERSION` still set to 1.3.1.
The annotated v1.3.1 tag resolves to commit
`7d4cdeedfcfb4c71a3e297dc0a7444649fc83962`. Two later commits change six skill files:
one adds the agent-session caution, and one adds the expanded measured NATS
envelope. This migration uses the actual v1.3.1 tag for the requested released
baseline. Neither later commit is silently included. The contract is identical
at both revisions.

The five imported skill folders include every released file, including hidden
configuration, skeletons, scripts, references, the NATS MIT license, and the two
Desktop eval JSON files. The only changes to those files are recorded in the
complete [source diff](moved-skills.diff). New plugin manifests and trigger cases
sit beside the canonical skills; they do not duplicate their text.

## Checks and schema findings

- `python3 scripts/lint.py`: passed for 11 skills and 11 plugins.
- `claude --version`: `2.1.349 (Claude Code)`.
- `claude plugin validate --strict`: exit 0 for the marketplace and all 11 plugin roots. Full output is in [validation-output.txt](validation-output.txt). Each plugin reports the expected skill names.
- The CLI also prints optional plugin-directory icon notices. They are catalog-submission checks and do not affect strict validation without `--profile directory`. No icons were invented for this migration.
- `actionlint .github/workflows/skills.yml`: passed.
- Python compilation of the three scripts: passed.
- Nine temporary mutations were correctly rejected: unsupported frontmatter, an overlong description, a product tool in an interface reference, a reserved name, a missing owning bundle, duplicate membership, version drift, an unknown product tool, and a duplicate YAML field.
- A version bump to 2.0.1 in a temporary copy updated all versions and passed lint. A downgrade was rejected. The working tree remains at 2.0.0.
- All 20 relocated base reference files are byte-identical. Local Markdown links resolve; two apparent matches in NATS code snippets are Rust/Go syntax, not links.
- The MCP contract is byte-identical to v1.3.1. Every product tool name appears in its 36-tool snapshot.
- The skill-creator helper passed the six base skills but rejected `compatibility` on the five imports. Its older allowlist omits that standard field. The current specification, repository lint, and Claude validation accept it, so it is retained.
- The 24 model-backed trigger cases are scaffolded, not run locally. CI requires the `ANTHROPIC_API_KEY` repository secret. Fork PRs do not get secrets; a maintainer can evaluate a reviewed branch manually.

The [Agent Skills specification](https://agentskills.io/specification) sets the
1,024-character description cap used here. New descriptions range from 203 to
692 Unicode characters. Custom metadata already lived under `metadata` in the
released imports; no unsupported top-level fields remain. The release placeholders
in the five imports are now concrete shared version strings.

The current [plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference.md)
and [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference.md)
support explicit `skills` paths, a version in each plugin manifest, and a single
marketplace listing local plugin roots. A local strict-validation probe rejected
an external skill symlink. The chosen layout uses manifests at shelf and skill
roots with no symlinks, generated copies, or paths outside a plugin root.

`dependencies` is supported as strings or objects. The
[dependency documentation](https://code.claude.com/docs/en/plugins/dependencies.md)
says a disabled required plugin can disable its dependent. It is intentionally
unused here, and base installs are explicit. This preserves the replacement
workflow without making the interface bundle a dependency of Desktop.

The [plugin eval documentation](https://code.claude.com/docs/en/plugin-evals.md)
uses `evals/<case>/case.yaml`, schema 1.1, `execution.prompt`, and `tool_used`
graders. The suites use that format, with two or three cases per plugin. Desktop
reuses queries 0, 3, and 14 from its released trigger file. There were no released
interface or base evals; those cases were written from their existing playbooks.
The interface bundle's three cases cover Go, NATS plus tuning, and Kafka. CI uses
`--ablation none` and threshold 1 to score activation directly, and keeps reports
local. It does not claim to test deployment or output quality.

## Versions and ownership

The common version is 2.0.0, bumped from marketplace version 1.0.0 for the changed
source paths. All 11 plugin manifests, the marketplace, and the five existing
skill metadata versions match `VERSION`. `scripts/bump-version.py` updates them
together. Every installed marketplace and base plugin identifier is unchanged.

Each product skill has one owning product plugin. Each interface skill has one
owning interface bundle plus the explicitly requested single-skill alternative.
A literal one-plugin membership rule would contradict the required alternatives;
the lint enforces this exact two-entry pattern instead. Base skills retain their
existing plugin grouping. Products/cosmo and products/control contain only their
placeholder README files and have no plugin entries.

## Description changes

Lengths count decoded Unicode characters, including spaces and punctuation.

### wit-interface-design

Before (702 characters):

> Design and review WIT (WebAssembly Interface Types) interfaces, worlds and packages so they are capability-scoped, async, virtualizable and portable. Use this skill whenever the user is designing or reviewing a `.wit` file, adding a function, resource or interface to a WIT package, deciding what a component should import or export, designing a plugin or provider API (for example `wasmcloud:` packages), choosing between `enum` and `variant`, modeling errors, naming interfaces or resources, versioning a WIT package, or asking "how should I model this in WIT?", even if they never say "interface design". For building, composing, or running components, use webassembly-component-development instead.

After (399 characters):

> Design or review WIT files, interfaces, worlds, packages, resources, imports, exports, enums, variants, errors, and versions. Model APIs as capability grants that are async, virtualizable, and portable, including wasmcloud plugin and provider interfaces. Use for questions about how to model a capability in WIT. For building, composing, or running components, use webassembly-component-development.

### webassembly-component-development

Before (789 characters):

> Build, compose, run, test and debug WebAssembly components targeting WASI 0.3 (wasip3) with native async. Use this skill whenever the user is building or troubleshooting a component or `.wasm` file, targeting `wasm32-wasip3` (or falling back to wasip2/wasip1), choosing an async approach, composing components with wac or wasm-tools, resolving WIT dependencies (wkg, wit-bindgen, `wash wit update`), hitting "unknown import" or version-mismatch errors, picking a runtime (wasmtime, jco, wasmCloud), or working across languages (Rust, JS/TS, Go, Python, C/C++). Also use it when the user mentions WASI, the component model, wasip3, or component composition. For designing or reviewing the WIT interfaces themselves (naming, capability scoping, errors, versioning), use wit-interface-design.

After (444 characters):

> Build, compose, run, test, or debug WebAssembly components, Wasm files, WASI, wasip3, and the component model. Covers native async, wasip2 and wasip1 fallbacks, wac and wasm-tools composition, WIT dependencies with wkg, wit-bindgen, and wash wit update, unknown imports, and version mismatches. Choose runtimes such as wasmtime, jco, or wasmCloud and work across Rust, JS/TS, Go, Python, and C/C++. For WIT API design, use wit-interface-design.

### rust-development

Before (402 characters):

> Expert Rust development guidance covering naming conventions, type safety, error handling, documentation, and best practices based on official Rust guidelines. Use this skill when writing new Rust code, reviewing or modifying existing Rust code, designing Rust APIs or libraries, refactoring Rust codebases, or whenever the user mentions Rust, Cargo, clippy, rustfmt, traits, lifetimes, or `.rs` files.

After (264 characters):

> Write, review, refactor, or debug Rust code, Cargo projects, clippy and rustfmt output, traits, lifetimes, and .rs files. Covers naming, type safety, error handling, documentation, API and library design, performance, and tooling based on official Rust guidelines.

### wash

Before (261 characters):

> Expert in wasmCloud Shell (wash) CLI tool for building, running, and managing WebAssembly components and wasmCloud applications. Use this skill when working with wasmCloud, WebAssembly components, WIT (WebAssembly Interface Types) definitions, or wash commands.

After (203 characters):

> Use wash commands to build, run, and manage WebAssembly components and wasmCloud applications, or work with WIT definitions. Covers the wasmCloud Shell CLI, wash dev, wash wit update, and project layout.

### helm-charts

Before (481 characters):

> Expert guidance for authoring and maintaining Helm charts following standardized conventions, global registry support, templating best practices, and Kubernetes deployment patterns. Use this skill when creating new Helm charts, reviewing or modifying existing charts, configuring image registries for air-gapped environments, setting up multi-chart deployments with Helmfile, or whenever the user mentions Helm, Chart.yaml, values.yaml, helmfile, or Kubernetes manifest templating.

After (253 characters):

> Create, review, or maintain Helm charts, Chart.yaml, values.yaml, Helmfile deployments, and Kubernetes manifest templates. Apply chart conventions, global image registry support for air-gapped environments, templating practices, and deployment patterns.

### cosmonic-wasmcloud-brand-guidelines

Before (245 characters):

> Brand guidelines for Cosmonic and wasmCloud. Use this skill when creating visual content, presentations, websites, diagrams, or any materials that need to follow Cosmonic or wasmCloud brand standards. Includes an Excalidraw library for diagrams.

After (213 characters):

> Create Cosmonic or wasmCloud presentations, websites, diagrams, and visual materials that follow their brand guidelines. Use the brand colors, typography, visual identity standards, and Excalidraw diagram library.

### cosmonic-go

Before (1002 characters):

> Build a Go WebAssembly component for Cosmonic Desktop with componentize-go on async WASI p3 (wasi:http/handler@0.3.0, wasmcloud:nats) — the known-working toolchain versions (componentize-go v0.4.1 / main @ 20f3b0c, wasmCloud Go SDK component/v0.1.3, the patched Go that carries runtime.wasiOnIdle), how to install componentize-go on macOS, Linux, Windows and Windows-on-ARM64, the two project shapes (SDK — build only; WIT-first — bindings then build), the async build rules (-w world pin, GOFLAGS=-tags=componentizego_async), the gotcha catalogue (wit-bindgen-go emits zero functions, go.mod rewritten, world merge, offline GOPROXY=off), and what Desktop's air-gapped Go module and its componentize-go wrapper do. Triggers on Go or TinyGo — any Go component, the go-http and go-nats-* starters, a Go build failure, "componentize-go", "wit-bindgen-go", "Go wasm component", or "which Go/componentize-go version". Pair with cosmonic-sandbox (the build and deploy loop) and cosmonic-nats (NATS patterns).

After (523 characters):

> Build or debug Go and TinyGo WebAssembly components, componentize-go, wit-bindgen-go, go-http, and go-nats starters on async WASI p3. Covers verified toolchain versions, installs on macOS, Linux, Windows, and Windows on ARM64, SDK and WIT-first builds, world pins, async tags, empty bindings, go.mod rewrites, and offline builds. Works on wasmCloud v2 hosts serving the required interfaces. Includes Desktop air-gap module details. Pair with cosmonic-nats for NATS patterns and, on Desktop, cosmonic-sandbox for deployment.

### cosmonic-nats

Before (1012 characters):

> Build a NATS-driven WebAssembly component for Cosmonic Desktop on the wasmcloud:nats@0.1.0 driver. Pick one of the seven golden templates (core subscriber, request/reply, JetStream consumer, JetStream pull worker, KV store, KV watcher, fan-out; Rust or Go), write the handler against the async WIT surface, declare grants and subscriptions, provision the stream or bucket, deploy and verify. Use when the user says subscribe to a NATS subject, consume NATS messages, event handler, message listener, NATS RPC, request/reply, service endpoint, durable consumer, at-least-once, JetStream, don't lose messages, replay a stream, batch worker, pull consumer, drain a queue, NATS KV, key/value store, config store, compare-and-swap, watch for changes, config reload, cache invalidation, fan out, broadcast, one-to-many, or anything else on NATS, JetStream, nats.io or Synadia. Pair with cosmonic-sandbox (the build and deploy loop) and cosmonic-nats-tuning (capacity, ack windows, payload sizing, the error catalogue).

After (587 characters):

> Build NATS and JetStream components for subscriptions, request/reply RPC, durable consumers, pull workers, KV stores and watchers, and fan-out broadcasts. Use wasmcloud:nats@0.1.0 on any wasmCloud v2 host that serves it, with Rust or Go templates, async handlers, grants, stream and bucket provisioning, deployment, and verification. Covers at-least-once delivery, replay, batches, queues, compare-and-swap, config reload, cache invalidation, nats.io, and Synadia. Use cosmonic-nats-tuning for capacity, ack windows, payloads, and errors; on Desktop, use cosmonic-sandbox for deployment.

### cosmonic-nats-tuning

Before (955 characters):

> Size and debug a wasmcloud:nats workload on Cosmonic Desktop from measured numbers, not guesses. Subscription-capacity and max-in-flight against bursts, JetStream ack windows and max-ack-pending, large payloads (1 to 5 MB) and the NATS server profile they need, poolSize and instance reuse, fan-out memory, and the full error catalogue (shedding, backlog full, host memory budget, the OOM signature behind nats IO error storms, DUPLICATES, vanished ephemeral consumers, KV ack timeouts, already-settled, ack-owned-by-host, limit-exceeded fetches, the Go timer trap). Use when a NATS component drops or duplicates messages, stops receiving with no error, reports nats IO error or disconnected, needs more throughput or a bigger payload, or before changing any capacity, ack, timeout, or poolSize setting. Triggers on NATS, JetStream, messages, nats.io and Synadia. Companion to cosmonic-nats (building the component) and cosmonic-sandbox (the deploy loop).

After (615 characters):

> Tune or debug NATS and JetStream components with dropped, duplicate, stalled, or disconnected messages, nats IO errors, throughput limits, large payloads, and capacity, ack, timeout, or poolSize changes. Applies to wasmcloud:nats on any wasmCloud v2 host that serves it, including nats.io and Synadia setups. Covers measured burst capacity, max-in-flight, ack windows, max-ack-pending, 1 to 5 MB payloads, instance reuse, fan-out memory, OOM, ephemeral consumers, KV timeouts, settlement and fetch errors, and the Go timer trap. Pair with cosmonic-nats for building and, on Desktop, cosmonic-sandbox for deployment.

### cosmonic-kafka

Before (1015 characters):

> Build a Kafka-driven WebAssembly component for Cosmonic on the cosmonic:kafka@0.5.0 driver, where the host owns every client and the workload binding grants broker, credential, group and topics. Pick one of the four golden templates (handler consumer, the default; HTTP producer; pull service; transactional; Rust), write the code against the async WIT surface, declare the binding, create the topics, deploy and verify. Use when the user says produce to Kafka, publish to a topic, Kafka producer, webhook to Kafka, ingest gateway, consume Kafka, Kafka consumer, process each record, filter, validate, notify, sink, dead-letter, DLQ, consumer group, consume-transform-produce, enrich a topic, aggregate, batch, pipeline, seek, pause, rebalance, commit offsets, exactly-once, transactional, read-process-write, idempotent, payments, inventory, or anything else on Kafka, Redpanda, Confluent, MSK, Event Hubs, topics, partitions, brokers, librdkafka or rdkafka. Pair with cosmonic-sandbox (the build and deploy loop).

After (668 characters):

> Build Kafka producers, consumers, webhook gateways, record handlers, DLQs, consumer groups, pipelines, and exactly-once transactions for Kafka, Redpanda, Confluent, MSK, or Event Hubs. Use cosmonic:kafka@0.5.0 on a wasmCloud v2 host that serves it: the host owns clients, and bindings grant brokers, credentials, groups, and topics. Covers four Rust templates, async WIT, provisioning, deployment, verification, filtering, validation, notifications, sinks, enrichment, aggregation, batches, seek, pause, rebalance, offsets, and idempotent read-process-write flows. Explains librdkafka and rdkafka host boundaries. On Desktop, pair with cosmonic-sandbox for deployment.

### cosmonic-sandbox

Before (1011 characters):

> Build and run MCP servers, HTTP APIs, web UIs, webhooks, background services, agent harnesses and typed tools for agents, and apps that call local AI models as sandboxed WebAssembly workloads on the local Cosmonic Desktop. Use this skill whenever the user asks to build an MCP server for any local or remote app with a scriptable API, service, or data source, like Adobe After Effects, Photoshop, or an interface to NATS, Kafka, Postgres, or another supported API, or to build, deploy, or run an app, API, site, bot, or service locally, even if they never mention Cosmonic, wasmCloud, Wasm, or a sandbox. Also use it whenever generated or untrusted code must execute, reach the network, or keep running after this session; compile it to a Wasm component and deploy it with the cosmonic MCP tools, never as a host-native npm/stdio/osascript process. Not for one-off local commands that touch no network. Defaults to Rust. Uses wasmCloud v2 and the cosmonic MCP server only, never wadm, wasmCloud v1, or wormhole.

After (692 characters):

> Build, deploy, or run local apps, APIs, sites, bots, webhooks, services, MCP servers, agent harnesses, typed agent tools, and local AI integrations on Cosmonic Desktop. Applies even when the request does not mention Cosmonic or Wasm, including MCP servers for apps such as Adobe Illustrator, After Effects, or Photoshop, and services such as NATS, Kafka, or Postgres. Run generated or untrusted code that needs the network or must outlive the session as sandboxed WebAssembly through the cosmonic MCP server, never as a host-native npm, stdio, or osascript process. Excludes one-off local commands with no network. Defaults to Rust and wasmCloud v2; excludes wadm, wasmCloud v1, and wormhole.

## Wording changes beyond descriptions

The [complete diff](moved-skills.diff) lists every before and after line in every
moved file, including frontmatter and link changes. No other moved file text was
changed. The changes are:

1. All five imported `metadata.version` placeholders become `2.0.0`.
2. The Go, NATS, and Kafka compatibility fields name the required interfaces and toolchains. Desktop remains a supported host with its specific starter and air-gap conditions.
3. The Go introduction applies to async WASI p3 on wasmCloud v2. Its deployment handoff is conditional on Desktop. Two image-inspection instructions use the already documented `wasm-tools component wit` check. The related-skill entry describes Desktop deployment without product tool names and directs other hosts to their own deployment tools. The upstream reference title says wasmCloud v2.
4. The NATS introduction applies to hosts serving wasmcloud:nats, and its sandbox handoff is conditional on Desktop. Scaffolding names the upstream template source and delegates Desktop starter operations to the product skill. Binding instructions use the host's workload and manifest. The run heading covers wasmCloud v2; build, logs, publish, and apply steps use the host's tools while preserving Desktop defaults and error behavior.
5. The NATS pattern reference replaces the two Desktop tool names with the product-skill handoff and upstream templates. The four general NATS reference prefaces make the operator-versus-guest boundary apply to the driver. The concepts preface calls the corrections driver-specific and identifies nats.yaml as Desktop's host setting. Existing license notices remain intact.
6. The NATS architecture README makes Desktop deployment conditional and describes the interface on any supporting wasmCloud v2 host. Its connection-ownership note refers to the driver.
7. The Kafka introduction applies to hosts serving cosmonic:kafka, with a conditional Desktop handoff. Scaffolding uses the released upstream template source. The build and run paragraph preserves binding-failure behavior while removing Desktop MCP calls. Publishing uses a digest-pinned OCI image and the appropriate host manifest, with Control and Desktop paths called out.
8. The Kafka pattern reference delegates Desktop scaffolding to the product skill. Its troubleshooting reference keeps Desktop's apply and validation errors but removes the product MCP tool names.
9. The Desktop skill adds a fallback to the user's replacement interface skill and says to preserve disabled skills. Its README points to the new eval runner and the interfaces shelf.
10. WIT, WebAssembly, and Rust skill links now point to `references/`. Their 20 reference files moved without text edits.

Desktop-only settings, air-gap behavior, starter facts, and calibrated limits stay
identified as Desktop details. Released technical claims were otherwise preserved.
All new prose uses sentence case, plain words, and no dashes setting off clauses;
quoted released prose and the source diff retain their original punctuation.

| Skill | Original files unchanged | Original files edited |
| --- | ---: | ---: |
| `wit-interface-design` | 6 | 1 |
| `webassembly-component-development` | 7 | 1 |
| `rust-development` | 7 | 1 |
| `wash` | 0 | 1 |
| `helm-charts` | 0 | 1 |
| `cosmonic-wasmcloud-brand-guidelines` | 0 | 1 |
| `cosmonic-go` | 0 | 2 |
| `cosmonic-nats` | 2 | 7 |
| `cosmonic-nats-tuning` | 1 | 1 |
| `cosmonic-kafka` | 1 | 3 |
| `cosmonic-sandbox` | 23 | 2 |

In total, 47 original files are byte-identical and 21 have the listed edits.

## Remaining plan work

This branch completes the requested local shelves, marketplace, frontmatter,
lint, CI scaffold, contract move, and documentation. The broader plan still
needs these separate changes:

- agent-integrations must pin this public repository by tag, commit, and tree hash, remove or replace its editable skill folders, build the platform packages and master catalog, and update contract capture. It was not modified here.
- Desktop, Cosmo, Control, and cosmonic-mcp must consume the pins and use marketplace plugins for Claude. Desktop needs the MCP off switch, duplicate-install handling, preserved user choices, and scope conflict handling for team pins. Grant-based selection and air-gap delivery still need downstream implementation.
- No release tag or publishing action was performed. Maintainers must configure CI credentials, run model evals and live contract tests, review the shared version, and publish before consumers can pin it.
- No unshipped feature skills were added. Workflows and the Desktop guide follow the private-fork rule. New Agent SDK, agent-tool, workload, MCP-server, Cosmo, and Control skills, and the larger wash rewrite, are outside this migration.
- The old duplicate skills repository, upstream links to moved folders, and external registries still need updates. No external repository or service was changed.
- Dependency enable/disable behavior was checked in the current docs, not exercised against user installs. No dependency declarations or automatic base installation are claimed.

## Final tree

The tree includes all files intended for review. It omits Git internals, Python
bytecode, local virtual environments, and generated eval reports.

```text
skills/
├── .claude-plugin/
│   └── marketplace.json
├── .github/
│   └── workflows/
│       └── skills.yml
├── base/
│   ├── .claude-plugin/
│   │   └── plugin.json
│   ├── cosmonic-wasmcloud-brand-guidelines/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   └── SKILL.md
│   ├── evals/
│   │   ├── trigger-1/
│   │   │   └── case.yaml
│   │   └── trigger-2/
│   │       └── case.yaml
│   ├── helm-charts/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   └── SKILL.md
│   ├── rust-development/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   ├── references/
│   │   │   ├── api-design.md
│   │   │   ├── documentation.md
│   │   │   ├── error-handling.md
│   │   │   ├── naming.md
│   │   │   ├── project-and-tooling.md
│   │   │   ├── safety-and-performance.md
│   │   │   └── types.md
│   │   └── SKILL.md
│   ├── wash/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   └── SKILL.md
│   ├── webassembly-component-development/
│   │   ├── references/
│   │   │   ├── async.md
│   │   │   ├── composition-and-building.md
│   │   │   ├── core-concepts.md
│   │   │   ├── gotchas-and-runtime.md
│   │   │   ├── language-interop.md
│   │   │   ├── patterns-and-best-practices.md
│   │   │   └── testing-debugging-performance.md
│   │   └── SKILL.md
│   └── wit-interface-design/
│       ├── references/
│       │   ├── async-and-resources.md
│       │   ├── capability-grants.md
│       │   ├── conventions.md
│       │   ├── errors-and-enums.md
│       │   ├── http-derived-patterns.md
│       │   └── versioning.md
│       └── SKILL.md
├── contracts/
│   ├── README.md
│   └── mcp-tools.json
├── docs/
│   ├── migration-report.md
│   ├── moved-skills.diff
│   └── validation-output.txt
├── interfaces/
│   ├── .claude-plugin/
│   │   └── plugin.json
│   ├── cosmonic-go/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   ├── references/
│   │   │   └── upstream.md
│   │   └── SKILL.md
│   ├── cosmonic-kafka/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   ├── references/
│   │   │   ├── cosmonic-kafka.md
│   │   │   ├── patterns.md
│   │   │   └── troubleshooting.md
│   │   └── SKILL.md
│   ├── cosmonic-nats/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   ├── references/
│   │   │   ├── nats-concepts.md
│   │   │   ├── nats-jetstream.md
│   │   │   ├── nats-security.md
│   │   │   ├── nats-server.md
│   │   │   ├── patterns.md
│   │   │   └── wasmcloud-nats.md
│   │   ├── LICENSE-MIT
│   │   ├── README.md
│   │   └── SKILL.md
│   ├── cosmonic-nats-tuning/
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── evals/
│   │   │   ├── trigger-1/
│   │   │   │   └── case.yaml
│   │   │   └── trigger-2/
│   │   │       └── case.yaml
│   │   ├── references/
│   │   │   └── nats-tuning.md
│   │   └── SKILL.md
│   └── evals/
│       ├── trigger-1/
│       │   └── case.yaml
│       ├── trigger-2/
│       │   └── case.yaml
│       └── trigger-3/
│           └── case.yaml
├── products/
│   ├── control/
│   │   └── README.md
│   ├── cosmo/
│   │   └── README.md
│   └── desktop/
│       ├── .claude-plugin/
│       │   └── plugin.json
│       ├── cosmonic-sandbox/
│       │   ├── assets/
│       │   │   └── skeletons/
│       │   │       └── rust-http/
│       │   │           ├── .wash/
│       │   │           │   └── config.yaml
│       │   │           ├── deploy/
│       │   │           │   └── deploy.yaml
│       │   │           ├── src/
│       │   │           │   ├── index.html
│       │   │           │   └── lib.rs
│       │   │           ├── .gitignore
│       │   │           ├── Cargo.lock
│       │   │           ├── Cargo.toml
│       │   │           └── README.md
│       │   ├── evals/
│       │   │   ├── evals.json
│       │   │   └── trigger-queries.json
│       │   ├── references/
│       │   │   ├── agents-and-tools.md
│       │   │   ├── composition.md
│       │   │   ├── crds.md
│       │   │   ├── http-trigger.md
│       │   │   ├── local-ai.md
│       │   │   ├── mcp-servers.md
│       │   │   ├── oci-registry.md
│       │   │   ├── patterns-and-smoke-tests.md
│       │   │   ├── recipes.md
│       │   │   ├── templates.md
│       │   │   ├── upgrading-p3-async-runtime.md
│       │   │   └── wasm-crate-compat.md
│       │   ├── scripts/
│       │   │   └── smoke.sh
│       │   ├── README.md
│       │   └── SKILL.md
│       └── evals/
│           ├── trigger-1/
│           │   └── case.yaml
│           ├── trigger-2/
│           │   └── case.yaml
│           └── trigger-3/
│               └── case.yaml
├── scripts/
│   ├── bump-version.py
│   ├── check-plugins.py
│   ├── lint.py
│   └── requirements.txt
├── .gitignore
├── CONTRIBUTING.md
├── EMBARGOED.md
├── LICENSE
├── README.md
└── VERSION
```
