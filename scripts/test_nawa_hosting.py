"""Contract mutations and real child-process/HTTP adapter tests; no NAWA business code."""
from copy import deepcopy
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from scripts.verify_nawa_contract import ROOT, validate
from workloads.nawa.worker_supervisor import WorkerSupervisor


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text())

    def test_review_contract_valid_but_not_deployable(self):
        report = validate(self.contract)
        self.assertTrue(all(report["checks"].values()))
        self.assertFalse(report["ready_to_deploy"])
        self.assertIn("actual_nawa_image_integration_not_replayed", report["blockers"])

    def test_unsafe_mutations_are_rejected(self):
        mutations = [
            lambda c: c["shared_environment"].update(AUTH_MODE="demo"),
            lambda c: c["shared_environment"].update(SEED_DEMO="true"),
            lambda c: c["shared_environment"].update(MODEL_MODE="hosted"),
            lambda c: c["shared_environment"].update(INLINE_INGESTION="true"),
            lambda c: c["platform"]["replicas"].update(min=0),
            lambda c: c["platform"].update(variant="express"),
            lambda c: c["platform"]["ingress"].update(tls_required=False),
            lambda c: c["platform"]["ingress"].update(additional_exposed_ports=[8000]),
            lambda c: c["containers"][0].update(image="registry.invalid/api:latest"),
            lambda c: c["containers"][0].update(environment={"AUTH_MODE": "demo"}),
            lambda c: c["containers"][1].update(evidence_mount="read_write"),
            lambda c: c["containers"][2].update(command=["python", "-m", "uae_ai.worker"]),
            lambda c: c["containers"][2]["probes"][0].update(failure_threshold=3),
            lambda c: c["configuration_bindings"].update(MODEL_API_KEY={"value": "generated"}),
            lambda c: c["configuration_bindings"]["DATABASE_URL"].update(value="generated"),
            lambda c: c["data"]["evidence"].update(durability="ephemeral"),
            lambda c: c["data"]["recovery"].update(restore_quarantine_required=False),
            lambda c: c["migration"].update(separate_from_runtime=False),
            lambda c: c["deployment_gates"].update(deployment_authorized=True),
            lambda c: c["containers"][0]["probes"][0].update(failure_threshold=30),
            lambda c: c["containers"][2]["probes"][0].update(failure_threshold=32),
            lambda c: c["containers"][2]["probes"][0].update(period_seconds=241),
            lambda c: c["containers"][2]["probes"][0].update(initial_delay_seconds=61),
        ]
        for index, mutate in enumerate(mutations):
            candidate = deepcopy(self.contract)
            mutate(candidate)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                validate(candidate)

    def test_require_deployable_exits_blocked(self):
        result = subprocess.run([sys.executable, "-m", "scripts.verify_nawa_contract", "--require-deployable"],
                                cwd=ROOT, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(json.loads(result.stdout)["ready_to_deploy"])


@unittest.skipUnless(os.name == "posix", "Linux process-group hosting adapter")
class WorkerProbeTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.heartbeat = Path(directory.name) / "heartbeat"

    def start(self, code="import time; time.sleep(60)", **kwargs):
        supervisor = WorkerSupervisor([sys.executable, "-c", code], self.heartbeat,
                                      port=0, stop_grace=.2, **kwargs)
        port = supervisor.start()
        self.addCleanup(supervisor.stop)
        return supervisor, port

    def response(self, port, path):
        try:
            with urlopen("http://127.0.0.1:" + str(port) + path, timeout=3) as response:
                return response.status, response.read()
        except HTTPError as error:
            return error.code, error.read()

    def test_live_during_startup_but_not_ready_without_heartbeat(self):
        _, port = self.start()
        self.assertEqual(self.response(port, "/health/live")[0], 200)
        self.assertEqual(self.response(port, "/health/ready")[0], 503)

    def test_fresh_heartbeat_is_ready_and_unknown_path_is_404(self):
        _, port = self.start()
        self.heartbeat.touch()
        status, body = self.response(port, "/health/ready")
        self.assertEqual(status, 200)
        self.assertNotIn(str(self.heartbeat).encode(), body)
        self.assertEqual(self.response(port, "/not-a-probe")[0], 404)

    def test_stale_or_future_heartbeat_is_not_ready(self):
        _, port = self.start(max_age=1)
        self.heartbeat.touch()
        for offset in (-100, 100):
            stamp = time.time() + offset
            os.utime(self.heartbeat, (stamp, stamp))
            self.assertEqual(self.response(port, "/health/ready")[0], 503)

    def test_missing_heartbeat_after_startup_grace_fails_liveness(self):
        supervisor, port = self.start()
        supervisor.started -= 1000
        self.assertEqual(self.response(port, "/health/live")[0], 503)

    def test_child_exit_overrides_fresh_heartbeat(self):
        supervisor, port = self.start("pass")
        supervisor.child.wait(timeout=5)
        self.heartbeat.touch()
        self.assertEqual(self.response(port, "/health/live")[0], 503)
        self.assertEqual(self.response(port, "/health/ready")[0], 503)

    def test_stop_terminates_owned_child(self):
        supervisor, _ = self.start()
        supervisor.stop()
        self.assertIsNotNone(supervisor.child.poll())
        # Cleanup is deliberately idempotent.
        supervisor.stop()

    def test_sigterm_is_forwarded_and_supervisor_exits(self):
        marker = self.heartbeat.parent / "terminated"
        child_code = ("import signal,time; from pathlib import Path; "
                      "signal.signal(signal.SIGTERM,lambda *_:(Path(" + repr(str(marker)) +
                      ").write_text('stopped'),exit(0))); Path(" + repr(str(self.heartbeat)) +
                      ").touch(); time.sleep(60)")
        launch = ("from workloads.nawa.worker_supervisor import run; import sys; "
                  "raise SystemExit(run([sys.executable,'-c'," + repr(child_code) +
                  "]," + repr(str(self.heartbeat)) + ",port=0))")
        process = subprocess.Popen([sys.executable, "-c", launch], cwd=ROOT)
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        deadline = time.monotonic() + 5
        while not self.heartbeat.exists() and time.monotonic() < deadline:
            time.sleep(.02)
        self.assertTrue(self.heartbeat.exists())
        process.terminate()
        self.assertEqual(process.wait(timeout=5), 0)
        self.assertEqual(marker.read_text(), "stopped")

    def test_unexpected_clean_child_exit_is_failure(self):
        launch = "from workloads.nawa.worker_supervisor import run; import sys; raise SystemExit(run([sys.executable,'-c','pass'],port=0))"
        result = subprocess.run([sys.executable, "-c", launch], cwd=ROOT, timeout=5)
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
