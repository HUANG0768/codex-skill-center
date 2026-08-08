# Codex Skill Center

[English](README.md) | [简体中文](README.zh-CN.md)

A local Codex Skill management dashboard that helps you quickly understand and safely manage every installed Skill.

## Features

- Organize Skills by installation type, clearly separating personal, plugin-provided, and official capabilities
- Show bilingual descriptions, category counts, and observable 30-day usage
- Safely remove personal Skills and properly uninstall their parent plugins
- Protect system and official capabilities, with reliable GitHub links when available

## Privacy

Usage estimation reads local JSONL records under `~/.codex/sessions` and `~/.codex/archived_sessions`. It stores only aggregate counts and timestamps in the generated dashboard. Conversation text is not included in the output.

The management server binds to `127.0.0.1` by default and uses a random session token. Do not expose it to a public network.

## Install from this marketplace

Clone this repository, register its marketplace, and install the plugin:

```bash
git clone https://github.com/HUANG0768/codex-skill-center.git
codex plugin marketplace add ./codex-skill-center
codex plugin add skill-center@codex-skill-center
```

Start a new Codex task after installation so the new Skill is loaded.

## Usage

Ask Codex:

```text
Use $skill-center to open my Skill Center dashboard.
```

Or run the read-only dashboard directly:

```bash
python3 plugins/skill-center/skills/skill-center/scripts/build_dashboard.py --days 30 --open
```

For the management dashboard:

```bash
python3 plugins/skill-center/skills/skill-center/scripts/manage_dashboard.py --days 30 --open
```

## Management model

| Installation type | Dashboard action |
|---|---|
| Personal Skill | Move to recoverable Skill Center trash |
| Personal plugin | Uninstall the parent plugin |
| Third-party plugin | Uninstall the parent plugin |
| OpenAI-curated plugin | Protected |
| Official built-in | Protected |
| System Skill | Protected |

Standalone Skills are moved to `~/.codex/skill-center/trash`; they are not permanently erased. Plugin cache directories are never deleted directly.

## Development

The plugin uses Python's standard library and has no runtime package dependencies.

```bash
python3 plugins/skill-center/skills/skill-center/scripts/scan_skills.py --format json
python3 plugins/skill-center/skills/skill-center/scripts/build_dashboard.py --days 30 --output /tmp/skill-center.html
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for validation and pull-request guidance.

## License

[MIT](LICENSE)
