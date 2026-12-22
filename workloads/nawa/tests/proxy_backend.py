"""Controlled proxy fixture. This is not the NAWA API and performs no authentication."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status = 503 if self.path == "/health/ready" and Path("/tmp/unavailable").exists() else 200
        if self.path == "/api/denied":
            status = 401
        data = json.dumps({"fixture_backend": True, "path": self.path,
                           "host": self.headers.get("Host"),
                           "forwarded_proto": self.headers.get("X-Forwarded-Proto"),
                           "forwarded_for": self.headers.get("X-Forwarded-For")}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-Correlation-ID", "generated-proxy-fixture")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
