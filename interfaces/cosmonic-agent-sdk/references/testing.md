# Test a tool and a harness locally

Test in three layers: plain logic on your machine, the built component on its own, then the
component in a run against a host that plays the model. None of them need model credentials.

Sources: `components/minimal-agent/README.md` (Test), `docs/guides/building-a-harness.md` section
8, `tests/runner/README.md`, `xtask/src/main.rs`, and
`wit/cosmonic-agent/docs/features/tool-documentation/README.md`.

Paths are in [cosmonic-labs/agent-sdk](https://github.com/cosmonic-labs/agent-sdk) at the release this skill describes. A bare `.wit` file name is in `wit/cosmonic-agent/`.

## Check the reach on every build

```shell
wasm-tools component wit <component.wasm>
```

This lists every import and export. Fail the build on anything you did not intend, such as
`wasi:http/client`, `wasi:sockets`, or `wasi:filesystem` in a harness. An allowlist is safer than a
denylist, because a new import then needs a deliberate change.
`harnesses/shared/scripts/check-harness.mjs` is an allowlist check you can copy. For a
`wasm32-wasip3` build, add `types` to its `wasi:cli` pattern, since it does not list the type-only
`wasi:cli/types` that WASI 0.3 adds.

## Test a tool

### 1. Logic, with `cargo test`

Keep the work in plain Rust functions that the generated bindings call, and test those on your
machine's own target. Generated imports cannot run outside a component, so leave them out of unit
tests.

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn boiling_point() {
        assert_eq!(from_kelvin(to_kelvin(100.0, Scale::Celsius), Scale::Fahrenheit), 212.0);
    }
}
```

Run it with plain `cargo test`. This works when the `generate!` world only exports, as a tool's
does.

### 2. The built component, with `wasmtime run --invoke`

The Wasmtime CLI has WASI 0.3 and the component model's async support on by default from v46, so
`wasmtime run` needs no `-S p3` or `-W component-model-async` flag. `--invoke` calls one exported
function. Its arguments are written in **WAVE** (WebAssembly Value Encoding, a text form of WIT
values: records in braces, enum and variant cases by name):

```shell
$ wasmtime run --invoke 'convert({value: 100.0, from: celsius, to: fahrenheit})' units_tool.wasm
ok({value: 212})
$ wasmtime run --invoke 'convert({value: -500.0, from: celsius, to: kelvin})' units_tool.wasm
err(below-absolute-zero("226.85 below absolute zero"))
```

This exercises the real component with the real types, the way a host calls it after translating
the model's JSON. Use it to check each `result` case and each error message the model will read.

- A bare name (`convert`) works when only one exported interface has a function by that name. When
  two do, qualify it as `<package>/<interface>.<function>@<version>`:

  ```shell
  wasmtime run --invoke 'example:units/temperature.convert@0.1.0({value: 100.0, from: celsius, to: fahrenheit})' units_tool.wasm
  ```

- A tool that imports `wasi:http/client` needs `-S http`, or Wasmtime refuses to instantiate it at
  all. A tool that imports `wasi:filesystem` gets a folder with `--dir <host-path>::<guest-path>`:

  ```shell
  wasmtime run -S http --dir ./fixtures::/data --invoke 'list-dir("/data")' my_tool.wasm
  ```

  Wasmtime lets such a tool reach any address, so this checks what the tool does, not what its
  grants allow.

### 3. A tool that imports `tool-reporting`

Plain Wasmtime has no `cosmonic:agent/tool-reporting`, so `--invoke` fails with "function
implementation is missing". Plug in a no-op reporter for local runs with **`wac`** (the WebAssembly
Compositions tool, which links components into one by connecting one's exports to another's
imports). The reporter's world:

```wit
package local:noop-reporting;

world noop-reporting {
  export cosmonic:agent/tool-reporting@0.5.0;
}
```

Its whole implementation:

```rust
mod bindings {
    wit_bindgen::generate!({
        path: "wit",
        world: "noop-reporting",
        features: ["agent-tool-progress"],
        generate_all,
    });
}

use bindings::cosmonic::agent::tool_progress_types::ToolProgress;
use bindings::exports::cosmonic::agent::tool_reporting::Guest;

struct Noop;

impl Guest for Noop {
    async fn report(_progress: ToolProgress) {}
}

bindings::export!(Noop with_types_in bindings);
```

```shell
cargo build --target wasm32-wasip3 --release      # in the no-op crate
wac plug --plug noop_reporting.wasm my_tool.wasm -o my_tool.local.wasm
wasmtime run --invoke '<function>(<args>)' my_tool.local.wasm
```

Ship the unplugged component. The plugged one is for local runs only. To see the reports, print
them from the reporter instead of discarding them.

### 4. The docs, with `tool-documentation.mjs verify`

After composing the docs provider in ([tools.md](tools.md) step 5):

```shell
node <agent-sdk>/.github/scripts/wit/tool-documentation.mjs verify dist/tool.documented.wasm \
  --package dist/package.wasm
```

It prints `"status":"ok"` when a host's static read returns exactly your package. The composed
component still answers `--invoke` like the original.

### 5. In an agent run

Offer the tool to a harness on a host and ask a model to use it. The repository's test runner
(below) hosts only tool components that export `cosmonic:agent/tools` at 0.4.2 (its
`tool-under-test` world), or stub tools a test defines, so it cannot yet host a component that
exports its own interface.

## Test a harness

**The repository's test hosts run 0.4.2 harnesses.** `components/minimal-agent/test-host`,
`harnesses/shared/test-host`, and the `tests/runner` integration runner all bind
`cosmonic:agent@0.4.2`, and the runner builds its fixtures for `wasm32-wasip2`. A harness built
against 0.5.0 imports `@0.5.0` interfaces, which they do not serve. Use them as the pattern for a
test host of your own:

- Embed the `wasmtime` crate with its `component-model-async` Cargo feature. It is in the crate's
  default features; name it when you set `default-features = false`, as these hosts do.
- Call `Config::wasm_component_model_async(true)` on the engine's `Config`.
- Serve WASI 0.3 from `wasmtime-wasi` with its `p3` feature.

The runner's session-authorship tests already exercise the 0.5.0 `session` interface directly.

### 1. Logic, with `cargo test`

Cover the parts of a run that need no host: validation, journal shapes, tool ordering, and timeout
wording. minimal-agent does this with `cargo test`. For JavaScript, keep such rules free of host
imports and test them with Node, as `harnesses/shared/js` does.

### 2. A scripted test host

A harness imports `cosmonic:agent` interfaces, so plain Wasmtime cannot run it. The repository has
small Wasmtime hosts that play the model, the session store, and a few tools, and start every run
on a fresh instance, so anything kept in memory is gone, as it can be on a real host. For the 0.4.2
reference harness:

```shell
cd components/minimal-agent/test-host
cargo run -- ../target/wasm32-wasip2/release/minimal_agent.wasm
```

`harnesses/shared/test-host` does the same for the Codex and Pi harnesses. Script the cases that
matter: a cancelled run, a duplicate `run-id`, a tool that times out, and a restart in the middle of
a tool call.

### 3. Integration tests, with `cargo xtask agent-tests`

For 0.4.2 harnesses, from the agent-sdk root, with Node, Rust, and `wkg` 0.16.0:

```shell
cargo xtask agent-tests
```

It fetches the locked WIT, builds minimal-agent and the `fetch-tool` fixture, and runs the
`agent-test` crate (`tests/runner`). Each test builds a `Scenario` (the agent component, a message,
and scripted model replies), sets the agent's tool grants and each tool component's hosts and
folders, and calls `agent_test::run(&scenario).await?`. The returned `Finished` holds the typed
outcome, the host's record of dispatched calls, refusals, and HTTP requests, and the journal entry
kinds. Granted HTTP requests get fixture responses; nothing reaches a network.

```shell
cargo test --manifest-path tests/runner/Cargo.toml ungranted_tool_is_refused_before_dispatch
```

`tests/runner/tests/minimal_agent.rs` shows assertions on a call's arguments and result, a refused
tool or HTTP request, a granted folder, an unknown outcome, and tools added or removed mid-run.

## Test a host

If you are implementing a host rather than a harness or a tool, the `CONFORMANCE.md` file of each
feature under `wit/cosmonic-agent/docs/features/` is the contract, with numbered requirements and a
cases section to test against: `subagents`, `agent-communication`, `tool-documentation`,
`tool-progress`, and `session-authorship`.
