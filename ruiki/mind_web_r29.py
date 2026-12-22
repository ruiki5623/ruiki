"""Loopback-only R29 conversation/control-center experiment.

No browser storage, external requests, or access to product/desktop tools.
The browser token prevents cross-origin submissions, not malicious local apps.
"""
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_urlsafe, compare_digest
from urllib.parse import urlsplit
import json
import re

from .adapter import strict_json
from .companion_r28 import Companion, Endpoint
from .mind_r29 import CommunicationProfile

STATIC = Path(__file__).with_name("mind_ui")
MAX_BODY = 12288


class MindServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, client, port=3091):
        self.client = client
        self.token = token_urlsafe(32)
        super().__init__(("127.0.0.1", port), MindHandler)
        self.origin = f"http://127.0.0.1:{self.server_port}"

    def server_close(self):
        self.client.close()
        super().server_close()


class MindHandler(BaseHTTPRequestHandler):
    server_version = "RuikiMind/0.1"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_):
        # No transcript, endpoint credentials or submitted text in logs.
        pass

    def reply(self, status, body, mime="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; img-src 'self'; base-uri 'none'; "
                         "form-action 'none'; frame-ancestors 'none'")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass

    def document(self, status, data):
        self.reply(status, json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8"))

    def allowed_host(self):
        return self.headers.get_all("Host") == [self.server.origin.removeprefix("http://")]

    def do_GET(self):
        if not self.allowed_host():
            return self.document(403, {"error": "HOST"})
        files = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/mind.css": ("mind.css", "text/css; charset=utf-8"),
                 "/mind.js": ("mind.js", "application/javascript; charset=utf-8")}
        path = urlsplit(self.path).path
        if path == "/bridge/token":
            # Same loopback boundary as the lab page. No CORS; server-side
            # workspace proxy reads it, never exposes it to its browser.
            return self.document(200, {"token": self.server.token})
        if path not in files:
            return self.document(404, {"error": "NOT_FOUND"})
        name, mime = files[path]
        try:
            body = (STATIC / name).read_bytes()
        except OSError:
            return self.document(500, {"error": "UI_ASSET"})
        if name == "index.html":
            body = body.replace(b"__MIND_TOKEN__", self.server.token.encode("ascii"))
        self.reply(200, body, mime)

    def do_POST(self):
        # Numeric host, origin, per-process token, exact routes. No CORS.
        supplied = self.headers.get_all("X-Ruiki-Token")
        if (not self.allowed_host() or self.headers.get_all("Origin") != [self.server.origin]
                or not supplied or len(supplied) != 1 or not supplied[0].isascii()
                or not compare_digest(supplied[0], self.server.token)):
            return self.document(403, {"error": "ORIGIN_OR_TOKEN"})
        if self.headers.get_all("Content-Type") != ["application/json"] or self.headers.get("Transfer-Encoding"):
            return self.document(400, {"error": "CONTENT_TYPE"})
        lengths = self.headers.get_all("Content-Length")
        if not lengths or len(lengths) != 1 or not re.fullmatch("[0-9]{1,5}", lengths[0]):
            return self.document(400, {"error": "CONTENT_LENGTH"})
        n = int(lengths[0])
        if not 0 < n <= MAX_BODY:
            return self.document(413, {"error": "BODY_SIZE"})
        try:
            raw = self.rfile.read(n)
            if len(raw) != n:
                raise ValueError("BODY_SIZE")
            body = strict_json(raw)
            if type(body) is not dict:
                raise ValueError("BODY")
            client = self.server.client
            if self.path == "/api/state" and not body:
                result = client.communication_state()
            elif self.path == "/api/settings" and set(body) == {"profile", "emotion"}:
                client.configure_communication(CommunicationProfile.parse(body["profile"]), body["emotion"])
                result = client.communication_state()
            elif self.path == "/api/chat" and set(body) in ({"text", "role"}, {"text", "role", "session_id"}):
                if "session_id" in body and body["session_id"] is None:
                    raise ValueError("WORKSPACE_SESSION")
                result = client.ask(body["text"], role=body["role"], session_id=body.get("session_id"))
            elif self.path == "/api/event" and set(body) == {"event"}:
                client.event(body["event"])
                result = client.communication_state()
            elif self.path == "/api/reset" and (not body or set(body) == {"session_id"}):
                if body and body["session_id"] is None:
                    raise ValueError("WORKSPACE_SESSION")
                client.reset(body.get("session_id"))
                result = client.communication_state()
            else:
                return self.document(400, {"error": "ROUTE_OR_BODY"})
            self.document(200, result)
        except (ValueError, TimeoutError, OSError) as exc:
            code = str(exc)
            code = code if re.fullmatch("[A-Z][A-Z0-9_]{0,63}", code) else "REQUEST_FAILED"
            self.document(409 if code == "MODEL_BUSY" else 400, {"error": code})


def main(argv=None):
    parser = ArgumentParser(description="Ruiki R29 communication-first / experimental / synthetic only")
    parser.add_argument("--social-port", type=int, default=8080)
    parser.add_argument("--social-model", default="local")
    parser.add_argument("--technical-port", type=int)
    parser.add_argument("--technical-model")
    parser.add_argument("--ui-port", type=int, default=3091)
    parser.add_argument("--deadline", type=float, default=30)
    parser.add_argument("--approve-local-context", action="store_true")
    args = parser.parse_args(argv)
    if not args.approve_local_context:
        parser.error("--approve-local-context required; verify local endpoints; use synthetic data only")
    if (args.technical_port is None) != (args.technical_model is None):
        parser.error("technical port and model must be specified together")
    if not 1 <= args.ui_port <= 65535:
        parser.error("invalid UI port")
    if args.ui_port in (args.social_port, args.technical_port):
        parser.error("UI port must differ from model ports")
    social = Endpoint(args.social_port, args.social_model)
    technical = Endpoint(args.technical_port, args.technical_model) if args.technical_port is not None else None
    client = Companion(social, technical, deadline=args.deadline, profile=CommunicationProfile())
    try:
        server = MindServer(client, args.ui_port)
    except OSError:
        client.close()
        parser.exit(1, "Unable to bind requested loopback UI port. No other process was stopped.\n")
    with server:
        print(f"Ruiki Mind — EXPERIMENTAL / synthetic only\n{server.origin}\n"
              "Verify endpoint identity separately. Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
