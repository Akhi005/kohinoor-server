#!/usr/bin/env python3
"""Kohinoor — personal AI bot server. Pure standard library (no pip installs).

Run:  python3 app.py
Then open the printed URL in your browser.
"""
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from bot import auth, llm, tools, storage
from bot.paths import (load_config, load_profile, save_json, load_json,
                       PROFILE_PATH, ROOT)

STATIC = ROOT / "static"
TEMPLATES = ROOT / "templates"
EMBED = ROOT / "embed"


class Handler(BaseHTTPRequestHandler):
    server_version = "Kohinoor/1.0"

    # ---------- helpers ----------
    def _send(self, code, body=b"", ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        # Allow the embeddable widget to call this server from any origin.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Auth-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(204, b"", "text/plain")

    def _json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _owner(self):
        return auth.valid_token(self.headers.get("X-Auth-Token", ""))

    def _require_owner(self):
        if not self._owner():
            self._send(401, {"error": "Owner authentication required. Unlock with your PIN."})
            return False
        return True

    def log_message(self, fmt, *args):
        pass  # quiet console

    # ---------- routing ----------
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/" or path == "/index.html":
            return self._serve_file(TEMPLATES / "index.html", "text/html")
        if path.startswith("/static/"):
            return self._serve_file(STATIC / path[len("/static/"):])
        if path == "/embed" or path == "/embed/":
            return self._serve_file(EMBED / "demo.html", "text/html")
        if path.startswith("/embed/"):
            return self._serve_file(EMBED / path[len("/embed/"):])
        if path == "/api/status":
            cfg = load_config()
            return self._send(200, {
                "bot_name": cfg.get("bot_name", "Kohinoor"),
                "provider": llm.resolve_provider(cfg),
                "pin_set": auth.pin_is_set(),
                "owner": self._owner(),
                "allowed_dirs": [str(p) for p in tools.allowed_roots()],
            })
        if path == "/api/profile":
            return self._send(200, load_profile())
        if path == "/api/tasks":
            if not self._require_owner():
                return
            return self._send(200, {"tasks": storage.list_tasks()})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self._json_body()
        except Exception:
            return self._send(400, {"error": "invalid JSON"})

        if path == "/api/chat":
            msg = (body.get("message") or "").strip()
            if not msg:
                return self._send(400, {"error": "empty message"})
            history = body.get("history", [])
            result = llm.chat(msg, history, owner_mode=self._owner())
            return self._send(200, result)

        if path == "/api/login":
            if not auth.pin_is_set():
                return self._send(400, {"error": "No PIN set. Run: python3 set_pin.py"})
            if auth.verify_pin(str(body.get("pin", ""))):
                return self._send(200, {"token": auth.issue_token()})
            return self._send(401, {"error": "Wrong PIN."})

        # ---- owner-only below ----
        if path == "/api/profile":
            if not self._require_owner():
                return
            save_json(PROFILE_PATH, body)
            return self._send(200, {"ok": True})

        if path == "/api/fs/list":
            return self._tool(lambda: tools.list_dir(body.get("path", "")))
        if path == "/api/fs/read":
            return self._tool(lambda: tools.read_file(body["path"]))
        if path == "/api/fs/write":
            return self._tool(lambda: tools.write_file(body["path"], body.get("content", "")))
        if path == "/api/fs/delete":
            return self._tool(lambda: tools.delete_path(body["path"]))

        if path == "/api/tasks/add":
            return self._tool(lambda: {"id": storage.add_task(
                body["description"], body["commands"],
                body.get("schedule_type", "once"), body.get("schedule_value"))})
        if path == "/api/tasks/delete":
            return self._tool(lambda: {"deleted": storage.delete_task(int(body["id"]))})
        if path == "/api/tasks/run":
            return self._tool(lambda: tools.run_task(int(body["id"])))
        if path == "/api/tasks/toggle":
            return self._tool(lambda: {"ok": storage.set_enabled(int(body["id"]), bool(body["enabled"]))})

        return self._send(404, {"error": "not found"})

    def _tool(self, fn):
        if not self._require_owner():
            return
        try:
            return self._send(200, fn())
        except tools.ToolError as e:
            return self._send(403, {"error": str(e)})
        except KeyError as e:
            return self._send(400, {"error": f"missing field {e}"})
        except Exception as e:
            return self._send(500, {"error": str(e)})

    def _serve_file(self, fp: Path, ctype=None):
        fp = Path(fp)
        if not fp.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = ctype or mimetypes.guess_type(str(fp))[0] or "application/octet-stream"
        self._send(200, fp.read_bytes(), ctype)


def main():
    storage.init_db()
    cfg = load_config()
    # Cloud hosts (Render, Railway, etc.) inject $PORT and expect 0.0.0.0.
    # Locally, fall back to the private config values (127.0.0.1).
    env_port = os.environ.get("PORT")
    host = os.environ.get("HOST") or ("0.0.0.0" if env_port else cfg["server"]["host"])
    port = int(env_port or cfg["server"]["port"])
    provider = llm.resolve_provider(cfg)
    print("\n  🪄  Kohinoor — your personal AI bot")
    print(f"      LLM provider : {provider}" + ("  (offline = profile answers only)" if provider == "offline" else ""))
    print(f"      Owner PIN set: {auth.pin_is_set()}  " + ("" if auth.pin_is_set() else "(run: python3 set_pin.py)"))
    print(f"      Open in browser:  http://{host}:{port}\n")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
