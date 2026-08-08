#!/usr/bin/env python3
"""Build a local interactive dashboard for installed Codex skills."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path


def load_scanner():
    path = Path(__file__).with_name("scan_skills.py")
    spec = importlib.util.spec_from_file_location("skill_center_scanner", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load scan_skills.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def parse_time(value) -> datetime | None:
    if isinstance(value, (int, float)):
        if value > 10_000_000_000:
            value /= 1000
        return datetime.fromtimestamp(value, timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def user_text(payload: dict) -> str:
    if payload.get("type") != "user_message":
        return ""
    value = payload.get("message") or payload.get("text") or ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(str(item.get("text", "")) for item in value if isinstance(item, dict))
    return ""


def normalize_candidate(value: str, names: dict[str, str]) -> str | None:
    candidate = value.strip().lstrip("$").split(":")[-1].casefold()
    return names.get(candidate)


def explicit_names(text: str, names: dict[str, str]) -> set[str]:
    found: set[str] = set()
    for pattern in (
        r"\$([A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)?)",
        r"\[\$([A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)?)\]",
        r"/skills/([A-Za-z0-9_-]+)/SKILL\.md",
    ):
        for match in re.findall(pattern, text):
            name = normalize_candidate(match, names)
            if name:
                found.add(name)
    return found


def inferred_names(payload: dict, names: dict[str, str]) -> set[str]:
    if payload.get("type") not in {"function_call", "custom_tool_call"}:
        return set()
    serialized = json.dumps(payload, ensure_ascii=False)
    found: set[str] = set()
    for match in re.findall(r"/skills/([A-Za-z0-9_-]+)/SKILL\.md", serialized):
        name = normalize_candidate(match, names)
        if name:
            found.add(name)
    return found


def usage(home: Path, skill_names: list[str], days: int) -> tuple[dict, dict]:
    names = {name.casefold(): name for name in skill_names}
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    events: dict[str, dict[str, list[str]]] = defaultdict(lambda: {"explicit": [], "inferred": []})
    observed_times: list[datetime] = []
    files = sorted((home / ".codex" / "sessions").glob("**/*.jsonl"))
    files += sorted((home / ".codex" / "archived_sessions").glob("*.jsonl"))
    seen_files: set[str] = set()
    for path in files:
        resolved = str(path.resolve())
        if resolved in seen_files:
            continue
        seen_files.add(resolved)
        try:
            handle = path.open(encoding="utf-8")
        except OSError:
            continue
        with handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except (json.JSONDecodeError, UnicodeError):
                    continue
                timestamp = parse_time(row.get("timestamp"))
                if not timestamp or timestamp < cutoff or timestamp > now + timedelta(days=1):
                    continue
                payload = row.get("payload")
                if not isinstance(payload, dict):
                    continue
                stamp = timestamp.isoformat()
                if row.get("type") == "event_msg":
                    text = user_text(payload)
                    if text:
                        observed_times.append(timestamp)
                        for name in explicit_names(text, names):
                            events[name]["explicit"].append(stamp)
                elif row.get("type") == "response_item":
                    for name in inferred_names(payload, names):
                        events[name]["inferred"].append(stamp)
    result = {}
    for name in skill_names:
        explicit = sorted(set(events[name]["explicit"]))
        inferred = sorted(set(events[name]["inferred"]))
        all_times = sorted(explicit + inferred)
        result[name] = {
            "explicit": len(explicit),
            "inferred": len(inferred),
            "observable": len(explicit) + len(inferred),
            "last_used": all_times[-1] if all_times else None,
        }
    earliest = min(observed_times) if observed_times else None
    latest = max(observed_times) if observed_times else None
    coverage = {
        "requested_days": days,
        "from": earliest.isoformat() if earliest else None,
        "to": latest.isoformat() if latest else None,
        "covered_days": round((latest - earliest).total_seconds() / 86400, 1) if earliest and latest else 0,
        "complete": bool(earliest and earliest <= cutoff + timedelta(hours=24)),
        "definition": "Observable calls: explicit $skill references plus inferred SKILL.md reads.",
    }
    return result, coverage


def build_payload(home: Path, days: int, api_base: str = "", api_token: str = "") -> dict:
    scanner = load_scanner()
    rules = scanner.load_rules(Path(scanner.__file__).resolve())
    translations_path = Path(__file__).parent.parent / "assets" / "description-zh.json"
    try:
        translations = json.loads(translations_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        translations = {}
    skills = scanner.inventory(home, rules)
    stats, coverage = usage(home, [skill.name for skill in skills], days)
    records = []
    for skill in skills:
        item = scanner.asdict(skill)
        item["description_zh"] = translations.get(skill.name, skill.description)
        item["usage"] = stats[skill.name]
        if skill.install_type == "personal_skill":
            item["management"] = {"action": "remove_skill", "enabled": True}
        elif skill.install_type in {"personal_plugin", "third_party_plugin"}:
            item["management"] = {"action": "uninstall_plugin", "enabled": bool(skill.plugin_name and skill.marketplace)}
        else:
            item["management"] = {"action": "protected", "enabled": False}
        records.append(item)
    return {"generated_at": datetime.now(timezone.utc).isoformat(), "coverage": coverage, "skills": records, "api_base": api_base, "api_token": api_token}


def dashboard(payload: dict) -> str:
    template = (Path(__file__).parent.parent / "assets" / "dashboard.html").read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return template.replace("__SKILL_CENTER_DATA__", data)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--output", type=Path)
    parser.add_argument("--open", action="store_true", dest="open_dashboard")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    home = args.home.expanduser().resolve()
    output = args.output.expanduser() if args.output else home / ".codex" / "skill-center" / "dashboard.html"
    payload = build_payload(home, max(1, args.days))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(dashboard(payload), encoding="utf-8")
    print(json.dumps({"output": str(output), "skills": len(payload["skills"]), "coverage": payload["coverage"]}, ensure_ascii=False))
    if args.open_dashboard:
        subprocess.run(["open", str(output)], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
