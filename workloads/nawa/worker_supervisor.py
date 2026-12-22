"""Linux hosting adapter: supervise the existing NAWA worker and expose HTTP probes.

No document parsing, database access, credentials or model calls are implemented here.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
from threading import Event, Thread
import time


class ProbeServer(HTTPServer):
    request_queue_size = 5

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(2)
        return connection, address


class WorkerSupervisor:
    def __init__(self, command, heartbeat, *, port=8001, max_age=300, startup_grace=300, stop_grace=20):
        self.command = list(command)
        self.heartbeat = Path(heartbeat)
        self.port = port
        self.max_age = max_age
        self.startup_grace = startup_grace
        self.stop_grace = stop_grace
        self.child = None
        self.started = None
        self.server = None
        self.thread = None

    def healthy(self, ready):
        if self.child is None or self.child.poll() is not None:
            return False
        try:
            info = self.heartbeat.stat()
            age = time.time() - info.st_mtime
            fresh = stat.S_ISREG(info.st_mode) and 0 <= age <= self.max_age
        except OSError:
            fresh = False
        return fresh or (not ready and time.monotonic() - self.started < self.startup_grace)

    def start(self):
        owner = self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path not in {"/health/live", "/health/ready"}:
                    self.send_error(404)
                    return
                ok = owner.healthy(self.path == "/health/ready")
                data = json.dumps({"status": "ok" if ok else "not_ready",
                                   "scope": "worker_process_and_heartbeat_only"}).encode()
                self.send_response(200 if ok else 503)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *_):
                pass

        self.server = ProbeServer(("0.0.0.0", self.port), Handler)
        try:
            self.started = time.monotonic()
            self.child = subprocess.Popen(self.command, start_new_session=True)
            thread = Thread(target=self.server.serve_forever, kwargs={"poll_interval": .1}, daemon=True)
            thread.start()
            self.thread = thread
        except BaseException:
            self.stop()
            raise
        return self.server.server_port

    def stop(self):
        if self.server is not None:
            if self.thread is not None:
                self.server.shutdown()
                self.thread.join(timeout=3)
            self.server.server_close()
        if self.child is not None:
            # Only the process group created by start_new_session is signalled.
            try:
                os.killpg(self.child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            deadline = time.monotonic() + self.stop_grace
            while time.monotonic() < deadline:
                self.child.poll()
                try:
                    os.killpg(self.child.pid, 0)
                except ProcessLookupError:
                    break
                time.sleep(.05)
            try:
                os.killpg(self.child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.child.wait(timeout=5)


def run(command=None, heartbeat=None, *, port=8001):
    stopping = Event()
    def request_stop(*_):
        stopping.set()
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    supervisor = WorkerSupervisor(command or [sys.executable, "-m", "uae_ai.worker"],
        heartbeat or os.environ.get("WORKER_HEARTBEAT_FILE", "/tmp/nawa-worker-heartbeat"), port=port)
    try:
        supervisor.start()
        while not stopping.wait(.1):
            if supervisor.child.poll() is not None:
                return 1  # Even an unexpected clean exit must restart this long-running service.
        return 0
    finally:
        supervisor.stop()


if __name__ == "__main__":
    raise SystemExit(run())
