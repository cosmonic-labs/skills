# Build a tool

A **tool component** is a WebAssembly component that exports its own WIT interface. Each exported
function is one **tool**: a typed WIT function a model can call. A host reads the interface, offers
each function to the model as a tool definition, checks the model's JSON against the types, and
calls the function with real values. The tool's code never parses JSON, and the harness never
needs to know the tool's types.

Sources: `wit/cosmonic-agent/README.md` (What makes a component a tool), `tools.wit`,
`agent-tool-types.wit`, `components/units-tool/`, and the feature docs under
`wit/cosmonic-agent/docs/features/tool-documentation/` and `.../tool-progress/`.

Paths are in [cosmonic-labs/agent-sdk](https://github.com/cosmonic-labs/agent-sdk) at the release this skill describes. A bare `.wit` file name is in `wit/cosmonic-agent/`.

## 1. Write the interface

A whole tool, from `components/units-tool/wit/units.wit`:

```wit
/// Convert between units of measure. Needs no network and no files.
package example:units@0.1.0;

/// Temperature conversions.
interface temperature {
  /// A temperature scale.
  enum scale {
    /// Degrees Celsius.
    celsius,
    /// Degrees Fahrenheit.
    fahrenheit,
    /// Kelvin.
    kelvin,
  }

  /// Why a conversion failed.
  variant error {
    /// The value is below absolute zero. The payload says by how much.
    below-absolute-zero(string),
  }

  /// Arguments for `convert`.
  record convert-args {
    /// The temperature to convert.
    value: f64,
    /// The scale `value` is in.
    %from: scale,
    /// The scale to convert to.
    to: scale,
  }

  /// What `convert` returns.
  record convert-result {
    /// The converted temperature, rounded to two decimal places.
    value: f64,
  }

  /// Convert a temperature from one scale to another. Use it rather than
  /// doing the arithmetic yourself.
  convert: async func(args: convert-args) -> result<convert-result, error>;
}

/// A component that converts units, reaching nothing.
world converter {
  export temperature;
}
```

### How a host turns it into tools

These are the translation rules in the package design note. Write the WIT for them:

- **Every function** of each exported interface outside `wasi:*` and `cosmonic:agent/*` becomes a
  tool. Its name is the function name in snake case (a host may present another name), and its
  description is the function's doc comment. Say what it does **and when to use it**.
- **Take one record.** WIT has no doc comments on parameters, but has them on record fields. When
  the only parameter is a record, its fields are the arguments and each field's comment describes
  one. Write an `option` field's default into its comment.
- **JSON shape:** property names are the WIT names in snake case. `option<T>` may be omitted or
  `null`. A `bool` may be omitted and means `false`. A variant is `"case"` or `{"case": payload}`.
  Flags are a list of names.
- **Use real types.** An `enum` is a fixed list of choices the host enforces. Never take a `string`
  of JSON and parse it yourself.
- **Return a `result`.** Its `err` is an error the model reads and can act on, not a failed call, so
  word it to say what to change.
- **Results the model sees well:** a result record with a `text` field is shown as that text, with
  the other fields as a short JSON header. A field named `image`, a record of `media-type` and
  `data`, is passed to the model as an image.
- **Freeform text input:** a function whose single parameter is a `string` and whose doc comment has
  a paragraph starting `Freeform:` is offered with `text` input, the raw text the model wrote.
- **Not offered:** functions that take or return resources, streams, or futures have no JSON form.
- **A tool is not marked as a tool in its WIT.** Which components a session offers as tools is the
  host's decision, from its catalog.

### What a tool exports and imports

- Export your own interfaces and **nothing from `cosmonic:agent`**, with one exception:
  `tool-documentation`, which is metadata (step 5).
- Never export `cosmonic:agent/tools` from a tool you build. That interface is served by a host's
  tool dispatcher, or by a bridge to tools defined elsewhere, such as a bridge to MCP (Model Context
  Protocol) servers, which lists its own definitions and parses JSON itself.
- Import only what the tool needs. `cosmonic:agent/tool-reporting` (step 6) and the type-only
  `tool-progress-types` are the only `cosmonic:agent` imports a tool has.

For WIT design beyond these rules, load the `wit-interface-design` skill.

## 2. Implement it

A tool is a Rust library crate built as a `cdylib`, the library type Cargo builds into a `.wasm`
file. Its `Cargo.toml`:

```toml
[package]
name = "units-tool"
version = "0.1.0"
edition = "2024"

[lib]
crate-type = ["cdylib"]

[dependencies]
wit-bindgen = "0.64.1"   # default features include async

[profile.release]
opt-level = "s"
lto = true
strip = true
```

Without `crate-type = ["cdylib"]`, Cargo builds only an `.rlib` (a library other Rust crates link
against) and writes no component. Put the WIT
from step 1 in `wit/`, beside `Cargo.toml`. A tool that also calls WASI 0.3 interfaces, such as
`wasi:http/client`, adds `wasip3 = "0.12.0"`.

The code, from `components/units-tool/src/lib.rs`:

```rust
mod bindings {
    wit_bindgen::generate!({ path: "wit", world: "converter" });
}

use bindings::exports::example::units::temperature::{
    ConvertArgs, ConvertResult, Error, Guest, Scale,
};

struct Component;

impl Guest for Component {
    async fn convert(args: ConvertArgs) -> Result<ConvertResult, Error> {
        let kelvin = to_kelvin(args.value, args.from);
        if kelvin < 0.0 {
            return Err(Error::BelowAbsoluteZero(format!("{:.2} below absolute zero", -kelvin)));
        }
        let value = (from_kelvin(kelvin, args.to) * 100.0).round() / 100.0;
        Ok(ConvertResult { value })
    }
}

bindings::export!(Component with_types_in bindings);
```

Keep the logic in plain functions (`to_kelvin`, `from_kelvin`) so it tests on your machine with
`cargo test` (see [testing.md](testing.md)).

## 3. Build it and check its reach

```shell
cargo build --target wasm32-wasip3 --release      # or the project's configured target
wasm-tools component wit target/wasm32-wasip3/release/units_tool.wasm
```

For units-tool on `wasm32-wasip3`, the second command lists `export example:units/temperature@0.1.0`
and these imports, all from Rust's standard library:

- `wasi:clocks/types`, `monotonic-clock`, and `system-clock`
- `wasi:cli/environment`, `exit`, `types`, `stdout`, and `stderr`
- `wasi:cli/stdin`, `terminal-input`, `terminal-output`, `terminal-stdin`, `terminal-stdout`, and
  `terminal-stderr`

Nothing reaches the network or the filesystem.

**Where `stdin` and the terminal interfaces come from.** Code that can panic links the standard
library's panic message, and that output path brings in the whole list above. Every `async` export
can panic, so every async tool or harness built with `std` carries these imports, whatever its own
code does. Setting `panic = "abort"` does not remove them, because the message prints before the
abort. Step 4 says what a host needs to admit them.

## 4. Grants: what the tool can reach

A tool's reach is its **grants intersected with its imports**, decided before it runs.

| The tool imports | It needs a grant of |
| --- | --- |
| Nothing beyond the baseline (`wasi:clocks`, `wasi:random`, `wasi:cli/environment`, `exit`, `stdout`, `stderr`, type-only interfaces) | nothing |
| `wasi:cli/stdin`, `terminal-stdin`, `terminal-stdout`, or `terminal-stderr` (Rust's standard library, step 3) | an interface grant naming each one, on hosts that follow CONFORMANCE 3.3 as of 0.5.0 |
| `wasi:http/client` (outgoing HTTP), any `wasi:sockets`, or `wasi:sockets/ip-name-lookup` | allowed hosts. Name lookup counts as network reach, since a query can carry data |
| `wasi:filesystem` | a volume |
| Anything else | an interface grant naming exactly that interface |

- **Rust's standard-library imports need grants.** Hosts that follow CONFORMANCE 3.3 (section 3.3
  of `wit/cosmonic-agent/docs/features/subagents/CONFORMANCE.md`) as of 0.5.0 require four
  interface grants before they admit a `wasm32-wasip3` Rust tool, each naming one import exactly,
  with the version its import list shows: `wasi:cli/stdin@0.3.0`,
  `wasi:cli/terminal-stdin@0.3.0`, `wasi:cli/terminal-stdout@0.3.0`, and
  `wasi:cli/terminal-stderr@0.3.0` for units-tool. (A tool
  that also uses the `wasip3` crate imports them at its WASI version, such as `@0.3.2`.)
  `wasi:cli/types`, `terminal-input`, and `terminal-output` declare no functions, so they count as
  type-only interfaces and need nothing.
- **Grants are per component.** A tool's network and storage permissions belong to the component that
  serves it, never to the agent. A harness has no allowed hosts at all.
- **A grant for an interface the component does not import is dropped.** A tool that does not
  import `wasi:http` cannot reach the network whatever it is granted.
- **On a wasmCloud host,** the workload manifest carries a component's allowed hosts as
  `localResources.allowedHosts` (an explicit `[]` denies all), and its volumes beside them. Each
  host documents how a tool is added and granted.
- **Credentials:** a credential binding lets the host apply a credential to the tool's outbound
  requests, only to the destinations the binding names, without the value entering the component.
  Secrets are delivered into the component's memory instead. Prefer credentials.
- **Tool components are dispatched, never linked.** A host reaches a tool's exports only through its
  dispatcher, and serves its imports only from the tool's own grants.
- **Annotations are claims.** `tool-annotations` (`read-only`, `destructive`, `idempotent`,
  `open-world`) are the publisher's, unchecked unless the host checks them against the grants. They
  never authorize a call or a repeat.

Sources: `tool-component-types.wit` (`grants`), `wit/cosmonic-agent/docs/features/subagents/CONFORMANCE.md` 3.3, 3.4,
and 3.17, `docs/guides/portability.md` (One manifest, many hosts),
`components/minimal-agent/manifests/workload.yaml`, `world.wit` (`tool-provider`).

## 5. Carry the descriptions inside the component

A built component keeps its types but drops doc comments, which are what the model reads. Compose a
small generated docs provider into the tool, so the docs travel with the component's digest,
signature, and admission. This is unstable, behind `agent-tool-documentation`. You need
`wasm-tools`, **`wac`** (the WebAssembly Compositions tool, which links components into one by
connecting one's exports to another's imports), Node, and a checkout of agent-sdk at the release
you target (for `.github/scripts/wit/tool-documentation.mjs`, which writes the provider for its own
version).

Run these after the tool's last build step, and before you compute its digest, sign, or publish:

```shell
# 1. Encode the tool's WIT package, with its docs
wasm-tools component wit wit --wasm -o dist/package.wasm

# 2. Generate the provider
node <agent-sdk>/.github/scripts/wit/tool-documentation.mjs generate dist/package.wasm \
  -o dist/docs-provider.wasm

# 3. Compose it into the tool
wac compose compose.wac --dep local:tool=dist/tool.wasm \
  --dep local:docs=dist/docs-provider.wasm -o dist/tool.documented.wasm

# 4. Verify, reading the docs back as a host would without running guest code
node <agent-sdk>/.github/scripts/wit/tool-documentation.mjs verify dist/tool.documented.wasm \
  --package dist/package.wasm
```

`compose.wac`:

```wac
package local:documented;

let tool = new local:tool { ... };
let docs = new local:docs {};

export tool...;
export docs...;
```

Step 4 prints `"status":"ok"`, and `wasm-tools component wit dist/tool.documented.wasm` lists the
tool's export plus `export cosmonic:agent/tool-documentation@0.5.0`, with the imports unchanged.

- The package must match the exported functions exactly, down to field and case names. A host that
  finds a mismatch uses none of the docs and by default refuses the component.
- One package per tool in this version. Every host accepts up to 256 KiB; none accepts over 1 MiB.
- Editing a doc comment makes a new component digest, so it is a new release.
- Matching proves the docs describe the functions. It says nothing about whether the prose is
  accurate, and nothing here blocks prompt injection.
- A host that does not read the export yet may take the WIT package (`dist/package.wasm`) pinned as a
  second artifact beside the component. Publish it too when such a host is a target.

Source: `wit/cosmonic-agent/docs/features/tool-documentation/README.md` (For tool authors), `tool-documentation.wit`.

## 6. Report progress from a long call

Import `tool-reporting` (unstable, behind `agent-tool-progress`) and call `report` while your own
function runs. Your exported signatures do not change.

```wit
world browser {
    import cosmonic:agent/tool-reporting@0.5.0;
    export steps;
}
```

```rust
use crate::bindings::cosmonic::agent::tool_progress_types::{
    ToolProgress, ToolProgressCount, ToolProgressReport,
};
use crate::bindings::cosmonic::agent::tool_reporting::report;

for (i, step) in steps.iter().enumerate() {
    run_step(step).await?;
    report(ToolProgress::Report(ToolProgressReport {
        message: Some(format!("step {} of {} done", i + 1, steps.len())),
        count: Some(ToolProgressCount {
            done: (i + 1) as f64,
            total: Some(steps.len() as f64),
            unit: Some("steps".into()),
        }),
    }))
    .await;
}
```

Generate bindings with `features: ["agent-tool-progress"]` and `generate_all`.

- Each report is a **whole snapshot**, never an increment. A field you leave out clears it.
- Keep `done` from going down, both numbers finite and not negative, and each message one line under
  200 characters.
- `report` returns promptly whether or not anyone watches. Frames may be dropped or replaced.
- Reaching `total` does not finish the call; returning does.
- **Never put anything the model needs in progress.** The model never reads it and nobody journals
  it. Put it in the result.
- A host that predates the feature cannot bind the import. For those, publish a build without it, or
  compose in a no-op `tool-reporting` component ([testing.md](testing.md) shows one).

Source: `tool-reporting.wit`, `tool-progress-types.wit`, `wit/cosmonic-agent/docs/features/tool-progress/README.md`
(For tool authors).

## How a host serves the `tools` import

Useful for explaining what happens to the tool, and for writing a test double. A host's tool
dispatcher is a **tool provider**: it serves `tools` to the harness.

- `list` returns one `tool-def` per offered function across every tool component the session holds,
  and fails with `list-error` rather than returning an empty list when it cannot describe them.
- `call` checks JSON arguments against the schema, holds the call for a grantor if policy says so,
  dispatches it to the tool component on that component's own grants, and translates the typed
  result back into a `tool-response`.
- A host that offers tool components dispatches to them and never links them into the agent.
- A bridge composed directly into an agent is part of that agent: it runs on the agent's grants, and
  the host's approvals and audit do not see it.

Source: `tools.wit`, `wit/cosmonic-agent/README.md` (What makes a component a tool).

## Checklist

- [ ] One exported interface of your own; nothing exported from `cosmonic:agent` but
      `tool-documentation`
- [ ] Each function takes one record, has a doc comment that says when to use it, and returns a
      `result`
- [ ] `Cargo.toml` has `crate-type = ["cdylib"]` and `wit-bindgen` 0.64
- [ ] `wasm-tools component wit` shows only the imports the tool needs, plus the standard library's
- [ ] The grants you will ask for match the imports: hosts only for `wasi:http` or sockets, a volume
      only for `wasi:filesystem`, and, on hosts that follow CONFORMANCE 3.3 as of 0.5.0, interface
      grants for `wasi:cli/stdin` and the three `terminal-std*` interfaces
- [ ] Docs composed in and verified, or the WIT package published beside the component
- [ ] Logic tested with `cargo test`, and the built component invoked once (see [testing.md](testing.md))
