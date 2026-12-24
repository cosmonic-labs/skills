# Project Structure, Testing, and Tooling

## Contents

- Cargo.toml Metadata
- Module Organization
- Feature Flags
- Test Organization
- Test Naming
- Property-Based Testing
- Clippy Lints
- Rustfmt Configuration
- Pre-Commit Checks

## Cargo.toml Metadata

```toml
[package]
name = "my-crate"
version = "0.1.0"
edition = "2024"
rust-version = "1.94"  # minimum supported Rust version (MSRV)
authors = ["Author Name <email@example.com>"]
description = "Brief description of the crate"
documentation = "https://docs.rs/my-crate"
repository = "https://github.com/user/my-crate"
license = "MIT OR Apache-2.0"
keywords = ["keyword1", "keyword2"]
categories = ["category1"]

[dependencies]
# Use specific versions or version ranges
serde = { version = "1.0", features = ["derive"] }

[dev-dependencies]
# Test-only dependencies
```

## Module Organization

```
src/
├── lib.rs          # Public API, re-exports
├── error.rs        # Error types
├── types.rs        # Core types
├── internal/       # Private implementation
│   ├── mod.rs
│   └── helpers.rs
└── tests/          # Integration test helpers
```

## Feature Flags

- Use feature flags for optional functionality
- Name features clearly without placeholder words
- Document features in Cargo.toml and README

```toml
[features]
default = []
serde = ["dep:serde"]
json = ["dep:serde_json"]
```

## Test Organization

```rust
// Unit tests in the same file
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_basic_functionality() {
        // ...
    }
}

// Integration tests in tests/ directory
// tests/integration_test.rs
```

## Test Naming

```rust
#[test]
fn function_name_condition_expected_result() {
    // e.g., parse_valid_input_returns_value
}
```

## Property-Based Testing

Consider using `proptest` or `quickcheck` for property-based tests:

```rust
use proptest::prelude::*;

proptest! {
    #[test]
    fn roundtrip_serialization(value: MyType) {
        let serialized = serialize(&value);
        let deserialized = deserialize(&serialized)?;
        prop_assert_eq!(value, deserialized);
    }
}
```

## Clippy Lints

If the project already sets lints (a `[lints]` table in `Cargo.toml` or `[workspace.lints]`, or `#![warn(...)]` attributes in `lib.rs` or `main.rs`), follow it and don't add your own. For a new crate, the set below is a reasonable starting point. Treat `clippy::pedantic`, `clippy::nursery`, and `missing_docs` as advisory: `pedantic` is noisy, `nursery` holds unfinished lints, and `missing_docs` suits a published library more than a binary or component. Adopt them only if the project agrees, and allow individual lints that don't fit.

```rust
#![warn(
    clippy::all,
    clippy::pedantic,
    clippy::nursery,
    missing_docs,
    rust_2018_idioms,
)]

#![allow(
    clippy::module_name_repetitions,  // if needed
)]
```

## Rustfmt Configuration

If the project has a `rustfmt.toml`, use it as it is. For a new crate, create one:

```toml
edition = "2024"
max_width = 100
use_small_heuristics = "Default"
```

These options are all stable, so stable `cargo fmt` applies them.

### Stable or nightly rustfmt

Use the rustfmt the project's configuration and CI call for:

- **Stable `cargo fmt`** is right when every option in `rustfmt.toml` is stable, or there is no `rustfmt.toml`.
- **`cargo +nightly fmt`** is required when `rustfmt.toml` uses unstable options: `unstable_features = true`, or options such as `imports_granularity`, `group_imports`, `wrap_comments`, or `format_code_in_doc_comments`. Stable rustfmt warns about those options and ignores them, so its output won't match a CI job that formats with nightly. Projects like this usually format with nightly in CI (for example, `cargo +nightly fmt -- --check`) while `rust-toolchain.toml` pins a stable compiler for everything else.

To tell which applies, read the project's `rust-toolchain.toml`, `rustfmt.toml`, and the format step in its CI workflow, rather than assuming either. A project that needs nightly rustfmt needs only that component: `rustup toolchain install nightly --profile minimal --component rustfmt`.

## Required: Run Before Committing

Run these before every commit, in the form the project defines them. The project's CI is the authority: run locally what CI runs, with the same flags, toolchain, and targets, and make it pass. Where the project's `rust-toolchain.toml`, `rustfmt.toml`, `Cargo.toml` lint table, or CI workflow differs from this list, follow the project.

```bash
# Format (required). Use cargo +nightly fmt when rustfmt.toml uses unstable options
cargo fmt

# Lint (required: must pass with no warnings)
cargo clippy -- -D warnings
# For a WebAssembly component, lint for its target
cargo clippy --target wasm32-wasip3 -- -D warnings

# Test (required)
cargo test

# Verify docs build
cargo doc --no-deps
```

Code that fails formatting, clippy, or tests should not be committed.
