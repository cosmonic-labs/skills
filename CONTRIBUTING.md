# Contributing

This repository holds published skills. Keep each skill name stable, choose the
top-level folder that matches its scope, and submit changes as pull requests here.

## Folder and file layout

Use `webassembly/<name>/` for general WebAssembly, wasmCloud, Rust, Go, and Helm
guidance, `brand/<name>/` for brand guidance, `interfaces/<name>/` for interface
skills, and `products/<product>/<name>/` for product operations. Each
skill has a `SKILL.md` and can include `references/`, `assets/`, `scripts/`, and
`evals/` when needed. Each plugin root also has an `evals/` folder of trigger cases. Keep reference links relative and working, and keep skill references under
`references/`.

The marketplace is `.claude-plugin/marketplace.json`. A plugin has its own
`.claude-plugin/plugin.json`, located at its source root:

- `webassembly/` owns `webassembly-skills`; its manifest selects the two component and WIT skills.
- The other `webassembly/` plugin manifests live in their skill folders.
- `brand/cosmonic-wasmcloud-brand-guidelines/` owns `brand-guidelines`.
- `interfaces/` owns `cosmonic-interfaces`; its manifest selects all three interface folders.
- Each interface folder also owns its single-skill plugin, with `skills: ["./"]`.
- `products/desktop/` owns `cosmonic-desktop` and selects `cosmonic-sandbox`.

A plugin path stays inside its source root, including after caching. Keep explicit
skill lists and avoid symlinks or parent-directory paths. Multi-skill and
single-skill plugins use the same canonical files. Do not add an implicit `skills/` directory beside an
explicit list; Claude loads it in addition to custom paths.

When the marketplace comes from GitHub, Claude Code installs a plugin by copying
its whole source root into the plugin cache (see the
[plugin loading reference](https://code.claude.com/docs/en/plugins/loading.md)).
A plugin whose root is a top-level folder therefore caches everything in that
folder, not just the skills it lists. Installing `webassembly-skills` also copies
`cosmonic-go`, `helm-charts`, `rust-development`, and `wash`, and `cosmonic-interfaces` copies
each interface folder's own manifest and evals. Only the listed skills load, so
the cost is disk space, not behavior. This is the trade-off for keeping one copy
of each skill with no symlinks. Keep top-level folders small, and keep large assets inside
the skill that uses them.

Every interface skill belongs to exactly two plugins: `cosmonic-interfaces` and
its own single-skill plugin. Every product skill belongs to exactly one product
plugin. The WebAssembly and brand plugins are exempt from that ownership rule.
Never rename a published plugin, because users' installs and team settings refer
to it by name. `cosmonic-interfaces` and the single-skill interface plugins are
mutually exclusive install choices, not two owners of the skill text.

## Frontmatter and descriptions

Only these top-level fields are allowed by the
[Agent Skills specification](https://agentskills.io/specification): `name`,
`description`, `license`, `compatibility`, `metadata`, and `allowed-tools`.
Put additional values such as `author`, `version`, and `hands_off_to` inside
`metadata`, whose values must be strings. For example, encode handoff names as a
space-separated string rather than a YAML list. Keep names under 65 characters,
matching their folder, and do not include `claude` or `anthropic` in a skill name.

Put the task's trigger words in the description's first sentence. Our enforced
cap is **1,024 Unicode characters**, the standard's limit; it is a ceiling, not a
target. Prefer shorter descriptions, keep the task boundary and important trigger
synonyms, and put detailed procedures in the body. Compatibility is at most 500
characters. Describe the required host interface rather than implying every
interface skill requires Desktop.

Use plain words, sentence case, and Oxford commas. Do not set off clauses with
dashes or add authorship footers or commit trailers. Preserve bundled third-party
license notices. Do not rewrite released technical guidance wholesale just to
change its style.

## Checks

Python 3.12 or newer and one small YAML parser are enough for repository lint:

```sh
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
.venv/bin/python scripts/lint.py
python3 scripts/check-plugins.py validate
```

The lint checks frontmatter fields and types, description length, names, top-level
folder ownership, explicit plugin paths, the absence of symlinks, eval presence, and
shared versions. It also checks Cosmonic Desktop tool names (the `cosmonic_*`
tools that Desktop's MCP server exposes). Skills in the `webassembly/`, `brand/`,
and `interfaces/` folders stay usable without Desktop, so no file in them,
including references and evals, may name a Desktop tool. Every Desktop tool named
under `products/` must exist in `scripts/fixtures/desktop-mcp-tools.json`, a
snapshot of the tools Desktop's MCP server exposes, with the Desktop version it
came from in `serverInfo`. Desktop's repository generates the snapshot. Refreshing
it is an ordinary pull request that needs no release; when a Desktop release
changes its tools, update it in the same pull request as any skill changes that
depend on it. Other tooling reads the snapshot at this path, so don't move or
rename it.

`check-plugins.py validate` runs `claude plugin validate --strict` on the
marketplace and all eleven plugin roots and reports every exit code. The current
baseline is Claude Code 2.1.349, pinned in the workflow. The schemas are documented
in the [plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference.md)
and the [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference.md).
`dependencies` is supported but unused, so users can disable the `cosmonic-interfaces`
plugin and choose their own alternatives.

Each plugin root has two or three `evals/<case>/case.yaml` trigger cases in the current
Claude plugin eval format. `products/desktop/cosmonic-sandbox/evals/` also holds
`trigger-queries.json` and `evals.json` output-quality scenarios; the
product plugin's cases use two positive queries and one negative query from those
trigger queries. The interface, WebAssembly, and brand cases come from the tasks
each skill describes. The `cosmonic-interfaces` plugin has three cases covering all three skills.

To run the trigger suite with your normal Claude credentials:

```sh
python3 scripts/check-plugins.py eval
```

This makes model calls. It uses one run per case, a threshold of 1, and
`--ablation none`, so skill activation is part of the score. It grants read and
skill tools only and keeps reports local in `.eval-results/`. These cases test
routing, not successful deployment or workload quality. The `cosmonic-sandbox`
output scenarios also need a running Cosmonic Desktop.

GitHub Actions runs lint and strict validation on every PR. It doesn't run the
trigger evals: they make model calls, and this repository holds no model API keys
or other credentials. If your PR changes a skill's description or triggers, run
the eval suite locally with your own Claude sign-in and note the result in the PR.

## Versions and releases

`VERSION` is the one repository version. Every `plugin.json`, the marketplace,
and every `metadata.version` use it. To prepare a release, choose the next
semantic version and run, for example:

```sh
.venv/bin/python scripts/bump-version.py 2.0.1
.venv/bin/python scripts/lint.py
python3 scripts/check-plugins.py validate
python3 scripts/check-plugins.py eval
```

Bump every plugin together, including unchanged WebAssembly and brand plugins,
multi-skill plugins, and single-skill plugins. Never bump just one manifest. The scripts
create no tag. Claude Code reads `plugin.json` versions for updates, and each
release gets a matching `vX.Y.Z` tag so teams can pin it.
