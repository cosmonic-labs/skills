# cosmonic-nats skill: architecture

On Desktop, `cosmonic-sandbox` owns the scaffold, build, push, apply, and verify loop.
This skill covers how to build a NATS-driven component
on the `wasmcloud:nats@0.1.0` interface: which of the seven patterns to start
from, the async WIT interface the guest codes against, the grant and subscription binding the
host enforces, and how to run it on a wasmCloud v2 host that serves the interface. Sizing and
the error catalogue live in the related skill, `cosmonic-nats-tuning`.

## File map

```
cosmonic-nats/
├── SKILL.md                     # the entry point: hard rules, pattern choice (with the trigger
│                                #   keywords), the interface, scaffold + handler, binding, run
├── README.md                    # this file
├── LICENSE-MIT                  # upstream license for the adapted NATS-general references
└── references/
    ├── patterns.md              # the seven patterns in depth: dial-in questions, shipped config,
    │                            #   local NATS setup, pitfalls, measured limits
    ├── wasmcloud-nats.md        # the interface: every WIT function + error variant, config keys by
    │                            #   layer, grants, Desktop's nats.yaml, Rust/Go idioms, nats CLI
    ├── nats-concepts.md         # NATS itself (adapted from kaustavdm/nats-skill SKILL.md)
    ├── nats-jetstream.md        # streams/consumers/KV/object-store field reference (adapted)
    ├── nats-security.md         # NKey, JWT/operator, permissions, TLS, auth callout (adapted)
    └── nats-server.md           # server config, clustering, leaf nodes, embedding (adapted)
```

## Provenance

- The seven patterns, their manifests, the build facts, and every measured number come
  from a measured test matrix: 186 measured configurations at 16 KiB payloads on a 512 MiB host running
  NATS 2.12 with JetStream, then sizing runs at 1 MB, 2 MB, and 5 MB, in Rust and Go.
  The same templates ship as Cosmonic Desktop's `rust-nats-*` and `go-nats-*` starters
  and are published in
  [awesome-cosmonic](https://github.com/cosmonic-labs/awesome-cosmonic/tree/main/components/nats).
- `references/nats-*.md` are adapted from
  [kaustavdm/nats-skill](https://github.com/kaustavdm/nats-skill) @ `cbdda37` (MIT,
  `LICENSE-MIT`), with cross-references updated to this directory and prefaced with
  corrections specific to this interface, the most important being that with it the guest never holds a NATS connection, so
  the `nats.go` snippets are the operator and tooling side.

## Design invariants

- **The guest never dials NATS.** Connection keys are the host's (`nats.yaml`); a
  manifest that carries one is refused. Everything in this skill assumes it.
- **Grants are deny-by-default and separate**, and lifecycle (streams, consumers,
  buckets) is out-of-band. A failure to connect to X is provisioning or a grant, not code.
- **Prefer the JetStream consumer when unsure.** It paces delivery by ack.
- **Numbers are measured.** Capacities, latencies, and memory peaks quoted here come from
  that test matrix; an estimate is labeled as one.
