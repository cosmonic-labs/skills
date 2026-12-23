---
name: wash
description: "Use wash commands to build, run, and manage WebAssembly components and wasmCloud applications, or work with WIT definitions. Covers the wasmCloud Shell CLI, wash dev, wash wit update, and project layout."
license: Apache-2.0
---

# wash - wasmCloud Shell

This skill provides expertise in using the wasmCloud Shell (wash) CLI tool for developing and managing WebAssembly components and wasmCloud applications.

## Prerequisites

- `wash` version 2.0.0 or later
- Verify version with: `wash --version`

## Important Notes

**Do not use `cargo component` commands** (like `cargo component build`) when working with wasmCloud projects. Always use `wash` commands instead:
- Use `wash build` or `wash dev` for building components
- For plugins, build with `wash build --skip-fetch` (since wasmcloud:wash interface isn't published)

## Core Commands

### wash dev

Use `wash dev` to build your component once and serve it locally. This command:
- Builds the component and runs it on a local host, serving HTTP on `http://localhost:8000` by default (set `dev.address` in `.wash/config.yaml` to change it)
- Skips fetching WIT dependencies, so run `wash build` or `wash wit fetch` first if they are missing
- Does not watch files or reload: stop it and run it again after a change

Example:
```bash
wash dev
```

### wash wit update

Use `wash wit update` when there are mismatched WIT (WebAssembly Interface Types) definitions. This command:
- Updates WIT dependencies to resolve conflicts
- Synchronizes WIT definitions across your project
- Fixes version mismatches in component interfaces

Example:
```bash
wash wit update
```

## Common Workflows

### Starting a New Project using the HTTP Hello World template

1. `wash new https://github.com/wasmCloud/wasmCloud.git --name http-hello-world --subfolder templates/http-hello-world`
2. `cd http-hello-world`
3. Run `wash build` to build the code
4. Make changes to your code

### Expected Component Structure

A modern `wash new` Rust HTTP component can follow this structure:

```text
|
|-- .wash/
|   -- config.yaml
|-- manifests/
|   -- workloaddeployment.yaml
|-- src/
|   -- lib.rs
|-- wit/
|   -- world.wit
|-- Cargo.toml
|-- Cargo.lock
|-- wkg.lock
|-- README.md
```

### Fixing WIT Definition Conflicts

If you encounter errors about mismatched WIT definitions:

1. Run `wash wit update` to synchronize definitions
2. Review the updated WIT files
3. Continue with `wash build`

## Additional Resources

- wash is the primary CLI tool for the wasmCloud ecosystem
- It handles component building, testing, and deployment
- Supports both local development and production workflows
