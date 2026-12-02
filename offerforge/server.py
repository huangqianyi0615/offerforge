"""Zero-dependency local HTTP server for OfferForge static web app + analysis API."""

from __future__ import annotations

import json
import mimetypes
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from offerforge.analyzer import analyze_job_fit
from offerforge.license import verify_key

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

mimetypes.add_type("application/manifest+json", ".webmanifest")


def create_server(host: str = "127.0.0.1", port: int = 8092) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            pass

        def _send(self, body: bytes, ctype: str, status: HTTPStatus = HTTPStatus.OK, send_body: bool = True) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if send_body:
                self.wfile.write(body)

        def _send_json(self, obj: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
            self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

        def _serve_static(self, send_body: bool = True) -> None:
            raw_path = urllib.parse.urlparse(self.path).path
            path = urllib.parse.unquote(raw_path)
            if "\x00" in path:
                return self._send(b"Bad Request", "text/plain", HTTPStatus.BAD_REQUEST, send_body=send_body)
            rel = "index.html" if path in {"/", "/index.html"} else path.lstrip("/")
            if ".." in rel.split("/") or rel.startswith("/"):
                return self._send(b"Bad Request", "text/plain", HTTPStatus.BAD_REQUEST, send_body=send_body)
            web_root = WEB_DIR.resolve()
            target = (WEB_DIR / rel).resolve()
            if not target.is_relative_to(web_root) or not target.is_file():
                return self._send(b"Not Found", "text/plain", HTTPStatus.NOT_FOUND, send_body=send_body)
            ctype, _ = mimetypes.guess_type(str(target))
            content_type = (ctype or "application/octet-stream") + (
                "; charset=utf-8"
                if (ctype or "").startswith("text/")
                or (ctype or "").endswith("javascript")
                or (ctype or "") == "application/manifest+json"
                else ""
            )
            self._send(target.read_bytes(), content_type, send_body=send_body)

        def do_GET(self) -> None:
            self._serve_static(send_body=True)

        def do_HEAD(self) -> None:
            self._serve_static(send_body=False)

        def do_POST(self) -> None:
            path = urllib.parse.urlparse(self.path).path
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 256 * 1024:
                    return self._send_json({"ok": False, "error": "Invalid payload size"}, HTTPStatus.BAD_REQUEST)
                body = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception:
                return self._send_json({"ok": False, "error": "Invalid JSON"}, HTTPStatus.BAD_REQUEST)

            if not isinstance(body, dict):
                return self._send_json({"ok": False, "error": "JSON body must be an object"}, HTTPStatus.BAD_REQUEST)

            if path == "/api/analyze":
                try:
                    res = analyze_job_fit(str(body.get("resume") or ""), str(body.get("jd") or ""))
                    return self._send_json({"ok": True, "result": res})
                except ValueError as exc:
                    return self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)

            if path == "/api/verify-license":
                ok, info = verify_key(str(body.get("key") or ""))
                return self._send_json({"ok": ok, "tier": info if ok else "", "error": "" if ok else info}, HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST)

            return self._send_json({"ok": False, "error": "Not Found"}, HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), Handler)
