---
name: webassembly-component-development
description: "Build, compose, run, test, or debug WebAssembly components, Wasm files, WASI, wasip3, and the component model. Covers native async, wasip2 and wasip1 fallbacks, wac and wasm-tools composition, WIT dependencies with wkg, wit-bindgen, and wash wit update, unknown imports, and version mismatches. Choose runtimes such as wasmtime, jco, or wasmCloud and work across Rust, JS/TS, Go, Python, and C/C++. For WIT API design, use wit-interface-design."
license: Apache-2.0
---

# WebAssembly Component Development

Build components against **WASI 0.3 (wasip3)**. It adds native async, `stream<T>` and `future<T>` to the component model, so most of the old workarounds (poll loops, `tokio_unstable`, third-party async runtimes) are no longer needed for new code. Fall back to wasip2 only when a runtime or dependency requires it.

## Key Defaults

- **Target:** `wasm32-wasip3` (Tier 2 in Rust, stable since 1.100.0). Use the `wasip3` crate for WASI bindings. If the project already configures a target (`.cargo/config.toml`, `.wash/config.yaml`, or a template), build with that. Gate p3-only code with `#[cfg(all(target_os = "wasi", target_env = "p3"))]`; `target_env` is `p2` on `wasm32-wasip2`, so that code is compiled out of a wasip2 build even when it uses the `wasip3` crate.
- **Build:** use `wash build` when the project has `.wash/config.yaml`. It runs that file's `build.command` and doesn't choose a target itself. For plugins use `wash build --skip-fetch` (the `wasmcloud:wash` interface isn't published). Otherwise `cargo build --target wasm32-wasip3 --release`.
- **Async:** use the component model's native async: `async fn` in exported handlers, `wit_stream` / `wit_future` for streams and futures, `wit_bindgen::spawn_local` for background tasks (enable the `wasip3` crate's `async-spawn` feature). Don't pull in `tokio` or `wstd` for new p3 code (see [async.md](references/async.md)).
- **Threading:** design single-threaded and avoid `rayon`. WASI 0.3.3 adds cooperative threading, but don't rely on `std::thread::spawn` until your toolchain and runtime both support it; where they don't, it returns an error.
- **Strings:** UTF-8. Avoid `as_encoded_bytes()`.
- **Version matching:** the runtime must implement the exact WASI 0.3.x versions your component imports. Check with `wasm-tools component wit component.wasm`.
- **wasmCloud docs:** use https://wasmcloud.com/docs/, never `/docs/v1/`.

## Reference Files

Load the relevant file when working on the matching topic:

| Topic | File |
|-------|------|
| Component Model, wasip3 vs wasip2, targets and worlds | [core-concepts.md](references/core-concepts.md) |
| Composition patterns, building with `wash` / `cargo`, `wac`, `.wash/config.yaml` | [composition-and-building.md](references/composition-and-building.md) |
| Languages and toolchains (Rust, JS/TS, Go, Python, C/C++) | [language-interop.md](references/language-interop.md) |
| Native async on wasip3: handlers, streams, futures, spawning; the wasip2 fallback (`tokio`, `wstd`) | [async.md](references/async.md) |
| Gotchas (threading, strings, networking), unknown-import errors, runtimes (wasmtime, jco, wasmCloud), version alignment | [gotchas-and-runtime.md](references/gotchas-and-runtime.md) |
| Testing with mock components, debugging workflow, error patterns, performance | [testing-debugging-performance.md](references/testing-debugging-performance.md) |
| Development practices, CI/CD, architecture patterns | [patterns-and-best-practices.md](references/patterns-and-best-practices.md) |
| Designing or reviewing WIT interfaces (naming, capability grants, errors, versioning) | the `wit-interface-design` skill |

## Related skills

- `wit-interface-design`: how to design the WIT contract.
- `wash`: the `wash build` / `wash dev` toolchain.
- `cosmonic-go`: Go components with `componentize-go` on async wasip3.
