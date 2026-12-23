# Skills for WebAssembly, wasmCloud, and Cosmonic

This repository is the source for released Cosmonic skills, their Claude Code
marketplace, and their plugin manifests. Skills use the Agent Skills format and
keep their existing names. The shared version is in [VERSION](VERSION).

## Shelves

| Shelf | Folder | Skills | Purpose |
| --- | --- | --- | --- |
| WebAssembly and wasmCloud | [webassembly](webassembly) | `wit-interface-design`, `webassembly-component-development`, `rust-development`, `cosmonic-go`, `wash`, `helm-charts` | WIT interface design, WebAssembly component development, Rust, Go, wash, and Helm charts |
| Brand | [brand](brand) | `cosmonic-wasmcloud-brand-guidelines` | Cosmonic and wasmCloud colors, typography, and diagrams |
| Interfaces | [interfaces](interfaces) | `cosmonic-nats`, `cosmonic-nats-tuning`, `cosmonic-kafka` | Components on wasmCloud v2 hosts serving the required interfaces |
| Products | [products/desktop](products/desktop) | `cosmonic-sandbox` | Build, deploy, and verify through Cosmonic Desktop |

WebAssembly, brand, and interface skills do not call Desktop MCP tools.
Interface skills and `cosmonic-go` include useful Desktop examples, starter
details, measured limits, and air-gap notes; those details apply to that host. Product skills can
use their product's tools. The Desktop skill requires a running Desktop instance
and its registered MCP server; installing the plugin provides the skill, not the
application or server.

## Marketplace

The marketplace name remains `cosmonic-labs-skills`. Existing plugin names remain
valid, so marketplace installs keep the same plugin identifiers. If you installed
skills by direct URL or from a local clone, see
[Upgrade from 1.x](#upgrade-from-1x).

| Plugin | Skills |
| --- | --- |
| `cosmonic-desktop` | `cosmonic-sandbox` |
| `cosmonic-interfaces` | All three interface skills |
| `cosmonic-nats` | `cosmonic-nats` only |
| `cosmonic-nats-tuning` | `cosmonic-nats-tuning` only |
| `cosmonic-kafka` | `cosmonic-kafka` only |
| `webassembly-skills` | `webassembly-component-development`, `wit-interface-design` |
| `rust-skills` | `rust-development` |
| `cosmonic-go` | `cosmonic-go` |
| `wasmcloud-skills` | `wash` |
| `helm-skills` | `helm-charts` |
| `brand-guidelines` | `cosmonic-wasmcloud-brand-guidelines` |

The bundle and single-skill plugins read the same interface folders. There are no
copied plugin skill trees. Each manifest explicitly lists its skills; a bundle
root also contains single-skill manifests without enabling those plugins.

## Install a product plugin

Run these commands in your shell:

```sh
claude plugin marketplace add cosmonic-labs/skills
claude plugin install cosmonic-desktop@cosmonic-labs-skills
claude plugin install cosmonic-interfaces@cosmonic-labs-skills
claude plugin install cosmonic-go@cosmonic-labs-skills
```

`cosmonic-go` covers the Go builds that the Desktop skill hands off to. Adding the
marketplace registers the catalog. Install the plugins you want
separately. For general component work, also install:

```sh
claude plugin install webassembly-skills@cosmonic-labs-skills
claude plugin install rust-skills@cosmonic-labs-skills
claude plugin install wasmcloud-skills@cosmonic-labs-skills
```

Use `--scope project` on install commands to select project scope. In a running
Claude Code session, run `/reload-plugins` after shell commands, or restart the
session. To try a local checkout, substitute its absolute path for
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

For example, to use your own Kafka skill while keeping the other two:

```sh
claude plugin disable cosmonic-interfaces@cosmonic-labs-skills
claude plugin install cosmonic-nats@cosmonic-labs-skills
claude plugin install cosmonic-nats-tuning@cosmonic-labs-skills
```

Then install or enable your Kafka skill through your normal plugin workflow.
Keep the interface bundle off while any of its single-skill alternatives are on;
otherwise the same skill loads under two plugin namespaces. Disable or uninstall
`cosmonic-kafka` too if you installed it separately. The Desktop skill's
handoffs work with your replacement skill.

Plugin switches apply to Claude Code plugins only. They do not change the skills
that Cosmonic Desktop serves over its MCP server.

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

To pin a release, add `"ref": "v2.0.0"` to the source object, or use its full
commit in `sha`. Review pin updates in the team repository like any other
dependency change.

## Other agents

The skills use the Agent Skills format, so agents other than Claude Code can read
the same folders. Pin a release tag or commit and read the skills from this
repository rather than keeping a separate copy of the skill text. For Claude Code,
install the marketplace plugins instead of copying skills into `~/.claude/skills`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the layout, checks, evals, and version bumps.

## License

[Apache-2.0](LICENSE). The adapted NATS references retain their bundled
[MIT license](interfaces/cosmonic-nats/LICENSE-MIT).
