# Codex Skill Center

A local, privacy-conscious dashboard for browsing and safely managing installed Codex Skills.

Codex Skill Center inventories Skills from standard Codex locations, groups them by installation type, displays bilingual descriptions and observable 30-day usage, and provides guarded management actions for removable Skills and plugins.

## Features

- Apple-inspired responsive dashboard with light and dark modes
- Installation-based categories with counts
- Chinese and English descriptions; Skill names remain unchanged
- Observable 30-day usage based on explicit `$skill` references and identifiable `SKILL.md` reads
- Recoverable removal for standalone personal Skills
- Proper plugin uninstall through the Codex CLI
- Protection for system, bundled, and OpenAI-curated Skills
- GitHub links only when a Skill explicitly provides a reliable repository URL
- No conversation text embedded in generated dashboards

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

## 中文说明

Skill Center 是一个本地运行的 Codex Skill 看板，可按安装类型查看 Skill、显示近 30 天可观测调用次数，并安全管理个人 Skill 和插件。

- 个人独立 Skill 会移入可恢复的回收站。
- 插件提供的 Skill 会通过 Codex CLI 卸载所属插件。
- 系统、官方内置和官方精选 Skill 默认受保护。
- 统计过程会读取本地会话记录，但生成结果不包含对话正文。

## License

[MIT](LICENSE)
