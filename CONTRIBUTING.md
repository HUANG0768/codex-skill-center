# Contributing

Thanks for helping improve Codex Skill Center.

## Development setup

Use Python 3.10 or newer. The runtime code uses only the Python standard library.

```bash
python3 -m py_compile plugins/skill-center/skills/skill-center/scripts/*.py
python3 plugins/skill-center/skills/skill-center/scripts/scan_skills.py --format json
python3 plugins/skill-center/skills/skill-center/scripts/build_dashboard.py --days 30 --output /tmp/skill-center.html
```

Validate the plugin with Codex's `plugin-creator` validator before submitting a change.

## Pull requests

- Keep filesystem mutations narrowly scoped and recoverable.
- Never delete raw plugin cache directories.
- Do not include generated dashboards, session records, absolute user paths, credentials, or aggregate usage exports.
- Preserve English and Chinese UI behavior.
- Explain privacy or permission changes explicitly.

## Issues

Use issues for bugs and feature requests. Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
