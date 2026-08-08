#!/usr/bin/env python3
"""Read-only inventory for installed Codex skills."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    category: str
    source: str
    provider: str
    path: str
    install_type: str
    plugin_name: str | None
    marketplace: str | None
    github_url: str | None


def parse_frontmatter(path: Path) -> tuple[str, str] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    if not text.startswith("---"):
        return None
    match = re.match(r"^---\s*\n(.*?)\n---(?:\s*\n|$)", text, re.DOTALL)
    if not match:
        return None
    name = ""
    description = ""
    lines = match.group(1).splitlines()
    for index, line in enumerate(lines):
        key, sep, value = line.partition(":")
        if not sep:
            continue
        if key.strip() == "name":
            name = value.strip().strip('"\'')
        elif key.strip() == "description":
            value = value.strip()
            if value in {">", "|", ">-", "|-"}:
                continuation = []
                for following in lines[index + 1 :]:
                    if following.startswith((" ", "\t")):
                        continuation.append(following.strip())
                    else:
                        break
                value = " ".join(continuation)
            description = value.strip().strip('"\'')
    if not name:
        name = path.parent.name
    return name, description


def normalize_github_url(value: object) -> str | None:
    if isinstance(value, dict):
        value = value.get("url")
    if not isinstance(value, str):
        return None
    url = value.strip().strip('"\'')
    if url.startswith("git@github.com:"):
        url = "https://github.com/" + url.removeprefix("git@github.com:")
    if url.startswith("https://github.com/") or url.startswith("http://github.com/"):
        return url.removesuffix(".git").replace("http://", "https://", 1)
    return None


def github_url(skill_file: Path, allow_plugin_manifest: bool = True) -> str | None:
    try:
        head = skill_file.read_text(encoding="utf-8")[:8000]
    except (OSError, UnicodeError):
        head = ""
    frontmatter = re.match(r"^---\s*\n(.*?)\n---", head, re.DOTALL)
    if frontmatter:
        for key in ("repository", "github", "homepage"):
            match = re.search(rf"(?m)^{key}:\s*(.+?)\s*$", frontmatter.group(1))
            if match and (url := normalize_github_url(match.group(1))):
                return url
    clone = re.search(r"git\s+clone(?:\s+--[^\s]+(?:\s+[^\s]+)?)*\s+(https?://github\.com/[^\s]+|git@github\.com:[^\s]+)", head)
    if clone and (url := normalize_github_url(clone.group(1))):
        return url
    if not allow_plugin_manifest:
        return None
    for parent in (skill_file.parent, *skill_file.parents):
        manifest = parent / ".codex-plugin" / "plugin.json"
        if not manifest.is_file():
            continue
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        for key in ("repository", "homepage"):
            if url := normalize_github_url(data.get(key)):
                return url
        return None
    return None


def candidate_roots(home: Path) -> list[Path]:
    configured = os.environ.get("CODEX_HOME")
    roots = [Path(configured).expanduser() / "skills"] if configured else []
    roots.extend(
        [
            home / ".codex" / "skills",
            home / ".codex" / "plugins" / "cache",
            home / ".agents" / "plugins",
            home / "plugins",
        ]
    )
    seen: set[str] = set()
    return [root for root in roots if not (str(root) in seen or seen.add(str(root)))]


def find_skill_files(roots: Iterable[Path]) -> list[Path]:
    results: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            continue
        try:
            for path in root.rglob("SKILL.md"):
                if path.is_file():
                    results.add(path.resolve())
        except OSError:
            continue
    return sorted(results, key=lambda item: str(item).lower())


def provenance(path: Path) -> tuple[str, str, str, str | None, str | None]:
    value = str(path)
    if "/.codex/skills/.system/" in value:
        return "system", "Codex system", "system", None, None
    match = re.search(r"/\.codex/plugins/cache/([^/]+)/([^/]+)/", value)
    if match:
        marketplace, plugin_name = match.groups()
        if marketplace == "personal":
            return "personal", "Personal", "personal_plugin", plugin_name, marketplace
        if marketplace in {"openai-bundled", "openai-primary-runtime"}:
            return "openai", "OpenAI", "official", plugin_name, marketplace
        if marketplace == "openai-curated-remote":
            return "curated", f"OpenAI curated · {plugin_name}", "curated_plugin", plugin_name, marketplace
        return "plugin", marketplace, "third_party_plugin", plugin_name, marketplace
    if "/openai-primary-runtime/" in value or "/openai-bundled/" in value:
        return "openai", "OpenAI", "official", None, None
    match = re.search(r"/openai-curated-remote/([^/]+)/", value)
    if match:
        return "curated", f"OpenAI curated · {match.group(1)}", "curated_plugin", match.group(1), "openai-curated-remote"
    match = re.search(r"/plugins/([^/]+)/skills/", value)
    if match:
        return "personal", "Personal", "personal_plugin", match.group(1), "personal"
    return "personal", "Personal", "personal_skill", None, None


def load_rules(script_path: Path) -> dict:
    rules_path = script_path.parent.parent / "assets" / "category-rules.json"
    try:
        return json.loads(rules_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"overrides": {}, "keywords": {}}


def classify(name: str, description: str, rules: dict) -> str:
    overrides = rules.get("overrides", {})
    if name in overrides:
        return str(overrides[name])
    haystack = f"{name} {description}".lower()
    for category, keywords in rules.get("keywords", {}).items():
        if any(str(keyword).lower() in haystack for keyword in keywords):
            return category
    return "Other"


def inventory(home: Path, rules: dict) -> list[Skill]:
    skills: list[Skill] = []
    for path in find_skill_files(candidate_roots(home)):
        metadata = parse_frontmatter(path)
        if not metadata:
            continue
        name, description = metadata
        source, provider, install_type, plugin_name, marketplace = provenance(path)
        skills.append(
            Skill(
                name=name,
                description=description or "No description provided.",
                category=classify(name, description, rules),
                source=source,
                provider=provider,
                path=str(path.parent),
                install_type=install_type,
                plugin_name=plugin_name,
                marketplace=marketplace,
                github_url=github_url(path, allow_plugin_manifest=source not in {"system", "openai", "curated"}),
            )
        )
    # Keep the newest-looking cached version of the same provider/name combination.
    unique: dict[tuple[str, str, str], Skill] = {}
    for skill in skills:
        key = (skill.source, skill.provider, skill.name)
        previous = unique.get(key)
        if previous is None or skill.path > previous.path:
            unique[key] = skill
    return sorted(unique.values(), key=lambda skill: (skill.category.lower(), skill.name.lower(), skill.path))


def markdown(skills: list[Skill]) -> str:
    lines = ["# Codex Skill Catalog", "", f"Installed skills found: **{len(skills)}**", ""]
    if not skills:
        return "\n".join(lines + ["No matching skills found.", ""])
    categories: dict[str, list[Skill]] = {}
    for skill in skills:
        categories.setdefault(skill.category, []).append(skill)
    for category in sorted(categories, key=str.lower):
        lines.extend([f"## {category}", "", "| Skill | What it solves | Source | Provider | Location |", "|---|---|---|---|---|"])
        for skill in categories[category]:
            clean = skill.description.replace("|", "\\|").replace("\n", " ")
            location = skill.path.replace("|", "\\|")
            lines.append(f"| `{skill.name}` | {clean} | `{skill.source}` | {skill.provider} | `{location}` |")
        lines.append("")
    lines.extend(["## Source legend", "", "- `system`: built into Codex", "- `openai`: bundled or primary OpenAI runtime", "- `curated`: OpenAI-curated remote plugin", "- `plugin`: another installed plugin", "- `personal`: locally installed or created", ""])
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--query", default="", help="Case-insensitive name/description search")
    parser.add_argument("--category", default="", help="Exact category filter")
    parser.add_argument("--source", choices=("system", "openai", "curated", "plugin", "personal"))
    parser.add_argument("--home", type=Path, default=Path.home(), help="Override the home directory for testing")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rules = load_rules(Path(__file__).resolve())
    skills = inventory(args.home.expanduser().resolve(), rules)
    query = args.query.casefold()
    if query:
        skills = [skill for skill in skills if query in f"{skill.name} {skill.description} {skill.provider}".casefold()]
    if args.category:
        skills = [skill for skill in skills if skill.category.casefold() == args.category.casefold()]
    if args.source:
        skills = [skill for skill in skills if skill.source == args.source]
    content = json.dumps([asdict(skill) for skill in skills], ensure_ascii=False, indent=2) + "\n" if args.format == "json" else markdown(skills)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
    else:
        sys.stdout.write(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
