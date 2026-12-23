# rust-http skeleton

A minimal, **builds-clean** Rust HTTP component for Cosmonic Desktop, built with `wash build` and deployed with `cosmonic_workload_apply`. It exports the WASI
**Preview 3** `wasi:http/handler@0.3.0` interface (via the `wasip3` crate), so a deployed workload is
**warm-pool capable**: set `poolSize` in `deploy/deploy.yaml`. Use it as a starting point: `cp -r`
it and edit.

```bash
cp -r assets/skeletons/rust-http /abs/path/<your-project>
cd /abs/path/<your-project>
# rename the crate in Cargo.toml + the .wasm name in .wash/config.yaml, then:
wash build
# (Windows before 10 1709: use oci.localhost.cosmonic.sh:8200; bare .localhost names don't resolve there)
wash oci push --insecure oci.localhost:8200/apps/<your-project>:0.1.0 \
  ./target/wasm32-wasip2/release/<your_crate>.wasm
```

Then have your agent apply `deploy/deploy.yaml` (edit the name first) with the `cosmonic` MCP
server's `cosmonic_workload_apply` tool, and the app is live.

`deploy/deploy.yaml` is a ready-to-apply flat `Workload` (rename `rust-http-skeleton` throughout to
match your crate), so a `cp -r`'d skeleton deploys offline without hand-authoring a manifest. For a
manifest walkthrough, or for an app that needs other capabilities, see `references/recipes.md` §6 in the `cosmonic-sandbox` skill.

Routes: `/` serves `src/index.html`; `GET /api/echo?msg=hi` returns JSON. The `respond`, `echo`, and
`query_param` helpers are panic-free under the strict workspace lints; see `references/recipes.md` §2
before adding code, and §3/§4 for the p3 handler + outbound-HTTP idioms. For an app that needs
other capabilities (key-value, messaging, or several components), apply the delta from the skill's `references/templates.md`.
