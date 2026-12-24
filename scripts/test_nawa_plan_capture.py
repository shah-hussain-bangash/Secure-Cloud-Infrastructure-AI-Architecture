"""Private-format synthetic capture and real controlled-process tests; no Azure."""
from copy import deepcopy
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.azure_preflight import Blocked, FixtureReader, ROOT, request_plan
from scripts.nawa_plan_capture import (CaptureTransport, account_matches, capture_packet,
    compile_artifact, json_bytes, validate_artifacts, what_if_arguments)
from scripts.nawa_plan_intake import decode, digest, fingerprint, parameters
from scripts.nawa_plan_roles import exact_bootstrap_ids


class ControlledMetadata(FixtureReader):
    mode = "controlled_cli_shim"


class CaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = os.environ.get("NAWA_PLAN_COMPILED_DIRECTORY")
        if not directory:
            raise unittest.SkipTest("Set NAWA_PLAN_COMPILED_DIRECTORY to fresh compiled artifacts")
        cls.template_raw = (Path(directory) / "main.json").read_bytes()
        cls.parameter_document = decode((Path(directory) / "dev.parameters.json").read_bytes())

    def setUp(self):
        (ROOT / ".local").mkdir(exist_ok=True)
        self.temp = TemporaryDirectory(prefix="synthetic capture ", dir=ROOT / ".local")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.bundle = self.directory / "new private packet"
        original = json.loads((ROOT / "fixtures/azure-preflight/synthetic.json").read_text(encoding="utf-8"))
        self.target = original["target"]
        self.target.update(classification="private_live_target", owner_reference="controlled-capture-owner")
        self.responses = original["responses"]
        self.responses["cli_version"] = "2.76.0"
        for row in [self.responses["resource_group"], *self.responses["inventory"]["value"]]:
            row["tags"]["ownerReference"] = self.target["owner_reference"]
        document = deepcopy(self.parameter_document)
        updates = {key: self.target[field] for key, field in {
            "environmentName": "environment_name", "workloadName": "workload_name",
            "ownerReference": "owner_reference", "location": "expected_location"}.items()}
        updates.update({key: self.target["bindings"][role] for key, role in {
            "environmentResourceName": "environment", "runtimeIdentityName": "runtime_identity",
            "registryName": "registry", "keyVaultName": "key_vault"}.items()})
        for key in ("apiImage", "webImage", "workerImage"):
            updates[key] = document["parameters"][key]["value"].replace("reviewonly.azurecr.io", "fixtureacr.azurecr.io")
        for key, value in updates.items():
            document["parameters"][key] = {"value": value}
        self.parameters_raw = json_bytes(document)
        values = parameters(decode(self.template_raw), document)
        rows = [{"resourceId": rid, "changeType": "Create"} for rid in
                exact_bootstrap_ids(decode(self.template_raw), self.target, values).values()]
        self.result = {"status": "Succeeded", "properties": {"changes": rows}}
        self.revision, self.inputs = "a"*40, {"controlled-source": "b"*64}
        self.calls = []
        test = self
        class Transport:
            mode = "controlled_cli_shim"
            def __init__(self, target):
                self.metadata = ControlledMetadata(target, test.responses)
            def what_if(self, target, bundle, revision):
                test.calls.append(what_if_arguments(target, bundle, revision))
                return json_bytes(test.result)
        self.transport = Transport

    def compile(self, compiler, destination):
        destination.write_bytes(self.template_raw)
        destination.chmod(0o600)
        return self.template_raw, digest(b"controlled compiler fixture")

    def capture(self, **overrides):
        options = {"context": lambda: (self.revision, deepcopy(self.inputs)),
                   "compile_template": self.compile, "transport_factory": self.transport}
        options.update(overrides)
        return capture_packet(json_bytes(self.target), self.parameters_raw, self.bundle, Path("unused"), **options)

    def test_matching_controlled_packet_is_bound_and_cannot_claim_live_capture(self):
        result = self.capture()
        self.assertTrue(result["packet_written"] and result["scope_conditions_met"])
        self.assertEqual(result["observation_mode"], "controlled_cli_shim")
        for key in ("live_mode_cli_process_completed", "provider_origin_authenticated",
                    "complete_provider_coverage_verified", "iam_properties_reviewed", "deployment_authorized", "ready_to_deploy"):
            self.assertIs(result[key], False)
        capture = decode((self.bundle / "capture.json").read_bytes())
        self.assertEqual(capture["classification"], "controlled_capture_not_live")
        self.assertEqual(capture["source_revision"], self.revision)
        self.assertEqual(capture["target_fingerprint"], fingerprint(self.target))
        for file, field in (("main.json", "template_sha256"), ("parameters.json", "parameters_sha256"), ("what-if.json", "what_if_sha256")):
            self.assertEqual(digest((self.bundle / file).read_bytes()), capture[field])
        self.assertNotIn(self.target["subscription_id"], json.dumps(result))
        self.assertEqual(len(self.calls), 1)

    def test_command_is_one_fixed_preview_with_no_deployment_filters_or_remote_template(self):
        args = what_if_arguments(self.target, self.bundle, self.revision)
        self.assertEqual(args[:3], ["deployment", "group", "what-if"])
        self.assertEqual(args[args.index("--validation-level")+1], "ProviderNoRbac")
        self.assertEqual(args[args.index("--parameters")+1], "@"+str(self.bundle / "parameters.json"))
        self.assertEqual(args[args.index("--result-format")+1], "ResourceIdOnly")
        self.assertIn("--no-pretty-print", args)
        for forbidden in ("create", "login", "set", "--confirm-with-what-if", "--query", "--exclude-change-types", "--template-uri", "--debug"):
            self.assertNotIn(forbidden, args)

    def test_example_target_is_rejected_before_creating_a_packet(self):
        self.target["classification"] = "synthetic_example"
        with self.assertRaises(Blocked): self.capture()
        self.assertFalse(self.bundle.exists())
        self.assertEqual(self.calls, [])

    def test_non_reference_environment_is_rejected(self):
        self.target["environment_name"] = "prod"
        with self.assertRaises(Blocked): self.capture()
        self.assertFalse(self.bundle.exists())

    def test_target_and_application_parameter_changes_stop_before_any_preview(self):
        for key, value in (("enableApplication", True), ("ownerReference", "another-owner")):
            with self.subTest(key=key), TemporaryDirectory(dir=self.directory) as folder:
                self.bundle = Path(folder) / "packet"
                document = decode(self.parameters_raw)
                document["parameters"][key] = {"value": value}
                with self.assertRaises(Blocked):
                    capture_packet(json_bytes(self.target), json_bytes(document), self.bundle, Path("unused"),
                        context=lambda: (self.revision, self.inputs), compile_template=self.compile,
                        transport_factory=self.transport)
        self.assertEqual(self.calls, [])

    def test_failed_metadata_stops_before_preview(self):
        self.responses["account"]["tenantId"] = "44444444-4444-4444-8444-444444444444"
        with self.assertRaisesRegex(Blocked, "^metadata_preflight_blocked$"): self.capture()
        self.assertEqual(self.calls, [])
        self.assertFalse((self.bundle / "capture.json").exists())

    def test_old_or_malformed_cli_version_has_no_silent_downgrade(self):
        for version in ("2.75.0", "unknown"):
            self.responses["cli_version"] = version
            with self.subTest(version=version), TemporaryDirectory(dir=self.directory) as folder:
                self.bundle = Path(folder) / "packet"
                with self.assertRaises(Blocked): self.capture()
        self.assertEqual(self.calls, [])

    def test_source_change_before_preview_stops_the_operation(self):
        call = 0
        def context():
            nonlocal call
            call += 1
            return (self.revision if call < 3 else "c"*40, deepcopy(self.inputs))
        with self.assertRaisesRegex(Blocked, "^source_changed_during_capture$"):
            self.capture(context=context)
        self.assertEqual(self.calls, [])

    def test_post_preview_source_change_cannot_produce_a_completed_capture(self):
        parent = self.transport
        test = self
        class Changed(parent):
            def what_if(self, target, bundle, revision):
                result = super().what_if(target, bundle, revision)
                test.revision = "c"*40
                return result
        with self.assertRaisesRegex(Blocked, "^source_changed_during_capture$"):
            self.capture(transport_factory=Changed)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse((self.bundle / "capture.json").exists())

    def test_post_preview_account_change_blocks_the_capture(self):
        parent = self.transport
        test = self
        class Changed(parent):
            def what_if(self, target, bundle, revision):
                result = super().what_if(target, bundle, revision)
                test.responses["account"]["id"] = "44444444-4444-4444-8444-444444444444"
                return result
        with self.assertRaisesRegex(Blocked, "^capture_account_mismatch$"):
            self.capture(transport_factory=Changed)
        self.assertFalse((self.bundle / "capture.json").exists())

    def test_modified_packet_inputs_cannot_be_stamped_after_preview(self):
        parent = self.transport
        class Changed(parent):
            def what_if(self, target, bundle, revision):
                result = super().what_if(target, bundle, revision)
                (bundle / "parameters.json").write_text("{}", encoding="utf-8")
                return result
        with self.assertRaisesRegex(Blocked, "^packet_inputs_changed_during_capture$"):
            self.capture(transport_factory=Changed)
        self.assertFalse((self.bundle / "capture.json").exists())

    def test_inputs_changed_during_metadata_are_rejected_before_preview(self):
        parent = self.transport
        test = self
        class Changed(parent):
            def __init__(self, target):
                super().__init__(target)
                original = self.metadata.read
                def read(label):
                    result = original(label)
                    if label == "account":
                        (test.bundle / "parameters.json").write_text("{}", encoding="utf-8")
                    return result
                self.metadata.read = read
        with self.assertRaisesRegex(Blocked, "^packet_inputs_changed_during_capture$"):
            self.capture(transport_factory=Changed)
        self.assertEqual(self.calls, [])

    def test_malformed_or_oversize_results_cannot_be_stamped_as_capture_packets(self):
        parent = self.transport
        for raw in (b'{"value":NaN}', b'{"value":1,"value":2}', b"x"*(2*1024*1024+1)):
            class Changed(parent):
                def what_if(self, target, bundle, revision):
                    return raw
            with self.subTest(bytes=len(raw)), TemporaryDirectory(dir=self.directory) as folder:
                self.bundle = Path(folder) / "packet"
                with self.assertRaises(Blocked): self.capture(transport_factory=Changed)
                self.assertFalse((self.bundle / "capture.json").exists())

    def test_diagnostics_and_destructive_changes_are_retained_privately_but_block_scope(self):
        self.result["properties"]["diagnostics"] = [{"message": "PRIVATE-DIAGNOSTIC-SENTINEL"}]
        self.result["properties"]["changes"][0]["changeType"] = "Delete"
        result = self.capture()
        self.assertTrue(result["packet_written"])
        self.assertFalse(result["scope_conditions_met"])
        self.assertNotIn("PRIVATE-DIAGNOSTIC-SENTINEL", json.dumps(result))
        self.assertIn("PRIVATE-DIAGNOSTIC-SENTINEL", (self.bundle / "what-if.json").read_text())

    def test_existing_output_packet_is_never_replaced(self):
        self.capture()
        original = (self.bundle / "what-if.json").read_bytes()
        with self.assertRaisesRegex(Blocked, "^new_private_bundle_required$"): self.capture()
        self.assertEqual((self.bundle / "what-if.json").read_bytes(), original)

    def test_paths_outside_ignored_storage_are_rejected(self):
        with TemporaryDirectory() as folder:
            self.bundle = Path(folder) / "packet"
            with self.assertRaises(Blocked): self.capture()
            self.assertFalse(self.bundle.exists())

    def test_unknown_compiler_bytes_are_not_executed(self):
        compiler = self.directory / "not-a-compiler"
        compiler.write_bytes(b"unrecognized compiler bytes")
        with self.assertRaisesRegex(Blocked, "^pinned_linux_compiler_required$"):
            compile_artifact(compiler, self.directory / "main.json")

    @unittest.skipUnless(os.name == "posix", "Actual POSIX preview process")
    def test_actual_controlled_cli_records_only_fixed_metadata_and_preview_vectors(self):
        data = self.directory / "controlled.json"
        data.write_bytes(json_bytes(self.responses))
        plan = json.dumps(what_if_arguments(self.target, self.bundle, self.revision))
        mapping = {json.dumps(args): label for label, args in request_plan(self.target).items()}
        log = self.directory / "commands.jsonl"
        script = "#!"+sys.executable+"\nimport json,sys\nfrom pathlib import Path\n"
        script += "mapping="+repr(mapping)+"\nargs=json.dumps(sys.argv[1:])\n"
        script += "with open("+repr(str(log))+",'a') as out: out.write(args+'\\n')\n"
        script += "if args in mapping: print(json.dumps(json.loads(Path("+repr(str(data))+").read_text())[mapping[args]]))\n"
        script += "elif args=="+repr(plan)+": sys.stdout.buffer.write("+repr(json_bytes(self.result))+")\n"
        script += "else: raise SystemExit(9)\n"
        executable = self.directory / "controlled-cli"
        executable.write_text(script, encoding="utf-8")
        executable.chmod(0o700)
        result = self.capture(transport_factory=lambda target: CaptureTransport(target,
            executable=str(executable), mode="controlled_cli_shim"))
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        expected = [*request_plan(self.target).values(), request_plan(self.target)["cli_version"],
                    request_plan(self.target)["account"], what_if_arguments(self.target, self.bundle, self.revision),
                    request_plan(self.target)["account"]]
        self.assertEqual(calls, expected)
        self.assertTrue(result["scope_conditions_met"])
        self.assertFalse(result["live_mode_cli_process_completed"])
        self.assertEqual(stat.S_IMODE(self.bundle.stat().st_mode), 0o700)
        self.assertTrue(all(stat.S_IMODE(p.stat().st_mode) == 0o600 for p in self.bundle.iterdir()))

    @unittest.skipUnless(os.name == "posix" and os.environ.get("NAWA_CAPTURE_COMPILER"), "Pinned Linux compiler required")
    def test_actual_pinned_compiler_produces_the_reviewed_capture_artifact(self):
        raw, compiler_hash = compile_artifact(Path(os.environ["NAWA_CAPTURE_COMPILER"]).resolve(), self.directory / "actual.json")
        validate_artifacts(self.target, raw, self.parameters_raw)
        self.assertEqual(len(compiler_hash), 64)


if __name__ == "__main__":
    unittest.main()
