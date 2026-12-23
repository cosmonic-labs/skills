# NATS tuning guide - `wasmcloud:nats@0.1.0`

How to tune each of the seven `wasmcloud:nats` patterns (published as starter templates in
cosmonic-labs/awesome-cosmonic and in Cosmonic Desktop), and how to read the
errors you may meet on the way. Every recommendation here was measured: 186 test
cells at 16 KiB payloads on a 512 MiB host with NATS 2.12 and JetStream, then
dedicated sizing runs at 1 MB, 2 MB, and 5 MB payloads. **All seven patterns pass at all four sizes once configured**;
this guide is the configuration.

Two facts orient everything else:

1. **Small messages mostly need nothing.** At ≤16 KiB, six of the seven
   patterns run clean on stock settings. Only fan-out needs its capacity sized
   to the burst.
2. **Large messages are a memory problem wearing a networking costume.** At
   ≥1 MB the errors you see usually name NATS (`nats: IO error`,
   `disconnected from NATS`) while the actual cause is a memory limit: the
   NATS server's memory, the host's guest budget, or in-flight bytes. Size memory
   first, then tune knobs.

---

## 1. Where each knob lives

Configuration spans four layers, and an error at one layer usually names a
different one. Know which layer a knob belongs to before changing it.

| # | Layer | Where it lives |
|---|---|---|
| 1 | **NATS server**: `max_payload`, `max_pending`, `write_deadline`, server memory | server config, plus pod resources on Kubernetes (see §4; a Helm chart may not expose every key) |
| 2 | **JetStream stream**: `max_msg_size`, `max_bytes` | the stream itself (`nats stream edit`) |
| 3 | **Workload binding**: grants, subscriptions, capacity, ack window, timeouts | the workload manifest's `hostInterfaces[].config` |
| 4 | **Host / component**: guest memory budget, heap, warm pool | the host's memory settings (Helm values on Kubernetes, host settings on Desktop) + `components[]` in the manifest |

### The binding config keys

The complete key set the host plugin accepts, grouped by who sets them.

**Connection and identity** (declared by the host operator, never the workload:
on Cosmonic Control in the hostgroup's `wasmcloud-nats` plugin entry, where a
binding that sets no `servers` dials the hostgroup's data-plane NATS server; on
Desktop in `nats.yaml`):
`servers`, `name`, `jetstream-domain`, `inbox-prefix`,
`creds` (alias `creds-file`), `jwt`, `nkey-seed` (alias `nkey`),
`username` (alias `user`), `password`, `token`,
`tls-ca`, `tls-cert`, `tls-key`, `tls-first`.

**Grants** (operator-declared ceilings, deny-by-default - a workload may ask
for a subset, never more):
`subject-allow`, `stream-allow`, `bucket-allow`.

**Workload behaviour** (set in the workload manifest, within the grant):
`ack-mode`, `request-timeout-ms`, `max-in-flight`,
`subscription-capacity`, `subscription-capacity-bytes`,
`max-ack-pending`, `max-deliver`,
`jetstream-subscriptions`, `core-subscriptions`, `kv-watches`, `component`.

Three grant behaviours worth knowing before the first deployment:

- The grants are **separate on purpose**. Publishing to a subject does not
  grant reading the stream that captures it.
- `stream-allow` on its own reaches nothing readable: stored messages are
  checked against `subject-allow` too. Grant the subjects a stream stores
  alongside the stream, or reads return empty rather than erroring.
- `inbox-prefix` belongs per named binding, never host-wide - two workloads
  sharing an inbox consume each other's replies. Unset is better still.

### The three derivations to know by heart

**Byte budget admits `capacity ÷ payload` messages.** At the 32 MiB
`subscription-capacity-bytes` default: 2,048 messages at 16 KiB, **32 at 1 MB,
16 at 2 MB, 6 at 5 MB**. Above ~1 MB the byte budget, not the message count, is
the binding constraint.

**The JetStream ack window derives from bytes:**

```
max_ack_pending = min(max-in-flight × 2, subscription-capacity, capacity_bytes ÷ per_message_bytes)
                  floored at 16
```

`per_message_bytes` is the stream's `max_msg_size` where it sets one, otherwise
the server's `max_payload` - the worst case. Setting the stream's
`max_msg_size` near your real message size is the single cheapest fix in this
guide: it makes the window derive correctly on its own. The floor of 16 cannot
be undercut by capacity alone - set `max-ack-pending` explicitly, or set
`max-in-flight` below 8.

**The host-wide backlog ceiling is `guest memory ÷ 4`,** shared by every
subscription on the host - 128 MiB on a 512 Mi host. Past it, deliveries shed
with `reason="host memory budget"`. Capacity and host memory can only be chosen
together.

---

## 2. Tuning by use case

### 2.1 Core subscriber (`core-subscriber`)

Cheapest consumer; no ack, no redelivery. The one knob that matters is
`subscription-capacity`, and the rule is: **size it to the burst, not the
rate**. It is denominated in messages, so the protection it buys is
`capacity ÷ (arrival − drain)` seconds.

- Stock capacity is 1024 messages; a handler slower than arrival needs
  capacity above the whole burst (a 10,000-message burst wants
  `subscription-capacity` above 10,000). The shed warning prints
  `would_have_absorbed=` - the host telling you the capacity that fits the
  observed window. Use it.
- `max-in-flight` is the memory guard on this pattern's delivery path: each
  in-flight delivery beyond the warm pool occupies its own fresh instance, so
  resident memory scales with `max-in-flight × instance footprint`.
  `poolSize: 1` + `max-in-flight: "8"` measured clean at 1,000 msg/s on a
  512 Mi host; raise `max-in-flight` only alongside host memory sized for it
  (§5).
- At ≥1 MB payloads the byte budget binds first (see §1 and §3); a
  single subscriber at 5 MB holds at most 6 undelivered messages at the
  default.
- If losing a message matters, this is the wrong pattern; use
  `jetstream-consumer` - JetStream paces delivery by acknowledgement, so a
  slow consumer is throttled instead of overrun.

### 2.2 Request / reply (`request-reply`)

The most forgiving pattern measured: clean at every size tested, including
5 MB, on stock settings.

- **Set `poolSize` for latency.** Unset means cold instantiation per
  request: Go measured p50 3,190 µs cold, where Rust measured 458 µs at the
  same 10,000 req/s (a Rust instance is ~1 MiB and far cheaper to build).
  `poolSize: 8` took the Go number to **433 µs at 10,000 req/s**. Small
  payloads only; see §5.
- Concurrency is bounded by `max-in-flight` - each request occupies an
  instance until it replies, so this is the real admission limit.
- At ≥1 MB, raise the **caller's** timeout to 5-10 s; a 5 MB reply takes
  longer to move, and the caller sees a timeout, not an error.
- Scale out with a queue group; requests round-robin. Verified clean at 1, 2,
  and 3 replicas with no duplication.
- Core NATS has no error channel. Put failure detail in the reply body or
  headers; a handler error alone leaves the caller to time out.

### 2.3 JetStream consumer, push (`jetstream-consumer`)

The safe default for anything that matters - and the pattern with the most
moving parts at large payloads. Three settings make it clean at every size
measured:

1. **Use a queue group, always.** The fourth field of
   `jetstream-subscriptions` is the group, and it makes the consumer
   **durable**:

   ```yaml
   jetstream-subscriptions: LOAD:load.push.>:new:workers
   #                        stream:filter   :policy:queue group
   ```

   An ephemeral push consumer is deleted by the server after **120 s** of
   inactivity; at large payloads a slow guest trips this, the consumer
   vanishes, and delivery stops with no error logged (the signature is
   `cons=N→0`). The queue group also distributes deliveries across
   replicas.

2. **Give the NATS server memory** (§4). JetStream at ≥1 MB payloads wants
   a 4 Gi broker pod, and an undersized broker reports itself as client-side
   errors - size it before touching client knobs.

3. **Size the client buffer in messages against your payload:**
   `subscription-capacity: 64` at 1 MB, `32` at 2 MB, `16` at 5 MB (each ≈
   64-80 MB of buffer). Add `request-timeout-ms: "10000"` - large publishes
   and acks need it.

Also: redelivery is real. Handlers must be idempotent, and a handler that
always fails will redeliver until `max-deliver` bounds it. Under
`ack-mode: auto` the host owns the settle - an explicit ack from the guest
returns `ack-owned-by-host` (`in-progress` still works to extend ack-wait).
Settling is one-shot only on success: a settle the server *rejected* leaves the
handle usable, and retrying it is correct; `already-settled` means the work was
already done.

### 2.4 JetStream worker, pull (`jetstream-worker`)

The pattern to prefer at large payloads: the worker sets the pace. One rule
dominates:

- **`fetch(batch)` materializes `batch × message size` in host memory.** The
  default batch of 100 at 1 MB is 100 MB in a single fetch. Use **batch 4** at
  1-2 MB and **1-5 at 5 MB**. With that one change, pull ran clean at every
  size tested.
- Close fetched batches when done - settling messages does not release the
  batch handle.
- A fetch can be refused before anything is delivered. Two causes with
  different fixes: the server refused a request over the consumer's provisioned
  limits (`info` reports the limits to size against), or the host refused it
  because already-fetched messages hold the binding's whole memory budget -
  drop the `message-handle`s from earlier batches, since acking one does not
  release it. Either way, retrying unchanged fails the same way.
- Latency-critical paths belong elsewhere; the fetch round-trip adds delay.

### 2.5 KV store (`kv-store`)

Durable key/value with revisions and CAS. Solid at every size; the one failure
mode above 1 MB is a **publish-ack timeout**, not memory:

```
kv put failed: ack error: timed out: didn't receive ack in time
```

- Set `request-timeout-ms: "10000"` for values ≥1 MB; with it, 1 MB and
  2 MB values measured clean. At 5 MB plan for ~1 put/s and retry the
  occasional ack timeout.
- `keys` takes a subject-pattern filter (`>` for every key) and the listing is
  capped host-side at 1000; the page's `truncated` flag distinguishes a partial
  page from a complete one. Narrow the filter to walk a large bucket.
- Each put is a stream publish with an ack - this is not the pattern for high
  write rates or large blobs. At 5 MB a put lands at ~1/s.
- `get` on an absent, deleted, or purged key returns a typed status rather
  than an error or a hang.

### 2.6 KV watcher (`kv-watcher`)

The quietest pattern in the measurements: 100% watch delivery in every cell
measured, both languages, no tuning required.

- The manifest names the bucket and key filter under `kv-watches`
  (`appkv:>`).
- It shares KV's ack-timeout behaviour for its own writes; if the handler
  writes back to the bucket at ≥1 MB, carry the same
  `request-timeout-ms: "10000"`.
- Use it to react to changes. To read a value once, a plain `get` is far
  cheaper than a watch; and watch delivery follows KV semantics - a purge or
  history-trimmed key can collapse several logical changes into one event.

### 2.7 Fan-out (`fan-out`)

One inbound message becomes N outbound. Two rules, one for count and one for
bytes:

1. **Size capacity to the burst.** The in-host republish outruns any
   consumer's buffer at stock settings. For a 25× fan-out of a 2,000-message
   input (50,000 deliveries), `max-in-flight: "8192"` +
   `subscription-capacity: "65536"` measured **clean at 50,000/50,000** in
   Rust; in Go the amplifier's own input subscription also needs capacity
   sized to the burst (see §7). On Cosmonic Desktop, keep `max-in-flight` at
   or below 1000, because Desktop admits at most 1,000 concurrent instances and
   fails deliveries past that rather than queuing them.
   Each in-flight delivery beyond the warm pool occupies its own instance, so
   a large `max-in-flight` must be paired with host memory sized for it - on
   a small host, bound `max-in-flight` (8 measured clean at 512 Mi) and let
   `subscription-capacity` absorb the burst.
2. **Size host memory from the fan-out factor, not the message size.**
   Resident memory is ≈ fan-out × payload and grows linearly: measured peaks
   for ×25 fan-out were **860 Mi at 1 MB, 1,360 Mi at 2 MB, 2,676 Mi at
   5 MB**. A 512 Mi host cannot run ×25 at 1 MB at any setting; give the pod
   2 Gi at 1-2 MB and 4 Gi at 5 MB, and check the measured peak before
   assuming any knob will help.

---

## 3. Sizing rules, in one place

Given payload **M**, burst size **B**, and fan-out factor **F**:

```
in-flight bytes         ≈ max_ack_pending × M          (JetStream)
per-subscription buffer ≈ subscription-capacity-bytes  (default 32 MiB)
host backlog ceiling    = guest memory ÷ 4             (shared by ALL subscriptions)
fan-out resident        ≈ F × M                        (size the pod from this)
server                  max_payload ≥ M + headers;  max_pending ≥ 10 × M
stream                  max_msg_size ≈ M;  max_bytes ≥ B × M
```

And the five rules of thumb that held across every measured cell:

1. `max_payload` just above M, never the 64 MiB cap. The host plugin *reasons*
   from it, not just enforces it.
2. Always set the stream's `max_msg_size`. Cheapest single fix.
3. Size host memory from the fan-out factor, not the message size.
4. `poolSize` is a latency win at small payloads and a memory cost at large
   ones (§5).
5. Never leave the default heap at GiB scale for components that need MiB.

---

## 4. The NATS server itself

The server is the layer most likely to be wrong and the hardest to see: a
misconfigured or dying broker reports itself as a *client-side* error.

**Server memory is the setting that matters first.** The NATS pod default in
the measured Kubernetes setup (768 Mi) is sized for small messages; JetStream at ≥1 MB payloads wants **4 Gi**. An
undersized broker reports itself in the host plugin as `nats: IO error` or a
vanishing consumer, so **size the broker before you tune the client.**

One server profile covers all payloads 1-5 MB:

```
max_payload:    8388608     # 8 MB - NATS's recommended ceiling when raised.
                            # NOT the 64 MiB cap: the host plugin derives the ack
                            # window from this value (§1).
max_pending:   83886080     # 80 MB - ≥ 10× peak message size, or connections
                            # stall during bursts.
write_deadline: "10s"       # the server default; keep it explicit, because
                            # large writes stall under a shorter deadline.
```

And the stream:

```bash
nats stream edit LOAD --max-msg-size=8388608 --force   # ack window derives correctly
nats stream edit LOAD --max-bytes=24GB --force         # ≥ burst × payload, or
                                                       # `discard: old` drops messages
                                                       # BEFORE the consumer sees them
```

Two operational cautions:

- Where the deployment chart renders `nats-server.conf` without exposing these
  keys, they must be patched into the server's ConfigMap out of band - and **a
  `helm upgrade` re-renders the ConfigMap and reverts them silently**.
  Re-assert after every upgrade, and verify with the monitoring endpoint
  (`/varz`, grep `max_payload`).
- At ≥5 MB, NATS's own architectural advice is the **Object Store** pattern -
  chunk to 128 KB segments and publish a lightweight completion notification.
  Everything here makes 5 MB *work*; head-of-line blocking on shared subjects
  is why it may still not be the right design.

### Server sizing reference

| Payload | NATS pod memory | `max_payload` | `max_pending` | stream `max_msg_size` |
|---|---|---|---|---|
| ≤ 16 KiB | 768 Mi (the measured chart's default) | default (1 MB) | default | unset |
| 1-5 MB | **4 Gi** | 8388608 | 83886080 | 8388608 |

### Helm values baseline for any payload ≥ 1 MB (Kubernetes)

The keys below come from the chart used in the measured setup; map them onto your
own chart, or onto the host's memory settings on Desktop.

```yaml
nats:
  resources:
    limits:   { memory: "4Gi" }     # 1. size the BROKER first
runtime:
  resources:
    limits:   { memory: "2Gi" }     # 2. 4Gi if you fan out at 5 MB
    defaultHeapMemory: "64MiB"      # 3. a Go component needs ~2.3 MiB; never GiB scale
```

---

## 5. Instance reuse (`poolSize`)

`poolSize` keeps up to N instances warm and reuses them across deliveries,
and it applies to **every** delivery path in this set: request/reply, core
subscriptions, JetStream, and KV watches. Each template's deployment
manifests carry this guidance inline.

- **Small payloads: a large latency win.** Go request/reply p50 went
  3,190 µs → **433 µs** at 10,000 req/s with `poolSize: 8` - cold
  instantiation per delivery is the dominant cost for a ~2.4 MiB Go instance.
  Rust, at ~1 MiB per instance, measured 458 µs at the same rate without
  pooling.
- **Large payloads: a memory cost.** Warm instances each retain their heap
  and their last message, so resident memory scales with
  `poolSize × payload`. Leave it at 1 (or unset) above ~1 MB unless host
  memory is sized for that product.
- The floor exists regardless: any Go component needs ~2.3 MiB of linear
  memory per instance (Rust ~1 MiB), so the default heap must be ≥4 MiB.
- **A warm set does not cap concurrency.** A delivery the pool cannot take is
  served from a fresh ephemeral Wasmtime store, so `poolSize` alone leaves a burst free
  to spawn up to `max-in-flight` instances anyway. Pair `poolSize` with a
  bounded `max-in-flight` on push-delivery patterns: `poolSize: 1` +
  `max-in-flight: "8"` measured clean at 1,000 msg/s on a 512 Mi host.

### The state contract

Reuse is not just a performance knob; it changes what a handler may assume
about its own state.

- **`poolSize` unset (or 0) is a declaration, not an omission**: it says the
  component's state is ephemeral, and the host honours it with a fresh
  instance per delivery. It is the only setting under which a handler may
  assume per-message isolation.
- **With `poolSize` set, guest state survives across deliveries** - that is
  the point (connection pools, parsed configuration, lazily built runtimes
  stay warm) - so a handler must treat retained state as a cache: never as
  isolation, never as persistence, and never a place to leave per-message
  secrets. The handlers the starter templates ship are reuse-safe.
- **The declaration is enforced workload-wide.** A store holds every
  component linked into it, so the host pools an instance only when every one
  of those components opted in - a component that declared ephemeral state
  cannot acquire call-outliving state because a neighbour pooled the store.
- **Three bounds keep reuse honest.** `maxInvocations` retires an instance
  after N calls, so state - and the staleness of the environment and config
  frozen at instance build - cannot accumulate forever. A guest trap poisons
  the whole instance and every call in flight on it, so `maxConcurrency`
  (default 1) bounds the blast radius. And a background task the guest
  spawned but did not await carries forward on a warm instance - a guest
  that relies on teardown with the call should not be pooled.

---

## 6. Error catalogue

Every message below was produced on a measured run. The most important habit:
**at large payloads the error text usually does not name the cause** - diagnose
from the pairing of signatures, not from the loudest one.

### Backpressure and capacity

| You see | It means | Do |
|---|---|---|
| `core subscription is shedding … reason="backlog full" … would_have_absorbed=N` | This subscription's own buffer filled. | Set `subscription-capacity` to at least `N` (the host computed it for you). If `queued_bytes` ≈ `capacity_bytes`, raise `subscription-capacity-bytes` instead. Or raise drain rate (`poolSize`). |
| shed `reason="host memory budget"` | The **host-wide** ceiling (guest memory ÷ 4), not this subscription. | Raise host memory, lower per-subscription capacity, or split workloads across hosts. |
| `jetstream backpressure: subscription-capacity-bytes of N … derives max-ack-pending 0 … using 16 instead` | Per-message estimate is the server's `max_payload` (worst case), so the window floored. 16 × real payload is the true exposure. | Set the stream's `max_msg_size` near real message size, or pin `max-ack-pending`. |
| `slow=0` alongside `shed_total=6836` | Both are correct: `slow consumer` is the NATS client, `shed_total` is the host plugin, and the shed counter is windowed (~110 s). | Read `shed_total=` for shedding; never read one as the other. |

### The large-payload OOM signature

| You see | It means | Do |
|---|---|---|
| A storm of `NATS client error err=nats: IO error`, `nats: timed out`, `disconnected from NATS`, consumers rebuilding, and **no shed lines** | A process is being OOM-killed and the connection is collateral damage. These name NATS, so they read as a network or server fault; the network is fine. | On Kubernetes, confirm: `kubectl get pod -o jsonpath='{..lastState.terminated.reason}'` → `OOMKilled` (there is no host plugin log line for the kill). Then: size the NATS pod (§4), reduce in-flight bytes (`max-ack-pending`, `max-in-flight`, capacity), or raise host memory. |
| Duplicate deliveries: more messages received than sent | The guest cannot settle within ack-wait, so JetStream redelivers. Not loss - the opposite. | Raise drain rate (`poolSize`, `max-in-flight`) or lower delivery rate. Raising `max-ack-pending` alone makes it worse. |
| Delivery stops mid-run, no error; consumer count drops (`cons=N→0`) | An **ephemeral** push consumer idled >120 s and the server reclaimed it. | Use a queue group (durable): `jetstream-subscriptions: STREAM:filter:new:group`. |
| Loss and memory worsen run over run for no config reason; `nats consumer ls` shows several random-named consumers | Orphaned ephemeral consumers from prior crashes - each receives every message. | Delete them, then bounce the workload (an orphan cannot be told from the live one by name). A queue group avoids the whole class. |

### Startup and configuration refusals

| You see | It means | Do |
|---|---|---|
| `the component needs 2.3MiB of linear memory but --default-heap-memory is 1MiB` | Heap floor: a Go component needs ~2.3-2.4 MiB, Rust ~1 MiB. Appears in the host log (and on Kubernetes, in the replica's `Sync` condition), not on the deployment. | Set default heap ≥ 4 MiB for Go. |
| `unexpected argument '--insecure-registry' found` | Current hosts take a host-wide boolean flag instead. | `--allow-insecure-registries`; prefer `--oci-ca-path` where a CA bundle exists. |
| A config key the plugin does not read | Fails host startup rather than being silently ignored. | Check the key against the list in §1 - including its spelling. |
| Deployment refused for a config key the operator owns | The host runs in deny mode (on Cosmonic Control, the hostgroup's `workloadConfig: deny`, which is the default there; on Desktop, `workload_config: deny` in `nats.yaml`): a workload cannot set host-owned keys or widen a grant. | Take it to the operator; the grant lives in the host's plugin config (the hostgroup's plugin entry, or `nats.yaml` on Desktop), not the workload manifest. |

### JetStream storage

| You see | It means | Do |
|---|---|---|
| `could not create Stream: insufficient storage resources available (10047)` | Requested `max-bytes` exceeds `max_storage`, which the server auto-sizes **from free disk at startup** - a stale limit survives freeing space. | Free disk, then **restart NATS** so it re-detects. |
| `could not purge Stream: … permission denied (10051)` | Aftermath of a full disk: the store directory was recreated root-owned. Reads as a permissions bug; it is a disk bug. | In the measured Kubernetes setup the store is an `emptyDir`: delete the NATS pod to clear it, re-create streams, and size runs so it does not recur. |
| Loss with no host plugin warning at all | Stream `max-bytes` reached with `discard: old` - messages dropped before the consumer saw them. At 5 MB, a 1 GB stream holds ~200 messages. | `max_bytes ≥ burst × payload`. |
| `kv put failed: ack error: timed out: didn't receive ack in time` | Publish-ack timeout, not memory. The dominant KV failure at ≥1 MB. | `request-timeout-ms: "10000"`. |

### Settlement

| You see | It means | Do |
|---|---|---|
| `already-settled` | An ack/nak/term the server accepted retired the handle. The work was already done - never "retry is pointless". | Nothing; treat as success. A settle that *failed on the wire* leaves the handle usable, and retrying that one is correct. |
| `ack-owned-by-host` | The binding runs `ack-mode: auto`, so the host settles. | Remove the guest's explicit settle, or switch the manifest to manual ack. `in-progress` works in either mode. |
| A pull request refused, nothing delivered | Over the consumer's provisioned limits (`info` reports them), **or** already-fetched messages hold the binding's memory budget (`info` says nothing). | Size the request against `info`; or drop `message-handle`s from earlier batches - acking one does not release it. Retrying unchanged fails the same way. |

### Build-time (Go)

| You see | It means | Do |
|---|---|---|
| `wasm trap: async-lifted export failed to produce a result` | `time.Sleep` (or any Go runtime timer) inside an async-lifted export. | Await the host clock instead - `wasi:clocks/monotonic-clock@0.3.0` (the wasmCloud Go SDK's `sleep` package does exactly this). Never park on a Go timer in a handler. |
| Generated package has **zero functions**, exit 0 | You used standalone `wit-bindgen-go`, which silently drops every `async func`. | Use componentize-go; all functions come back. The `make verify` target and CI check catch the resulting empty component. |
| `package 'wasi:cli@0.2.8' not found. known packages: …` | Passing `-d` alongside `-w` silently drops discovered WIT paths. | Vendor the deps into the project's own `wit/deps/`. |
| `go.mod` suddenly says `module wit_component` and your requires are gone | `componentize-go bindings` rewrites `go.mod` for SDK-based projects. | Harmless in these templates (the module *is* `wit_component`); in an SDK project, restore `go.mod` and use `build` only. |
| `failed to find export of interface 'wasi:http/incoming-handler@0.2.8'` | A dependency's `componentize-go.toml` merged its default world into yours. | Pass `-w` explicitly (the templates' Makefiles do). |

### Measurement traps

If you instrument your own runs, four things produce confident wrong answers:
a peak-memory reading of `0` on a multi-second run is a failed read, not a
measurement; a peak equal to the limit is a lower bound (censored), not a peak;
shedding cells vary ~17% run to run, so verdicts need two runs; and receipts
read after the fact may have aged out of the stream - read them during or right
after a run.

---

## 7. What was measured

The prescriptions in §2 come from a 186-cell test matrix on a `kind` (Kubernetes
in Docker) cluster running on Podman: a 512 Mi host, NATS 2.12.8 with JetStream, `wasmcloud:nats@0.1.0`, both
language tracks. The failure shapes are below, because knowing *how* a pattern
fails is what tells you which knob to reach for. Read them with the caveats in
§6 "Measurement traps": verdicts are reliable, counts on a shedding cell are
not.

**Guest baselines.** Resident memory before any load was about 98 Mi for Rust
and about 315 Mi for Go on the same host, so idle memory adds to the §3
load estimates and is not a host plugin constant. Measure your own component. A
garbage-collected guest's residency is also elastic, so a peak observed under
one budget cannot be used to size that budget.

### Core subscriber

| load | Rust | Go |
|---|---|---|
| 1,000 msgs, 0 B, stock | CLEAN 1000/1000 | CLEAN 1000/1000 |
| 10,000 msgs, 0 B, stock | **CLEAN 10000/10000** | **LOSS 3,960/10,000** |
| 10,000 msgs, `capacity=65536` | CLEAN | **CLEAN 10000/10000** |
| 16 KiB x 10,000 | CLEAN, 110 Mi peak | CRASH, OOMKilled |

The single most important cell in the matrix: at stock
`subscription-capacity` (1024), a guest draining about 566 msg/s against about
2,000 msg/s of arrivals **shed 60%**. Raising capacity above the burst width
fixed it at every admission setting tested, and sweeping `max-in-flight` from
1 to 8192 moved delivery by noise. The buffer in front of the semaphore is what
overflows, not the semaphore.

### Request / reply

| load | result |
|---|---|
| 5,000 requests, 1 replica | CLEAN 5000/5000 |
| 5,000 requests, 2 replicas (queue group) | CLEAN 5000/5000 |
| 5,000 requests, 3 replicas (queue group) | CLEAN 5000/5000 |

Delivery stayed at exactly the request count as replicas scaled rather than
multiplying. The only pattern CLEAN at every replica count tested, in both
languages.

### Fan-out

| shape | Rust | Go |
|---|---|---|
| 200 in x 25 = 5,000 out, stock | LOSS 2,180 (56% lost) | LOSS 1,257 (75% lost) |
| 1,000 in x 25 = 25,000 out, stock | **LOSS 6,972 (72% lost)** | **LOSS 2,073 (92% lost)** |
| 2,000 in x 25 = 50,000 out, `capacity=65536` | **CLEAN 50,000/50,000** | LOSS 46,425 (7% lost at the amplifier's input) |

Read the last row carefully. Raising the *receiver's* capacity fixed Rust
completely and took Go from 6% delivery to 93%. The remaining 7% was the
amplifier's **own input subscription** shedding, which no receiver-side knob
touches, so capacity has to be sized at every hop a burst traverses.

### JetStream consumer, push

| load | core push | **JetStream push** |
|---|---|---|
| 50,000 msgs, stock knobs | LOSS 15,785 (68% lost) | **CLEAN 50,000/50,000** |
| 50,000 msgs, `max-in-flight=8192` | LOSS 15,551 | **CLEAN 50,000/50,000** |
| 2,000 msgs @ 36 KiB | (not run) | **CLEAN 2,000/2,000** |

All 12 JetStream cells in the burst stress tests were CLEAN. The reason is
structural: JetStream paces delivery by *settlement*, so a slow consumer is
throttled rather than overrun. That backpressure is what core push lacks.

### JetStream worker, pull

| load | result |
|---|---|
| 1 MB messages, `fetch(100)` | CLEAN 100/100 |
| **5 MB messages, `fetch(100)`** | **CRASH, host OOMKilled, 0/50, both languages** |
| 25 MB messages, `fetch(100)` | CRASH (expected) |

`fetch(100)` on 5 MB messages asks the host to materialize **500 MB** in one
call. It killed the host, and every co-tenant workload's connection with it,
identically in Rust and Go, which is what proves it is in the host plugin rather than
a guest fault. Size the batch to the payload (§2.4), or use `fetch-with-limits`
with a byte bound.

### KV store

| operation | result |
|---|---|
| put / get / update (CAS) / delete | CLEAN, about 333 op/s serial |
| 20-op batch with watch | `ok=20 err=0 watch_receipts=20` |
| `history()` on a key with no history | **hangs the guest call indefinitely** |

Operations are serial per handler invocation, so throughput is bounded by
round-trip latency rather than by admission. The `history()` hang pins the
instance and its admission permit, so treat that call as unsafe until it is
fixed.

### KV watcher

| load | result |
|---|---|
| 20 KV writes | 20 watch events delivered (100%) |
| across every KV cell in the matrix | no drops observed |

The one thing that never lost an event in either language. Peak host memory
stayed flat, so the watch itself costs effectively nothing.

---

## References

- Per-pattern measured limits: §7 above. The same tables, alongside the
  templates themselves, are published at
  https://github.com/cosmonic-labs/awesome-cosmonic/tree/main/components/nats
- [NATS server configuration](https://docs.nats.io/reference/config) - `max_payload`, connection limits
- [Sizing & resources](https://docs.nats.io/learn/deployment/sizing-and-resources) - `max_pending` ≥ 10× peak message size
- [Slow consumers](https://docs.nats.io/learn/resilient-clients/slow-consumers) - client buffer tuning
- [NATS Object Store](https://docs.nats.io/learn/object-store/) - the recommended pattern at ≥5 MB
