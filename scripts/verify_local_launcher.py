"""Separate verification for optional repository-only local startup helpers."""
from contextlib import redirect_stdout
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import unittest
import urllib.request
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import start_local_dashboard as launch


class LauncherTests(unittest.TestCase):
    def test_port_boundaries(self):
        self.assertEqual(launch.parse_args(["--port", "0"]).port, 0)
        self.assertEqual(launch.parse_args(["--port", "65535"]).port, 65535)
        for port in ("-1", "65536", "bad"):
            with self.subTest(port=port), redirect_stdout(io.StringIO()), patch("sys.stderr", io.StringIO()):
                with self.assertRaises(SystemExit):
                    launch.parse_args(["--port", port])

    def test_configuration_is_not_mutated_or_disclosed(self):
        env = {"SECURECLOUD_DATABASE_URL": "PRIVATE-URL", "OTHER": "PRIVATE"}
        before = env.copy()
        self.assertFalse(launch.disconnected_configuration(env))
        self.assertEqual(env, before)
        for flag in ("true", "TRUE"):
            self.assertFalse(launch.disconnected_configuration({"SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS": flag}))
        self.assertTrue(launch.disconnected_configuration({}))

    def test_busy_port_uses_different_loopback_port(self):
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            with launch.reserve_socket(port) as selected:
                self.assertEqual(selected.getsockname()[0], "127.0.0.1")
                self.assertNotEqual(selected.getsockname()[1], port)

    def test_windows_denied_port_falls_back(self):
        sock = Mock()
        sock.bind.side_effect = [PermissionError(13, "denied"), None]
        with patch.object(launch.socket, "socket", return_value=sock):
            self.assertIs(launch.reserve_socket(56982), sock)
        self.assertEqual(sock.bind.call_args_list[0].args[0], ("127.0.0.1", 56982))
        self.assertEqual(sock.bind.call_args_list[1].args[0], ("127.0.0.1", 0))

    def test_failed_fallback_closes_owned_socket(self):
        sock = Mock()
        sock.bind.side_effect = PermissionError(13, "denied")
        with patch.object(launch.socket, "socket", return_value=sock), self.assertRaises(PermissionError):
            launch.reserve_socket(56982)
        sock.close.assert_called_once()

    def test_zero_port_is_not_retried(self):
        sock = Mock()
        sock.bind.side_effect = OSError("failed")
        with patch.object(launch.socket, "socket", return_value=sock), self.assertRaises(OSError):
            launch.reserve_socket(0)
        sock.bind.assert_called_once()

    def test_check_does_not_bind_or_create_application(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(launch, "audit_environment", return_value={"reference_environment_matches": True}), patch.object(launch, "reserve_socket") as reserve, patch.object(launch, "application") as app, redirect_stdout(io.StringIO()):
            self.assertEqual(launch.main(["--check"]), 0)
        reserve.assert_not_called()
        app.assert_not_called()

    def test_environment_mismatch_stops_before_binding(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(launch, "audit_environment", return_value={"reference_environment_matches": False}), patch.object(launch, "reserve_socket") as reserve, redirect_stdout(io.StringIO()):
            self.assertEqual(launch.main([]), 2)
        reserve.assert_not_called()

    def test_external_opt_in_stops_before_runtime_check_without_echoing_values(self):
        output = io.StringIO()
        with patch.dict(os.environ, {"SECURECLOUD_DATABASE_URL": "PRIVATE-URL"}, clear=True), patch.object(launch, "audit_environment") as audit, redirect_stdout(output):
            self.assertEqual(launch.main([]), 2)
        audit.assert_not_called()
        self.assertNotIn("PRIVATE-URL", output.getvalue())

    def test_application_disables_external_connections_without_replacing_access_settings(self):
        with patch("securecloud.app.create_app") as create:
            launch.application()
        self.assertEqual(create.call_args.kwargs, {"db_path": ROOT / ".local" / "demo.sqlite3", "allow_external_connections": False})

    def test_browser_waits_for_started_server(self):
        server = Mock(started=False)
        finished = threading.Event()
        finished.set()
        with patch.object(launch.webbrowser, "open") as browser, redirect_stdout(io.StringIO()):
            launch.announce(server, finished, "http://127.0.0.1:1/", True)
        browser.assert_not_called()
        server.started = True
        with patch.object(launch.webbrowser, "open", return_value=True) as browser, redirect_stdout(io.StringIO()):
            launch.announce(server, threading.Event(), "http://127.0.0.1:1/", True)
        browser.assert_called_once_with("http://127.0.0.1:1/")

    def test_browser_failure_is_nonfatal(self):
        with patch.object(launch.webbrowser, "open", side_effect=OSError("private error")), redirect_stdout(io.StringIO()) as output:
            launch.announce(Mock(started=True), threading.Event(), "http://127.0.0.1:1/", True)
        self.assertIn("Use the address above", output.getvalue())
        self.assertNotIn("private error", output.getvalue())

    def test_no_browser_when_not_requested(self):
        with patch.object(launch.webbrowser, "open") as browser, redirect_stdout(io.StringIO()):
            launch.announce(Mock(started=True), threading.Event(), "http://127.0.0.1:1/", False)
        browser.assert_not_called()

    def test_real_check_subprocess(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/start_local_dashboard.py"), "--check"], cwd=ROOT.parent, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No server or database was opened", result.stdout)

    def test_real_server_busy_port_and_preserved_workspace(self):
        database = ROOT / ".local" / "demo.sqlite3"
        before = hashlib.sha256(database.read_bytes()).hexdigest()
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            requested = occupied.getsockname()[1]
            proc = subprocess.Popen([sys.executable, "-u", str(ROOT / "scripts/start_local_dashboard.py"), "--port", str(requested)], cwd=ROOT.parent, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            lines = []
            def collect():
                for line in proc.stdout:
                    lines.append(line.strip())
            reader = threading.Thread(target=collect, daemon=True)
            reader.start()
            try:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and not any(line.startswith("Dashboard ready: ") for line in lines) and proc.poll() is None:
                    time.sleep(0.05)
                ready = next((line for line in lines if line.startswith("Dashboard ready: ")), None)
                self.assertIsNotNone(ready, repr(lines))
                url = ready.split("Dashboard ready: ", 1)[1].split("#", 1)[0]
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                self.assertNotEqual(int(url.split(":")[2].split("/")[0]), requested)
                with urllib.request.urlopen(url + "api/health", timeout=5) as response:
                    self.assertEqual(response.status, 200)
                with urllib.request.urlopen(url, timeout=5) as response:
                    self.assertIn('id="offline-cloud"', response.read().decode("utf-8"))
            finally:
                if proc.poll() is None:
                    proc.terminate()  # Only the child created by this test.
                proc.wait(timeout=10)
                reader.join(timeout=2)
                proc.stdout.close()
        self.assertEqual(before, hashlib.sha256(database.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LauncherTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {"scope": "Optional repository-only launcher; separate from selected application/reviewer ZIP acceptance.",
              "run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
              "skipped": len(result.skipped), "passed": result.wasSuccessful(),
              "python": sys.version.split()[0], "external_connections": 0,
              "active_database_bytes_unchanged": result.wasSuccessful()}
    if args.output:
        Path(args.output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    raise SystemExit(0 if result.wasSuccessful() else 1)
