---
name: rust-development
description: "Write, review, refactor, or debug Rust code, Cargo projects, clippy and rustfmt output, traits, lifetimes, and .rs files. Covers naming, type safety, error handling, documentation, API and library design, performance, and tooling based on official Rust guidelines."
license: Apache-2.0
---

# Rust Development

This skill enforces new code or code changes to conform to proper Rust guidelines.

## When to Use

Activate this skill when:
- Writing new Rust code
- Reviewing or modifying existing Rust code
- Designing Rust APIs, libraries, or applications
- Refactoring Rust codebases

## Required Gates (Before Committing)

Run these before every commit, in the form the project defines them. The project's CI is the authority: run what it runs, with the same flags, toolchain, and targets. Where the project's `rust-toolchain.toml`, `rustfmt.toml`, lint table, or CI workflow differs from this list, follow the project.

```bash
cargo fmt                       # format (cargo +nightly fmt when rustfmt.toml uses unstable options)
cargo clippy -- -D warnings     # lint with no warnings (for a WebAssembly component, add --target wasm32-wasip3)
cargo test                      # tests pass
cargo doc --no-deps             # docs build
```

**Stable or nightly rustfmt:** stable `cargo fmt` is right unless the project's `rustfmt.toml` uses unstable options (`unstable_features = true`, `imports_granularity`, `group_imports`, `wrap_comments`). Stable rustfmt ignores those, so such a project formats with `cargo +nightly fmt`, and its CI does too. Check the project's CI format step rather than assuming either.

Code that fails formatting, clippy, or tests should not be committed. See [project-and-tooling.md](references/project-and-tooling.md) for lint settings, `rustfmt.toml` config, and choosing a rustfmt.

## Reference Files

Load the relevant file when working on the matching topic:

| Topic | File |
|-------|------|
| Naming conventions (RFC 430), case rules, conversion methods (`as_`/`to_`/`into_`), getter/iterator method conventions | [naming.md](references/naming.md) |
| Type safety (newtypes, primitive obsession, bitflags, builders) and trait implementations (`Clone`, `Debug`, `From`/`TryFrom`, `Deref` rules, object safety, Serde behind feature flags) | [types.md](references/types.md) |
| Error type requirements, `thiserror` for libraries, `anyhow` for applications, propagating with `?`, `let ... else` for early returns | [error-handling.md](references/error-handling.md) |
| Public-item docs, `# Arguments`/`# Errors`/`# Panics`/`# Safety`/`# Examples` sections, `#[doc(hidden)]` for implementation details | [documentation.md](references/documentation.md) |
| Minimizing `unsafe`, thread safety, `Drop` must not fail, avoiding allocations, iterators over indexing, `&str` over `String`, `Cow` | [safety-and-performance.md](references/safety-and-performance.md) |
| API design (no out-parameters, intermediate results, constructors as static methods, generics over concrete types, input validation) and forward compatibility (private fields, sealed traits) | [api-design.md](references/api-design.md) |
| `Cargo.toml` metadata, module organization, feature flags, test organization, property-based testing, clippy lints, `rustfmt.toml`, pre-commit checks | [project-and-tooling.md](references/project-and-tooling.md) |

## Guidelines Sources

These guidelines are based on:
- [Microsoft Rust Guidelines](https://microsoft.github.io/rust-guidelines/)
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/)
- [The Rust Programming Language Book](https://doc.rust-lang.org/book/)
- Rust community best practices

## Code Review Checklist

### Required
- [ ] Code passes `cargo clippy -- -D warnings` (for a WebAssembly component, `cargo clippy --target wasm32-wasip3 -- -D warnings`), and every check the project's CI runs
- [ ] Code is formatted with the project's rustfmt (`cargo fmt`, or `cargo +nightly fmt` when `rustfmt.toml` uses unstable options)
- [ ] Tests pass with `cargo test`

### Naming ([naming.md](references/naming.md))
- [ ] Follows RFC 430 case conventions
- [ ] Conversions use `as_`/`to_`/`into_` correctly
- [ ] No `get_` prefix on simple getters
- [ ] Iterator methods follow conventions

### Types ([types.md](references/types.md))
- [ ] Uses newtypes for distinct concepts
- [ ] Avoids bool/Option parameters with unclear meaning
- [ ] Implements appropriate standard traits
- [ ] Error types implement `Error + Send + Sync`

### Safety ([safety-and-performance.md](references/safety-and-performance.md))
- [ ] Minimizes `unsafe` code
- [ ] Documents safety invariants
- [ ] Validates inputs at boundaries

### Documentation ([documentation.md](references/documentation.md))
- [ ] All public items documented
- [ ] Examples compile and demonstrate usage
- [ ] Error/panic conditions documented

### Performance ([safety-and-performance.md](references/safety-and-performance.md))
- [ ] Avoids unnecessary allocations
- [ ] Uses iterators appropriately
- [ ] Takes references where ownership isn't needed

### Testing ([project-and-tooling.md](references/project-and-tooling.md))
- [ ] Unit tests for core logic
- [ ] Integration tests for public API
- [ ] Edge cases covered
