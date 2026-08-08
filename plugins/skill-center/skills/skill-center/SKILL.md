---
name: skill-center
description: Inventory, search, classify, explain, and visualize installed Codex skills with observable 30-day usage estimates. Use when the user asks to open the Skill Center dashboard, inspect installed skills, find the right skill, distinguish personal skills from OpenAI or third-party skills, review recent skill usage, or export a Markdown or JSON skill report.
---

# Skill Center

Build a local dashboard of installed Codex skills grouped by installation type, with provenance, descriptions, observable usage estimates, and protected management actions.

## Open the dashboard

Run from the skill directory:

```bash
python3 scripts/build_dashboard.py --days 30 --open
```

Report the generated path. Describe usage as observable rather than exhaustive: explicit counts come from `$skill` references, inferred counts come from identifiable `SKILL.md` reads, and silent automatic invocation can be missed.

The generated HTML is a read-only snapshot. For management controls, run the local management server instead:

```bash
python3 scripts/manage_dashboard.py --days 30 --open
```

Keep the server bound to `127.0.0.1`. Personal standalone Skills may be moved to the recoverable Skill Center trash. Plugin-provided Skills must be removed through `codex plugin remove`; never delete plugin cache folders directly. System, official bundled, and OpenAI-curated Skills are protected.

## Run the inventory

1. Run the bundled scanner. It searches standard Codex skill and plugin-cache locations beneath the current user's home directory:

   ```bash
   python3 scripts/scan_skills.py --format markdown
   ```

2. Present the Markdown output directly unless the user requested a file.
3. For a saved deliverable, pass `--output <path>`. Use `--format json` when structured data is requested.
4. Group by installation type rather than inferred use case.

## Search and filter

Use any combination of:

```bash
python3 scripts/scan_skills.py --query animation
python3 scripts/scan_skills.py --category Design
python3 scripts/scan_skills.py --source personal
python3 scripts/scan_skills.py --format json --output skills.json
```

Valid source filters are `system`, `openai`, `curated`, `plugin`, and `personal`.

## Safety and privacy

Store aggregate counts and Skill metadata without conversation text. Require an explicit confirmation in the dashboard before any removal. Move standalone personal Skills to `~/.codex/skill-center/trash`; do not permanently delete them. Uninstall plugin-managed Skills through the Codex CLI. Re-resolve and validate the exact Skill immediately before the action. Never remove `.system`, official runtime, bundled, curated, or raw plugin-cache directories.

## Installation types

- `personal_skill`: standalone user Skill; recoverable removal is allowed.
- `personal_plugin`: Skill supplied by a personal plugin; uninstall the parent plugin.
- `third_party_plugin`: Skill supplied by another marketplace plugin; uninstall the parent plugin.
- `curated_plugin`: OpenAI-curated plugin Skill; protected in the dashboard.
- `official`: OpenAI bundled or runtime Skill; protected.
- `system`: Codex system Skill; protected.
