#!/usr/bin/env python3
"""Check skill sources, plugin ownership, versions, evals, and Desktop MCP tool names."""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTION_LIMIT = 1024
FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
TOOL_NAME = re.compile(r"\bcosmonic_[a-z][a-z0-9_]*\b")
SEMVER = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)")
# Top-level skill folders. Only products/ may name product MCP tools.
SKILL_FOLDERS = {"webassembly", "brand", "interfaces", "products"}
# Snapshot of the tools Cosmonic Desktop's MCP server exposes. Other tooling
# reads it at this path too, so keep the path stable.
DESKTOP_TOOLS = "scripts/fixtures/desktop-mcp-tools.json"
PUBLISHED_PLUGINS = {"cosmonic-go", "helm-skills", "rust-skills", "webassembly-skills", "wasmcloud-skills", "brand-guidelines"}


class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate mapping keys instead of silently taking the last value."""


def mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if key in result:
            raise ValueError(f"duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)


def frontmatter(path):
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", path.read_text(), re.S)
    if not match:
        raise ValueError("missing YAML frontmatter")
    data = yaml.load(match[1], Loader=UniqueLoader)
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a mapping")
    return data


SKIPPED_TOP = {".git", ".venv", "results", ".eval-results"}


def files(root):
    for path in sorted(root.rglob("*")):
        parts = path.relative_to(root).parts
        if (parts[0] in SKIPPED_TOP or "__pycache__" in parts
                or any(a == "evals" and b == "results" for a, b in zip(parts, parts[1:]))):
            continue
        if path.is_symlink() or path.is_file():
            yield path


def regular_files(root):
    return [path for path in files(root) if not path.is_symlink()]


def lint(root=ROOT):
    errors = []

    def check(condition, path, message):
        if not condition:
            errors.append(f"{path.relative_to(root)}: {message}")

    version = (root / "VERSION").read_text().strip()
    check(bool(SEMVER.fullmatch(version)), root / "VERSION", "use a release version X.Y.Z")
    skills = {}
    names = set()
    for path in files(root):
        check(not path.is_symlink(), path, "symlinks are not allowed")
    all_files = regular_files(root)
    for path in [p for p in all_files if p.name == "SKILL.md"]:
        rel = path.relative_to(root)
        check(rel.parts[0] in SKILL_FOLDERS, path, "skill is not in one of the top-level skill folders")
        try:
            data = frontmatter(path)
            check(not (set(data) - FIELDS), path, f"unsupported fields: {sorted(set(data) - FIELDS)}")
            name = data.get("name", "")
            check(isinstance(name, str) and bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name))
                  and len(name) <= 64, path, "invalid skill name")
            check(name == path.parent.name, path, "name must match its folder")
            check(name not in names, path, "duplicate skill name")
            check(not re.search(r"claude|anthropic", str(name), re.I), path, "reserved word in skill name")
            names.add(name)
            description = data.get("description")
            check(isinstance(description, str) and bool(description.strip())
                  and len(description) <= DESCRIPTION_LIMIT, path, f"description must be 1 to {DESCRIPTION_LIMIT} characters")
            for field in {"license", "allowed-tools", "compatibility"} & data.keys():
                check(isinstance(data[field], str) and bool(data[field].strip()), path, f"{field} must be a nonempty string")
            if isinstance(data.get("compatibility"), str):
                check(len(data["compatibility"]) <= 500, path, "compatibility exceeds 500 characters")
            metadata = data.get("metadata", {})
            check(isinstance(metadata, dict) and all(isinstance(k, str) and isinstance(v, str)
                  for k, v in metadata.items()), path, "metadata must map strings to strings")
            if isinstance(metadata, dict) and "version" in metadata:
                check(metadata["version"] == version, path, "metadata.version differs from VERSION")
            skills[path.parent.resolve()] = (name, rel.parts)
        except (ValueError, TypeError, yaml.YAMLError) as exc:
            errors.append(f"{rel}: {exc}")

    snapshot = json.loads((root / DESKTOP_TOOLS).read_text())
    known_tools = {tool["name"] for tool in snapshot["tools"]}
    # The folder rule covers every file shipped with a skill. Files outside the
    # skill folders, such as this snapshot and the repository docs, are not skill content.
    for path in all_files:
        folder = path.relative_to(root).parts[0]
        if folder not in SKILL_FOLDERS:
            continue
        try:
            mentions = set(TOOL_NAME.findall(path.read_text()))
        except UnicodeDecodeError:
            continue
        if folder != "products":
            check(not mentions, path, f"product MCP tools outside products/: {sorted(mentions)}")
        else:
            check(not (mentions - known_tools), path, f"MCP tools absent from {DESKTOP_TOOLS}: {sorted(mentions - known_tools)}")

    market_path = root / ".claude-plugin/marketplace.json"
    market = json.loads(market_path.read_text())
    check(market["name"] == "cosmonic-labs-skills", market_path, "preserve the installed marketplace name")
    check(market.get("version") == version, market_path, "marketplace version differs from VERSION")
    manifests = {p.resolve() for p in all_files if p.name == "plugin.json"}
    listed, plugin_names = set(), set()
    owners = defaultdict(set)
    for entry in market["plugins"]:
        name, source = entry["name"], entry["source"]
        check(name not in plugin_names, market_path, f"duplicate plugin: {name}")
        plugin_names.add(name)
        if "version" in entry:
            check(entry["version"] == version, market_path, f"{name} version differs from VERSION")
        if not isinstance(source, str) or not source.startswith("./") or ".." in Path(source).parts:
            errors.append(f"{market_path.relative_to(root)}: {name} must use a local ./ source")
            continue
        directory = (root / source).resolve()
        if not directory.is_relative_to(root):
            errors.append(f"{name}: source escapes the repository")
            continue
        manifest = directory / ".claude-plugin/plugin.json"
        listed.add(manifest)
        if not manifest.is_file():
            errors.append(f"{manifest.relative_to(root)}: missing manifest")
            continue
        plugin = json.loads(manifest.read_text())
        check(plugin.get("name") == name, manifest, "name differs from marketplace entry")
        check(plugin.get("version") == version, manifest, "plugin version differs from VERSION")
        refs = plugin.get("skills", [])
        check(isinstance(refs, list) and bool(refs), manifest, "list each skill directory explicitly")
        plugin_skills = set()
        for ref in refs if isinstance(refs, list) else []:
            if not isinstance(ref, str) or not ref.startswith("./") or ".." in Path(ref).parts:
                check(False, manifest, f"skill path must be a local ./ path without ..: {ref}")
                continue
            target = (directory / ref).resolve()
            check(target.is_relative_to(directory), manifest, f"skill path escapes plugin: {ref}")
            check(target in skills, manifest, f"skill path has no canonical SKILL.md: {ref}")
            check(target not in plugin_skills, manifest, f"duplicate skill path: {ref}")
            plugin_skills.add(target)
            owners[target].add(name)
        # A default skills/ folder loads in addition to custom paths. Keep all
        # component paths explicit so a plugin never picks up a second copy.
        check(not (directory / "skills").exists(), manifest, "unexpected implicit skills/ directory")
        cases = sorted((directory / "evals").glob("*/case.yaml"))
        check(2 <= len(cases) <= 3, manifest, "provide two or three trigger cases")
        for case_path in cases:
            case = yaml.load(case_path.read_text(), Loader=UniqueLoader)
            if not isinstance(case, dict):
                check(False, case_path, "eval case must be a mapping")
                continue
            execution = case.get("execution")
            check(case.get("schema_version") == "1.1" and bool(case.get("name")), case_path, "invalid eval schema or name")
            check(isinstance(execution, dict) and bool(execution.get("prompt")) and bool(case.get("graders")),
                  case_path, "eval needs a prompt and graders")

    for manifest in manifests - listed:
        check(False, manifest, "plugin manifest is not in the marketplace")
    for directory, (name, parts) in skills.items():
        membership = owners[directory]
        if parts[0] == "interfaces":
            expected = {"cosmonic-interfaces", name}
            check(membership == expected, directory / "SKILL.md", f"expected the cosmonic-interfaces plugin and its own single-skill plugin: {sorted(expected)}; got {sorted(membership)}")
        elif parts[0] == "products":
            expected = {"cosmonic-" + parts[1]}
            check(membership == expected, directory / "SKILL.md", f"expected one product plugin: {sorted(expected)}; got {sorted(membership)}")
        else:
            check(bool(membership), directory / "SKILL.md", f"{parts[0]} skill is not in a plugin")
    for name in PUBLISHED_PLUGINS:
        check(name in plugin_names, market_path, f"published plugin missing: {name}")
    return errors, len(skills), len(plugin_names)


if __name__ == "__main__":
    try:
        errors, skill_count, plugin_count = lint()
    except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError) as exc:
        sys.exit(f"Lint failed: {exc}")
    if errors:
        sys.exit("Lint failed:\n" + "\n".join(errors))
    print(f"Lint passed: {skill_count} skills, {plugin_count} plugins, description cap {DESCRIPTION_LIMIT}, versions match VERSION, and Desktop MCP tool names match the snapshot.")
