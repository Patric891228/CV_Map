#!/usr/bin/env python3
"""Local web UI for the Wikipedia voice actor scraper."""

from __future__ import annotations

import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from wiki_voice_actor_scraper import (
    ScrapeError,
    build_voice_actor_json,
    fetch_html,
    parse_appearances,
)


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "web"


class VoiceActorRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send_file(STATIC_DIR / "index.html")
            return
        if parsed.path.startswith("/web/"):
            self._send_file(ROOT / parsed.path.lstrip("/"))
            return
        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/search":
            self._send_json({"error": "Not found"}, status=404)
            return

        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        payload = parse_qs(body)
        name = payload.get("name", [""])[0].strip()
        language = payload.get("language", ["ja"])[0].strip()

        if not name:
            self._send_json({"error": "請輸入聲優姓名。"}, status=400)
            return

        try:
            html = fetch_html(name, lang=language)
            appearances = parse_appearances(html)
            data = build_voice_actor_json(name, language, appearances)
        except ScrapeError as exc:
            self._send_json({"error": str(exc)}, status=400)
            return
        except Exception as exc:
            self._send_json({"error": f"查詢失敗：{exc}"}, status=500)
            return

        self._send_json(data)

    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self._send_json({"error": "Not found"}, status=404)
            return

        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, payload: dict[str, object], status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> int:
    parser = argparse.ArgumentParser(description="啟動聲優 Wikipedia 查詢介面。")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), VoiceActorRequestHandler)
    print(f"介面已啟動：http://{args.host}:{args.port}")
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

