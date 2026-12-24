"""Offline metadata and subprocess boundary regression tests; no Azure credentials."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from scripts.azure_preflight import (AzureCliReader, Blocked, FixtureReader, ROOT,
    bounded_cli_stdout, evaluate, prefix, private_local_path, request_plan, validate_target)

FIXTURE = ROOT / "fixtures/azure-preflight/synthetic.json"


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads(FIXTURE.read_text())
        self.target = self.bundle["target"]
        self.responses = self.bundle["responses"]

    def run_report(self, target=None):
        target = target or self.target
        reader = FixtureReader(target, self.responses)
        return evaluate(target, reader), reader

    def test_consistent_fixture_never_authorizes_deployment(self):
        report, reader = self.run_report()
        self.assertTrue(report["metadata_conditions_met"])
        self.assertFalse(report["ready_to_deploy"])
        self.assertFalse(report["live_inventory_observed"])
        self.assertFalse(report["cloud_mutation_performed"])
        self.assertEqual(len(reader.completed), 7)
        self.assertTrue(all(report["checks"].values()))

    def test_invalid_targets_stop_before_any_reads(self):
        mutations = [("tenant_id", "bad"), ("resource_group", "../other"),
            ("environment_name", "production"), ("owner_reference", "a b"),
            ("workload_name", "https://other"), ("command", "anything"),
            ("expected_location", None)]
        for key, value in mutations:
            with self.subTest(key=key):
                target = copy.deepcopy(self.target)
                target[key] = value
                report, reader = self.run_report(target)
                self.assertFalse(report["metadata_conditions_met"])
                self.assertEqual(reader.completed, [])
        for key, value in [("registry", "abc?query"), ("runtime_identity", "nawa-fixture-migration")]:
            with self.subTest(binding=key):
                target = copy.deepcopy(self.target)
                target["bindings"][key] = value
                report, reader = self.run_report(target)
                self.assertFalse(report["metadata_conditions_met"])
                self.assertEqual(reader.completed, [])

    def test_example_cannot_be_live_target(self):
        with self.assertRaises(Blocked):
            validate_target(self.target, live=True)

    def test_account_mismatch_stops_before_resource_group(self):
        self.responses["account"]["tenantId"] = "44444444-4444-4444-8444-444444444444"
        report, reader = self.run_report()
        self.assertFalse(report["metadata_conditions_met"])
        self.assertEqual(reader.completed, ["cli_version", "account"])

    def test_owner_mismatch_stops_before_inventory(self):
        self.responses["resource_group"]["tags"]["ownerReference"] = "other-owner"
        report, reader = self.run_report()
        self.assertFalse(report["metadata_conditions_met"])
        self.assertEqual(reader.completed[-1], "resource_group")

    def test_next_link_is_never_followed_or_echoed(self):
        sentinel = "https://untrusted.invalid/PRIVATE-SENTINEL"
        self.responses["inventory"]["nextLink"] = sentinel
        report, reader = self.run_report()
        self.assertFalse(report["metadata_conditions_met"])
        self.assertEqual(reader.completed[-1], "inventory")
        self.assertNotIn(sentinel, json.dumps(report))

    def test_inventory_scope_completeness_uniqueness_and_bound(self):
        original = copy.deepcopy(self.responses["inventory"]["value"])
        cases = [original[1:], original + [original[0]], original * 51,
                 [{**original[0], "id": "/subscriptions/other/providers/x/y"}, *original[1:]]]
        for rows in cases:
            with self.subTest(rows=len(rows)):
                self.responses["inventory"]["value"] = rows
                report, reader = self.run_report()
                self.assertFalse(report["metadata_conditions_met"])
                self.assertEqual(reader.completed[-1], "inventory")

    def test_all_create_only_collisions_block(self):
        for kind, suffix in [("Microsoft.App/containerApps", ""), ("Microsoft.App/jobs", "-migrate"),
                             ("Microsoft.ManagedIdentity/userAssignedIdentities", "-migration")]:
            with self.subTest(kind=kind):
                self.responses = copy.deepcopy(self.bundle["responses"])
                self.responses["inventory"]["value"].append({
                    "id": prefix(self.target) + "/providers/" + kind + "/" + self.target["workload_name"] + suffix})
                report, reader = self.run_report()
                self.assertFalse(report["metadata_conditions_met"])
                self.assertEqual(reader.completed[-1], "inventory")

    def test_unsafe_or_missing_selected_flags_block(self):
        cases = [("registry", "adminUserEnabled", True), ("registry", "anonymousPullEnabled", True),
            ("registry", "roleAssignmentMode", "AbacRepositoryPermissions"),
            ("key_vault", "enableRbacAuthorization", False),
            ("key_vault", "enableSoftDelete", None), ("key_vault", "enablePurgeProtection", False),
            ("runtime_identity", "principalId", "invalid")]
        for role, key, value in cases:
            with self.subTest(role=role, key=key):
                responses = copy.deepcopy(self.responses)
                responses[role][key] = value
                report = evaluate(self.target, FixtureReader(self.target, responses))
                self.assertFalse(report["metadata_conditions_met"])
                self.assertFalse(report["ready_to_deploy"])

    def test_report_omits_raw_metadata_and_identifiers(self):
        sentinel = "PRIVATE-SENTINEL-DO-NOT-ECHO"
        self.responses["key_vault"]["unexpected"] = sentinel
        self.responses["resource_group"]["tags"]["private"] = sentinel
        report, _ = self.run_report()
        self.assertTrue(report["metadata_conditions_met"])
        output = json.dumps(report)
        for value in [sentinel, self.target["subscription_id"], self.target["tenant_id"],
                      self.target["resource_group"], self.target["owner_reference"]]:
            self.assertNotIn(value, output)

    def test_command_plan_is_fixed_get_scope(self):
        plan = request_plan(self.target)
        self.assertEqual(len(plan), 7)
        for label, args in plan.items():
            self.assertEqual(args[-3:], ["--output", "json", "--only-show-errors"])
            self.assertNotIn("--debug", args)
            if label in {"cli_version", "account"}:
                continue
            self.assertEqual(args[:3], ["rest", "--method", "GET"])
            url = args[args.index("--url") + 1]
            self.assertTrue(url.startswith("https://management.azure.com" + prefix(self.target)))
            for forbidden in ["listKeys", "/secrets", "/storages", "listCredentials"]:
                self.assertNotIn(forbidden.lower(), url.lower())
            self.assertNotIn("--body", args)

    def test_live_paths_must_be_ignored_local(self):
        private_local_path(ROOT / ".local/preflight/result.json")
        with self.assertRaises(Blocked):
            private_local_path(ROOT / "evidence/result.json")
        with self.assertRaises(Blocked):
            private_local_path(ROOT.parent / "outside.json")

    def test_fixture_cli_requires_new_path_and_never_ready(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "result.json"
            command = [sys.executable, "-m", "scripts.azure_preflight", "--fixture", str(FIXTURE),
                       "--output", str(output), "--require-ready"]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 2, result.stderr)
            report = json.loads(output.read_text())
            self.assertTrue(report["metadata_conditions_met"])
            self.assertFalse(report["ready_to_deploy"])
            again = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(again.returncode, 2)
            self.assertEqual(json.loads(again.stdout)["blocked_reason"], "use_new_output_path")


class StreamingBoundaryTests(unittest.TestCase):
    def test_consumer_never_reads_more_than_one_byte_beyond_the_limit(self):
        process = Mock(pid=12345)
        process.stdout.fileno.return_value = 9
        selector = Mock()
        selector.select.return_value = [(object(), object())]
        with patch("scripts.azure_preflight.selectors.DefaultSelector") as factory, \
             patch("scripts.azure_preflight.os.read", side_effect=[b"a" * 60, b"b" * 5]) as read, \
             patch("scripts.azure_preflight.os.killpg", create=True) as stop, \
             patch("scripts.azure_preflight.signal.SIGKILL", 9, create=True):
            factory.return_value.__enter__.return_value = selector
            with self.assertRaisesRegex(Blocked, "^azure_cli_response_limit$"):
                bounded_cli_stdout(process, timeout=1, response_limit=64)
        self.assertEqual([call.args[1] for call in read.call_args_list], [65, 5])
        stop.assert_called_once_with(process.pid, 9)
        process.wait.assert_called_once_with(timeout=5)
        process.stdout.close.assert_called_once()

    def test_selector_timeout_still_cleans_the_owned_process(self):
        process = Mock(pid=12345)
        selector = Mock()
        selector.select.return_value = []
        with patch("scripts.azure_preflight.selectors.DefaultSelector") as factory, \
             patch("scripts.azure_preflight.os.killpg", create=True) as stop, \
             patch("scripts.azure_preflight.signal.SIGKILL", 9, create=True):
            factory.return_value.__enter__.return_value = selector
            with self.assertRaisesRegex(Blocked, "^azure_cli_timeout$"):
                bounded_cli_stdout(process, timeout=1, response_limit=64)
        self.assertEqual(stop.call_count, 1)
        process.stdout.close.assert_called_once()


@unittest.skipUnless(os.name == "posix", "POSIX subprocess transport")
class CliTransportTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads(FIXTURE.read_text())
        self.target = self.bundle["target"]
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def executable(self, body):
        path = self.directory / "az-shim"
        path.write_text("#!" + sys.executable + "\n" + body)
        path.chmod(0o700)
        return str(path)

    def test_controlled_executable_exercises_exact_command_vectors(self):
        data = self.directory / "fixture.json"
        data.write_text(json.dumps(self.bundle["responses"]))
        log = self.directory / "commands.jsonl"
        mapping = {json.dumps(args): label for label, args in request_plan(self.target).items()}
        script = "import json,sys\nfrom pathlib import Path\n"
        script += "mapping = " + repr(mapping) + "\n"
        script += "with open(" + repr(str(log)) + ", 'a') as out: out.write(json.dumps(sys.argv[1:]) + '\\n')\n"
        script += "data = json.loads(Path(" + repr(str(data)) + ").read_text())\n"
        script += "print(json.dumps(data[mapping[json.dumps(sys.argv[1:])]]))\n"
        reader = AzureCliReader(self.target, executable=self.executable(script), mode="controlled_cli_shim")
        report = evaluate(self.target, reader)
        self.assertTrue(report["metadata_conditions_met"], report)
        self.assertFalse(report["live_inventory_observed"])
        self.assertEqual(report["observation_mode"], "controlled_cli_shim")
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        self.assertEqual(calls, list(request_plan(self.target).values()))

    def test_process_timeout_is_bounded(self):
        reader = AzureCliReader(self.target, executable=self.executable("import time\ntime.sleep(60)\n"),
                                mode="controlled_cli_shim", timeout=0.1)
        start = time.monotonic()
        with self.assertRaisesRegex(Blocked, "^azure_cli_timeout$"):
            reader.read("cli_version")
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(reader.completed, [])

    def test_oversize_error_and_non_json_do_not_escape(self):
        cases = [("print('x' * 1024)\n", "azure_cli_response_limit"),
                 ("import sys\nprint('PRIVATE-SENTINEL',file=sys.stderr)\nsys.exit(1)\n", "azure_cli_query_failed"),
                 ("print('PRIVATE-SENTINEL')\n", "azure_cli_response_unavailable")]
        for body, expected in cases:
            with self.subTest(expected=expected):
                reader = AzureCliReader(self.target, executable=self.executable(body),
                                        mode="controlled_cli_shim", response_limit=64)
                report = evaluate(self.target, reader)
                self.assertFalse(report["metadata_conditions_met"])
                self.assertEqual(report["blockers"][0], expected)
                self.assertNotIn("PRIVATE-SENTINEL", json.dumps(report))

    def test_oversize_stream_stops_before_the_process_deadline(self):
        pidfile = self.directory / "owned.pid"
        body = "import os,time\nfrom pathlib import Path\n"
        body += "Path(" + repr(str(pidfile)) + ").write_text(str(os.getpid()))\n"
        body += "os.write(1,b'x'*8192)\ntime.sleep(60)\n"
        reader = AzureCliReader(self.target, executable=self.executable(body),
                                mode="controlled_cli_shim", response_limit=64, timeout=10)
        start = time.monotonic()
        with self.assertRaisesRegex(Blocked, "^azure_cli_response_limit$"):
            reader.read("cli_version")
        elapsed = time.monotonic()-start
        self.assertLess(elapsed, 5)
        print("AZURE_PREFLIGHT_STREAM_OBSERVATION=" + json.dumps({"scenario": "stdout_overflow",
              "configured_response_limit_bytes": 64, "elapsed_seconds": round(elapsed, 6),
              "response_limit_rejection_verified": True}))
        self.assertEqual(reader.completed, [])
        with self.assertRaises(ProcessLookupError):
            os.kill(int(pidfile.read_text()), 0)

    @unittest.skipUnless(sys.platform == "linux", "Linux /proc child-state observation")
    def test_timeout_stops_a_descendant_that_outlives_its_parent(self):
        pidfile = self.directory / "descendant.pid"
        child = "import os,time;from pathlib import Path;Path(" + repr(str(pidfile)) + ").write_text(str(os.getpid()));time.sleep(60)"
        body = "import subprocess,sys,time\nfrom pathlib import Path\n"
        body += "subprocess.Popen([sys.executable,'-c'," + repr(child) + "])\n"
        body += "while not Path(" + repr(str(pidfile)) + ").exists(): time.sleep(.005)\n"
        body += "print('\"2.0.0\"',flush=True)\n"
        # An independently owned process outside the reader's new session must survive.
        sentinel = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(60)"], start_new_session=True)
        def remove_sentinel():
            sentinel.kill()
            sentinel.wait(timeout=5)
        self.addCleanup(remove_sentinel)
        def remove_owned_child():
            if pidfile.exists():
                try:
                    os.kill(int(pidfile.read_text()), __import__("signal").SIGKILL)
                except ProcessLookupError:
                    pass
        self.addCleanup(remove_owned_child)
        reader = AzureCliReader(self.target, executable=self.executable(body), mode="controlled_cli_shim", timeout=1)
        start = time.monotonic()
        with self.assertRaisesRegex(Blocked, "^azure_cli_timeout$"):
            reader.read("cli_version")
        child_pid = int(pidfile.read_text())
        end = time.monotonic()+3
        while time.monotonic()<end:
            try:
                state = Path("/proc/" + str(child_pid) + "/stat").read_text().rsplit(") ", 1)[1].split()[0]
            except FileNotFoundError:
                break
            if state == "Z":
                break
            time.sleep(.01)
        else:
            self.fail("Owned descendant remained running after timeout")
        self.assertIsNone(sentinel.poll())
        self.assertEqual(reader.completed, [])
        print("AZURE_PREFLIGHT_STREAM_OBSERVATION=" + json.dumps({"scenario": "inherited_stdout",
              "configured_timeout_seconds": 1, "elapsed_seconds": round(time.monotonic()-start, 6),
              "descendant_stopped": True, "unrelated_owned_process_preserved": True}))

    def test_closed_stdout_does_not_remove_the_process_deadline(self):
        body = "import os,time\nos.close(1)\ntime.sleep(60)\n"
        reader = AzureCliReader(self.target, executable=self.executable(body), mode="controlled_cli_shim", timeout=.2)
        with self.assertRaisesRegex(Blocked, "^azure_cli_timeout$"):
            reader.read("cli_version")
        self.assertEqual(reader.completed, [])

    def test_exact_byte_limit_is_accepted_and_next_byte_is_rejected(self):
        body = "import os\nos.write(1,b'\"'+b'x'*62+b'\"')\n"
        executable = self.executable(body)
        reader = AzureCliReader(self.target, executable=executable, mode="controlled_cli_shim", response_limit=64)
        self.assertEqual(reader.read("cli_version"), "x"*62)
        self.assertEqual(reader.completed, ["cli_version"])
        reader = AzureCliReader(self.target, executable=executable, mode="controlled_cli_shim", response_limit=63)
        with self.assertRaisesRegex(Blocked, "^azure_cli_response_limit$"):
            reader.read("cli_version")
        self.assertEqual(reader.completed, [])


if __name__ == "__main__":
    unittest.main()
