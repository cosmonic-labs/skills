# Skills for WebAssembly, wasmCloud, and Cosmonic

This repository is the source for released Cosmonic skills, their Claude Code
marketplace, and their plugin manifests. Skills use the Agent Skills format and
keep their existing names. The shared version is in [VERSION](VERSION).

## Shelves

| Shelf | Folder | Skills | Purpose |
| --- | --- | --- | --- |
| WebAssembly and wasmCloud | [webassembly](webassembly) | `wit-interface-design`, `webassembly-component-development`, `rust-development`, `wash`, `helm-charts` | WIT interface design, WebAssembly component development, Rust, wash, and Helm charts |
| Brand | [brand](brand) | `cosmonic-wasmcloud-brand-guidelines` | Cosmonic and wasmCloud colors, typography, and diagrams |
| Cosmonic interfaces | [interfaces](interfaces) | `cosmonic-go`, `cosmonic-nats`, `cosmonic-nats-tuning`, `cosmonic-kafka` | Components on wasmCloud v2 hosts serving the required interfaces |
| Products | [products/desktop](products/desktop) | `cosmonic-sandbox` | Build, deploy, and verify through Cosmonic Desktop |
| Products | [products/cosmo](products/cosmo) | None yet | Released Cosmo CLI skills |
| Products | [products/control](products/control) | None yet | Released Control skills |

WebAssembly, brand, and interface skills do not call Desktop MCP tools.
Interface skills retain useful Desktop examples, starter details, measured
limits, and air-gap notes; those details apply to that host. Product skills can
use their product's tools. The Desktop skill requires a running Desktop instance
and its registered MCP server; installing the plugin provides the skill, not the
application or server.

Work for unshipped features stays out of this repository under the
[embargo rule](EMBARGOED.md).

## Marketplace

The marketplace name remains `cosmonic-labs-skills`. Existing plugin names remain
valid, so marketplace installs keep the same plugin identifiers. If you installed
skills by direct URL or from a local clone, see
[Upgrade from 1.x](#upgrade-from-1x).

| Plugin | Skills |
| --- | --- |
| `cosmonic-desktop` | `cosmonic-sandbox` |
| `cosmonic-interfaces` | All four interface skills |
| `cosmonic-go` | `cosmonic-go` only |
| `cosmonic-nats` | `cosmonic-nats` only |
| `cosmonic-nats-tuning` | `cosmonic-nats-tuning` only |
| `cosmonic-kafka` | `cosmonic-kafka` only |
| `webassembly-skills` | `webassembly-component-development`, `wit-interface-design` |
| `rust-skills` | `rust-development` |
| `wasmcloud-skills` | `wash` |
| `helm-skills` | `helm-charts` |
| `brand-guidelines` | `cosmonic-wasmcloud-brand-guidelines` |

The bundle and single-skill plugins read the same interface folders. There are no
copied plugin skill trees. Each manifest explicitly lists its skills; a bundle
root also contains single-skill manifests without enabling those plugins.

## Install a product plugin

After this release is published, run these commands in your shell:

```sh
claude plugin marketplace add cosmonic-labs/skills
claude plugin install cosmonic-desktop@cosmonic-labs-skills
claude plugin install cosmonic-interfaces@cosmonic-labs-skills
```

Adding the marketplace registers the catalog. Install the plugins you want
separately. For general component work, also install:

```sh
claude plugin install webassembly-skills@cosmonic-labs-skills
claude plugin install rust-skills@cosmonic-labs-skills
claude plugin install wasmcloud-skills@cosmonic-labs-skills
```

Use `--scope project` on install commands to select project scope. In a running
Claude Code session, run `/reload-plugins` after shell commands, or restart the
session. To try an unpublished checkout, substitute its absolute path for
`cosmonic-labs/skills` in the marketplace-add command.

The current schema supports `dependencies`, including version constraints.
These plugins leave it unset so users can choose and replace skills independently;
a disabled required dependency can prevent its dependent plugin from loading.
See the [dependency reference](https://code.claude.com/docs/en/plugins/dependencies.md).

## Upgrade from 1.x

Version 2.0.0 moves every skill from the repository root into a shelf folder. The
marketplace name and plugin IDs are unchanged, so marketplace installs only need
`claude plugin marketplace update cosmonic-labs-skills` and a `claude plugin update`
for each installed plugin (see [Updates and team settings](#updates-and-team-settings)). Direct URLs and local-clone paths to the old root folders no
longer resolve. Update each one to the new folder:

| 1.x path | 2.x path |
| --- | --- |
| `webassembly-component-development` | `webassembly/webassembly-component-development` |
| `wit-interface-design` | `webassembly/wit-interface-design` |
| `rust-development` | `webassembly/rust-development` |
| `wash` | `webassembly/wash` |
| `helm-charts` | `webassembly/helm-charts` |
| `cosmonic-wasmcloud-brand-guidelines` | `brand/cosmonic-wasmcloud-brand-guidelines` |

For example, `https://github.com/cosmonic-labs/skills/tree/main/rust-development`
becomes `https://github.com/cosmonic-labs/skills/tree/main/webassembly/rust-development`,
and `~/skills/wash` becomes `~/skills/webassembly/wash` after you pull the clone.

## Replace one interface skill

For example, to use your own Kafka skill while keeping the other three:

```sh
claude plugin disable cosmonic-interfaces@cosmonic-labs-skills
claude plugin install cosmonic-go@cosmonic-labs-skills
claude plugin install cosmonic-nats@cosmonic-labs-skills
claude plugin install cosmonic-nats-tuning@cosmonic-labs-skills
```

Then install or enable your Kafka skill through your normal plugin workflow.
Keep the interface bundle off while any of its single-skill alternatives are on;
otherwise the same skill loads under two plugin namespaces. Disable or uninstall
`cosmonic-kafka` too if you installed it separately. Desktop handoffs allow the
user's chosen replacement skill.

Plugin switches do not control skills served by Desktop over MCP. Desktop still
needs the downstream off switch for its instructions, skill listing, and resource
URIs. Installers must preserve disabled or removed skills across updates.

## Updates and team settings

Auto-update is off by default for third-party marketplaces. In Claude Code, open
`/plugin`, select **Marketplaces**, select `cosmonic-labs-skills`, and turn on
auto-update. To refresh the listing and update a plugin now:

```sh
claude plugin marketplace update cosmonic-labs-skills
claude plugin update cosmonic-desktop@cosmonic-labs-skills
```

Run the plugin-update command for each installed plugin you want to update, then
`/reload-plugins`. Refreshing the marketplace alone does not update installed
plugins. See [install and update](https://code.claude.com/docs/en/plugins/install.md).

A team can declare the marketplace and enabled plugins in `.claude/settings.json`
or managed settings:

```json
{
  "extraKnownMarketplaces": {
    "cosmonic-labs-skills": {
      "source": {
        "source": "github",
        "repo": "cosmonic-labs/skills"
      }
    }
  },
  "enabledPlugins": {
    "cosmonic-desktop@cosmonic-labs-skills": true,
    "cosmonic-interfaces@cosmonic-labs-skills": true
  }
}
```

After a release tag exists, add `"ref": "v2.0.0"` to the source object to select
that release, or use its full commit in `sha`. Review pin updates in the team repo.
Do not let a product installer silently change a team's pin or enabled plugin
choices. The downstream installer must handle conflicting scopes explicitly.

## Downstream builds

Downstream builds, including the packages for other agent platforms, Desktop,
and cosmonic-mcp, must pin this repository by release tag, commit, and tree hash
and build from these shelves, never from a second copy of the skill text.

Claude integrations should install marketplace plugins instead of writing a second
copy into `~/.claude/skills`. Other agents can consume the same Agent Skills
folders through their existing platform builds.

Each Desktop release updates the public [MCP contract](contracts/README.md).
See [CONTRIBUTING.md](CONTRIBUTING.md) for checks and shared version bumps.

## License

[Apache-2.0](LICENSE). The adapted NATS references retain their bundled
[MIT license](interfaces/cosmonic-nats/LICENSE-MIT).
