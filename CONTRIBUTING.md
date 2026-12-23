# Contributing

Author and edit released skills in this repository. Keep each skill name stable,
choose the shelf that matches its scope, and submit changes here. Do not edit
a downstream packaging repository, a mirror, or a product's vendored copy as a second skill source.
Work for unshipped features follows [EMBARGOED.md](EMBARGOED.md).

## Shelf and file layout

Use `webassembly/<name>/` for general WebAssembly, wasmCloud, Rust, and Helm
guidance, `brand/<name>/` for brand guidance, `interfaces/<name>/` for Cosmonic
interface skills, and `products/<product>/<name>/` for product operations. Each
skill has a `SKILL.md` and can include `references/`, `assets/`, `scripts/`, and
`evals/` when needed. Keep reference links relative and working. Skill references live under
`references/` so downstream MCP consumers can include them.

The marketplace is `.claude-plugin/marketplace.json`. A plugin has its own
`.claude-plugin/plugin.json`, located at its source root:

- `webassembly/` owns `webassembly-skills`; its manifest selects the two component and WIT skills.
- The other `webassembly/` plugin manifests live in their skill folders.
- `brand/cosmonic-wasmcloud-brand-guidelines/` owns `brand-guidelines`.
- `interfaces/` owns `cosmonic-interfaces`; its manifest selects all four interface folders.
- Each interface folder also owns its single-skill plugin, with `skills: ["./"]`.
- `products/desktop/` owns `cosmonic-desktop` and selects `cosmonic-sandbox`.

A plugin path stays inside its source root, including after caching. Keep explicit
skill lists and avoid symlinks or parent-directory paths. Bundles and alternatives
use the same canonical files. Do not add an implicit `skills/` directory beside an
explicit list; Claude loads it in addition to custom paths.

When the marketplace comes from GitHub, Claude Code installs a plugin by copying
its whole source root into the plugin cache (see the
[plugin loading reference](https://code.claude.com/docs/en/plugins/loading.md)).
A bundle whose root is a shelf therefore caches every folder in that shelf, not
just the skills it lists. Installing `webassembly-skills` also copies
`helm-charts`, `rust-development`, and `wash`, and `cosmonic-interfaces` copies
each interface folder's own manifest and evals. Only the listed skills load, so
the cost is disk space, not behavior. This is the trade-off for keeping one copy
of each skill with no symlinks. Keep shelves small, and keep large assets inside
the skill that uses them.

Every interface skill belongs to exactly one interface bundle and its one
single-skill alternative. Every product skill belongs to exactly one product
plugin. The WebAssembly and brand plugins are exempt from that ownership rule
but must remain listed under their existing names. These alternatives are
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
license notices. Do not rewrite released technical guidance just to change its
style during a move.

## Checks

Python 3.12 or newer and one small YAML parser are enough for repository lint:

```sh
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
.venv/bin/python scripts/lint.py
python3 scripts/check-plugins.py validate
```

The lint checks frontmatter fields and types, description length, names, shelf
ownership, explicit plugin paths, the absence of symlinks, eval presence, and
shared versions. It scans
all files in the `webassembly/`, `brand/`, and `interfaces/` shelves for product
MCP tool names, including references and evals. Repository documentation and
`contracts/` are outside that skill rule. Product tool names must exist in `contracts/mcp-tools.json`.

`check-plugins.py validate` runs `claude plugin validate --strict` on the
marketplace and all eleven plugin roots and reports every exit code. The current
baseline is Claude Code 2.1.349, pinned in the workflow. The schemas are documented
in the [plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference.md)
and the [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference.md).
`dependencies` is supported but unused, so users can disable the interface bundle
and choose their own alternatives.

Each plugin has two or three `evals/<case>/case.yaml` trigger cases in the current
Claude plugin eval format. The original Desktop `evals.json` and
`trigger-queries.json` remain inside `cosmonic-sandbox` unchanged. The product
plugin suite reuses two positive queries and one negative query from that released
set. There were no released interface, WebAssembly, or brand eval files; their
cases come from the skill playbooks. The interface bundle has three cases covering all four skills.

To run the trigger suite with your normal Claude credentials:

```sh
python3 scripts/check-plugins.py eval
```

This makes model calls. It uses one run per case, a threshold of 1, and
`--ablation none`, so skill activation is part of the score. It grants read and
skill tools only and keeps reports local in `.eval-results/`. These cases test
routing, not successful deployment or workload quality. The released Desktop
output scenarios still need a host and its integration test environment.

GitHub Actions runs lint and strict validation on every PR. It doesn't run the
trigger evals: they make model calls, and this repository holds no model API keys
or other credentials. A maintainer runs the eval suite locally, with their own
Claude sign-in, before a release and on PRs that change a skill's description or
triggers, and notes the result in the PR.

## Versions and releases

Cosmonic maintainers own releases, the marketplace, CI, and the public contract.
The coordinating maintainer checks the Desktop contract update with the Desktop
release owner and records the downstream pin before publishing. The existing
marketplace owner contact remains in its manifest.

`VERSION` is the one repository version. Every `plugin.json`, the marketplace,
and every existing `metadata.version` use it. The initial shelf migration bumps
the marketplace from 1.0.0 to **2.0.0** because source paths change. The imported
skill baseline is the v1.3.1 skill release; that historical release number is not
a second version stream in this repository.

For the next release, choose the appropriate semantic version and run, for example:

```sh
.venv/bin/python scripts/bump-version.py 2.0.1
.venv/bin/python scripts/lint.py
python3 scripts/check-plugins.py validate
python3 scripts/check-plugins.py eval
```

Bump every plugin together, including unchanged WebAssembly and brand plugins,
bundles, and single-skill alternatives. Never bump just one manifest. A maintainer reviews the
checks, merges the release change, and publishes the matching `vX.Y.Z` repository
tag. No tag is created by these scripts. Claude reads `plugin.json` versions for
updates; the tag gives downstream consumers a stable release to pin.

Each Desktop release updates [contracts/mcp-tools.json](contracts/mcp-tools.json)
here. Downstream builds must pin the public tag, commit, and tree hash, read the
canonical shelves, and generate their catalogs and platform packages without
keeping an editable copy of the skill text. Claude installers must use the
marketplace and preserve disabled plugins, user replacements, and project pins.
