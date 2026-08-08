#!/usr/bin/env python3
"""Serve Skill Center locally with protected remove and uninstall actions."""

from __future__ import annotations

import argparse
import json
import re
import secrets
import shutil
import subprocess
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import build_dashboard


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-") or "skill"


class App:
    def __init__(self, home: Path, days: int, host: str, port: int):
        self.home, self.days, self.host, self.port = home, days, host, port
        self.token = secrets.token_urlsafe(32)

    def payload(self) -> dict:
        return build_dashboard.build_payload(self.home, self.days, f"http://{self.host}:{self.port}", self.token)

    def html(self) -> bytes:
        return build_dashboard.dashboard(self.payload()).encode("utf-8")

    def find(self, name: str, path: str) -> dict | None:
        return next((item for item in self.payload()["skills"] if item["name"] == name and item["path"] == path), None)

    def remove(self, item: dict) -> dict:
        management = item["management"]
        if not management["enabled"]:
            raise ValueError("This Skill is protected and cannot be removed.")
        if management["action"] == "remove_skill":
            source = Path(item["path"]).resolve()
            allowed = (self.home / ".codex" / "skills").resolve()
            if source.parent != allowed or source.name == ".system" or not (source / "SKILL.md").is_file():
                raise ValueError("Skill path failed the personal Skill safety check.")
            trash_root = self.home / ".codex" / "skill-center" / "trash"
            trash_root.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            destination = trash_root / f"{stamp}-{safe_name(item['name'])}"
            shutil.move(str(source), str(destination))
            (destination / ".skill-center-removal.json").write_text(json.dumps({"name": item["name"], "original_path": str(source), "removed_at": stamp}, ensure_ascii=False, indent=2), encoding="utf-8")
            return {"message": "Skill moved to the recoverable trash.", "destination": str(destination)}
        selector = f"{item['plugin_name']}@{item['marketplace']}"
        result = subprocess.run(["codex", "plugin", "remove", selector, "--json"], text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout or "Plugin uninstall failed.").strip())
        return {"message": "Plugin uninstalled.", "plugin": selector}


def handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status: int, value: dict):
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            if urlparse(self.path).path not in {"/", "/index.html"}:
                self.send_error(404); return
            body = app.html()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_POST(self):
            if urlparse(self.path).path != "/api/remove": self.send_error(404); return
            try:
                size = min(int(self.headers.get("Content-Length", "0")), 16384)
                data = json.loads(self.rfile.read(size))
                if data.get("token") != app.token: raise PermissionError("Invalid management token.")
                item = app.find(str(data.get("name", "")), str(data.get("path", "")))
                if not item: raise ValueError("Skill is no longer installed. Refresh the dashboard.")
                self.send_json(200, {"ok": True, **app.remove(item)})
            except PermissionError as error: self.send_json(403, {"ok": False, "error": str(error)})
            except Exception as error: self.send_json(400, {"ok": False, "error": str(error)})

        def log_message(self, format, *args):
            print(f"[skill-center] {self.address_string()} {format % args}")
    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home()); parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--host", default="127.0.0.1"); parser.add_argument("--port", type=int, default=8765); parser.add_argument("--open", action="store_true", dest="open_dashboard")
    args = parser.parse_args(); app = App(args.home.expanduser().resolve(), max(1, args.days), args.host, args.port)
    server = ThreadingHTTPServer((args.host, args.port), handler(app)); url = f"http://{args.host}:{args.port}/"
    print(json.dumps({"url": url, "management": True}, ensure_ascii=False), flush=True)
    if args.open_dashboard: subprocess.run(["open", url], check=False)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
    return 0


if __name__ == "__main__": raise SystemExit(main())
