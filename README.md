# Skills for WebAssembly, wasmCloud, and Cosmonic

Agent skills that teach coding agents such as Claude Code and Codex to build WebAssembly
components, run them on wasmCloud, and build and deploy through Cosmonic Desktop. Each skill is a
folder in the [Agent Skills](https://agentskills.io/specification) format: a `SKILL.md` with
optional references, assets, and scripts. This repository is also a Claude Code plugin
marketplace. Every skill and plugin shares the version in [VERSION](VERSION).

## Skills

Skills are grouped into top-level folders by what they need from your setup.

| Folder | Skills | Purpose |
| --- | --- | --- |
| [webassembly](webassembly) | `wit-interface-design`, `webassembly-component-development`, `rust-development`, `cosmonic-go`, `wash`, `helm-charts` | WIT (WebAssembly Interface Type) design, component development, Rust, Go components, the `wash` CLI, and Helm charts |
| [brand](brand) | `cosmonic-wasmcloud-brand-guidelines` | Cosmonic and wasmCloud colors, typography, and diagrams |
| [interfaces](interfaces) | `cosmonic-nats`, `cosmonic-nats-tuning`, `cosmonic-kafka`, `cosmonic-agent-sdk` | Components that use NATS, Kafka, or the Cosmonic Agent SDK through a host that provides the interface |
| [products/desktop](products/desktop) | `cosmonic-sandbox` | Build, deploy, and verify workloads through Cosmonic Desktop |

What each folder needs:

- **`webassembly/`** skills work with any agent and any host. `cosmonic-go` also
  covers Go builds on Cosmonic Desktop, including Desktop's offline Go toolchain.
- **`brand/`** needs nothing beyond the skill.
- **`interfaces/`** skills need a host that provides the interface. `cosmonic-nats` and
  `cosmonic-nats-tuning` use the `wasmcloud:nats` interface, which Cosmonic Desktop, wasmCloud
  v2.8 and later, and Cosmonic Control provide. `cosmonic-kafka` uses the `cosmonic:kafka`
  interface, which Cosmonic Desktop and Cosmonic Control provide. `cosmonic-agent-sdk` uses the
  `cosmonic:agent` WIT package and works with any host that implements it. Examples, starter
  templates, and measured limits that apply only to Desktop say so.
- **`products/`** skills drive a Cosmonic product through its tools. `cosmonic-sandbox` needs
  Cosmonic Desktop installed and running, with Desktop's `cosmonic` MCP server connected to your
  agent. Installing the plugin adds the skill, not Desktop itself.

## Plugins

The marketplace is named `cosmonic-labs-skills` and offers these plugins:

| Plugin | Skills |
| --- | --- |
| `cosmonic-desktop` | `cosmonic-sandbox` |
| `cosmonic-interfaces` | `cosmonic-nats`, `cosmonic-nats-tuning`, `cosmonic-kafka`, and `cosmonic-agent-sdk` |
| `cosmonic-nats` | `cosmonic-nats` only |
| `cosmonic-nats-tuning` | `cosmonic-nats-tuning` only |
| `cosmonic-kafka` | `cosmonic-kafka` only |
| `cosmonic-agent-sdk` | `cosmonic-agent-sdk` only |
| `cosmonic-go` | `cosmonic-go` |
| `webassembly-skills` | `webassembly-component-development` and `wit-interface-design` |
| `rust-skills` | `rust-development` |
| `wasmcloud-skills` | `wash` |
| `helm-skills` | `helm-charts` |
| `brand-guidelines` | `cosmonic-wasmcloud-brand-guidelines` |

`cosmonic-interfaces` installs all four interface skills. The single-skill interface plugins
are alternatives to it for when you want only some of them; install one or the other, not both.

## Install

These commands are for Claude Code; for Codex and other agents, see [Other agents](#other-agents).
Register the marketplace first. Adding it only registers the catalog; you install each plugin you
want.

```sh
claude plugin marketplace add cosmonic-labs/skills
```

For general WebAssembly and wasmCloud component work:

```sh
claude plugin install webassembly-skills@cosmonic-labs-skills
claude plugin install rust-skills@cosmonic-labs-skills
claude plugin install wasmcloud-skills@cosmonic-labs-skills
```

For building and deploying through Cosmonic Desktop:

```sh
claude plugin install cosmonic-desktop@cosmonic-labs-skills
claude plugin install cosmonic-interfaces@cosmonic-labs-skills
claude plugin install cosmonic-go@cosmonic-labs-skills
```

The Desktop skill hands NATS, Kafka, Agent SDK, and Go work to the interface skills and
`cosmonic-go`, so install them together. Cosmonic Desktop's MCP server also publishes these skills to any agent
connected to it, so an agent can read them without a plugin. Installing the plugins makes them
regular Claude Code skills that load on their own and update through this marketplace.

Add `--scope project` to an install command to install for the current project only. In a
running Claude Code session, run `/reload-plugins` after shell commands, or restart the session.
To try a local checkout, use its absolute path in place of `cosmonic-labs/skills` in the
marketplace command.

The plugins don't declare dependencies on each other, so you can install, disable, or replace
each one on its own.

## Replace one interface skill

For example, to use your own Kafka skill while keeping the other three:

```sh
claude plugin disable cosmonic-interfaces@cosmonic-labs-skills
claude plugin install cosmonic-nats@cosmonic-labs-skills
claude plugin install cosmonic-nats-tuning@cosmonic-labs-skills
claude plugin install cosmonic-agent-sdk@cosmonic-labs-skills
```

Then install or enable your Kafka skill through your normal plugin workflow. Keep the
`cosmonic-interfaces` plugin off while any of the single-skill interface plugins are on; otherwise the same
skill loads twice under two plugin names. If you also installed `cosmonic-kafka` on its own,
disable or uninstall it too. The Desktop skill's handoffs work with your replacement skill.

Disabling or replacing a plugin here doesn't change the skills Cosmonic Desktop's MCP server
publishes, so an agent connected to Desktop can still read Desktop's copy of `cosmonic-kafka`.

## Updates and team settings

Auto-update is off by default for third-party marketplaces. In Claude Code, open
`/plugin`, select **Marketplaces**, select `cosmonic-labs-skills`, and turn on auto-update. To
refresh the listing and update a plugin now:

```sh
claude plugin marketplace update cosmonic-labs-skills
claude plugin update cosmonic-desktop@cosmonic-labs-skills
```

Run the plugin update command for each installed plugin you want to update, then
`/reload-plugins`. Refreshing the marketplace alone doesn't update installed plugins. See
[install and update](https://code.claude.com/docs/en/plugins/install.md).

A team can declare the marketplace and enabled plugins in `.claude/settings.json` or managed
settings:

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
    "cosmonic-interfaces@cosmonic-labs-skills": true,
    "cosmonic-go@cosmonic-labs-skills": true
  }
}
```

To pin a release, add `"ref": "v2.1.0"` to the source object, or put its full commit in `sha`.
Review pin updates in your team repository like any other dependency change.

## Other agents

Any agent that reads the Agent Skills format can use these folders directly. Copy a skill folder,
such as `webassembly/rust-development`, into the place your agent loads skills from, and take it
from a release tag so you know which version you have. For Claude Code, install the plugins
instead of copying folders into `~/.claude/skills`, so updates arrive through the marketplace.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the layout, checks, evals, and releases.

## License

[Apache-2.0](LICENSE). The NATS references adapted from another project keep their
[MIT license](interfaces/cosmonic-nats/LICENSE-MIT).
