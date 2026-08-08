# Security Policy

## Supported versions

Security fixes are applied to the latest release.

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting feature instead of opening a public issue. Include reproduction steps, affected versions, and the expected impact. Do not include private Codex conversation data or credentials.

## Security model

- The management server binds to `127.0.0.1` by default.
- Mutating requests require a random per-process token.
- Standalone Skill paths are re-resolved and checked immediately before removal.
- Personal Skills are moved to recoverable trash rather than permanently deleted.
- Plugin removal is delegated to `codex plugin remove`.
- System, bundled, and curated Skills are protected.

Do not expose the management server to an untrusted network or publish generated dashboards containing local filesystem paths.
