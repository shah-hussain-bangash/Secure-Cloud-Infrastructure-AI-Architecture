"""Offline compiled-template intake regressions. No Azure calls or approval."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.nawa_plan_intake import ROOT, MAX_BYTES, Blocked, checkout_context, decode, digest, fingerprint, fixture, review, source_inputs


class PlanIntakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = os.environ.get("NAWA_PLAN_COMPILED_DIRECTORY")
        if not directory:
            raise unittest.SkipTest("Set NAWA_PLAN_COMPILED_DIRECTORY to fresh compiled review artifacts")
        cls.directory = Path(directory).resolve()
        cls.template = (cls.directory / "main.json").read_bytes()
        cls.parameters = (cls.directory / "dev.parameters.json").read_bytes()
        cls.now = datetime(2026, 12, 23, 10, tzinfo=timezone.utc)
        cls.inputs = source_inputs()

    def packet(self):
        target, capture, result = fixture(self.template, self.parameters, "a" * 40, self.inputs, self.now)
        return [target, self.template, self.parameters, capture, result, "a" * 40, deepcopy(self.inputs)]

    def run_review(self, packet=None, mode="synthetic_fixture"):
        return review(*(packet or self.packet()), mode=mode, now=self.now)

    def mutate_result(self, transform):
        packet = self.packet()
        obj = decode(packet[4])
        transform(obj)
        packet[4] = json.dumps(obj).encode()
        packet[3]["what_if_sha256"] = digest(packet[4])
        return packet

    def assert_blocked(self, packet):
        record = self.run_review(packet)
        self.assertFalse(record["scope_conditions_met"])
        self.assertFalse(record["ready_to_deploy"])
        return record

    def test_consistent_six_creates_match_scope_without_granting_approval(self):
        record = self.run_review()
        self.assertTrue(record["scope_conditions_met"], record["blockers"])
        self.assertEqual(sum(record["change_counts"].values()), 6)
        self.assertTrue(all(record["checks"].values()))
        for field in ("provider_origin_authenticated", "complete_provider_coverage_verified", "iam_properties_reviewed",
                      "cloud_mutation_performed", "provider_what_if_invoked", "what_if_review_approved",
                      "deployment_authorized", "ready_to_deploy"):
            self.assertIs(record[field], False)

    def test_cli_flattened_shape_is_supported(self):
        packet = self.packet()
        result = decode(packet[4])
        packet[4] = json.dumps({"status": "Succeeded", **result["properties"]}).encode()
        packet[3]["what_if_sha256"] = digest(packet[4])
        self.assertTrue(self.run_review(packet)["scope_conditions_met"])

    def test_changes_to_any_bound_artifact_are_rejected(self):
        for index in (1, 2, 4):
            packet = self.packet()
            packet[index] += b" "
            with self.subTest(index=index):
                self.assert_blocked(packet)
        for field, value in (("source_revision", "b" * 40), ("target_fingerprint", "0" * 64),
                             ("source_inputs_sha256", {})):
            packet = self.packet()
            packet[3][field] = value
            with self.subTest(field=field):
                self.assert_blocked(packet)

    def test_stale_future_and_naive_capture_times_are_rejected(self):
        for recorded in (self.now-timedelta(hours=2), self.now+timedelta(minutes=1), self.now.replace(tzinfo=None)):
            packet = self.packet()
            packet[3]["recorded_utc"] = recorded.isoformat()
            self.assert_blocked(packet)

    def test_complete_mode_filters_and_unexpected_approval_fields_are_rejected(self):
        for field, value in (("deployment_mode", "Complete"), ("excluded_change_types", ["Ignore"]),
                             ("result_format", "FullResourcePayloads"), ("deployment_authorized", True),
                             ("format_version", True)):
            packet = self.packet()
            packet[3][field] = value
            with self.subTest(field=field):
                self.assert_blocked(packet)

    def test_only_the_bootstrap_stage_is_accepted(self):
        packet = self.packet()
        params = decode(packet[2])
        params["parameters"]["enableApplication"] = {"value": True}
        packet[2] = json.dumps(params).encode()
        packet[3]["parameters_sha256"] = digest(packet[2])
        record = self.assert_blocked(packet)
        self.assertEqual(record["blockers"][0], "bootstrap_only")

    def test_parameter_target_mismatch_blocks_even_after_rehashing(self):
        packet = self.packet()
        params = decode(packet[2])
        params["parameters"]["workloadName"]["value"] = "another-fixture"
        packet[2] = json.dumps(params).encode()
        packet[3]["parameters_sha256"] = digest(packet[2])
        self.assertEqual(self.assert_blocked(packet)["blockers"][0], "target_matches_parameters")

    def test_omitted_duplicate_and_additional_resource_changes_are_rejected(self):
        mutations = [lambda obj: obj["properties"]["changes"].pop(),
                     lambda obj: obj["properties"]["changes"].append(deepcopy(obj["properties"]["changes"][0])),
                     lambda obj: obj["properties"]["changes"].append({"resourceId": "/subscriptions/other", "changeType": "Create"})]
        for mutation in mutations:
            self.assert_blocked(self.mutate_result(mutation))

    def test_modification_deletion_and_uncertain_resource_changes_are_rejected(self):
        for kind in ("Delete", "Modify", "Deploy", "Ignore", "Unsupported", "NoChange", "NoEffect"):
            packet = self.mutate_result(lambda obj: obj["properties"]["changes"][0].update(changeType=kind))
            with self.subTest(kind=kind):
                self.assertEqual(self.assert_blocked(packet)["blockers"][0], "non_create_or_unresolved_change")

    def test_incomplete_provider_responses_and_diagnostics_are_rejected_without_echo(self):
        sentinel = "SYNTHETIC-PRIVATE-SENTINEL"
        for field, value in (("diagnostics", [{"message": sentinel}]), ("potentialChanges", [{}]), ("nextLink", sentinel)):
            packet = self.mutate_result(lambda obj: obj["properties"].update({field: value}))
            record = self.assert_blocked(packet)
            self.assertNotIn(sentinel, json.dumps(record))
        for status in ("Failed", "Running", "Accepted"):
            self.assert_blocked(self.mutate_result(lambda obj: obj.update(status=status)))

    def test_property_payloads_and_provider_errors_are_not_echoed(self):
        sentinel = "SYNTHETIC-SECRET-DO-NOT-ECHO"
        for mutation in (lambda obj: obj["properties"]["changes"][0].update(after={"secret": sentinel}),
                         lambda obj: obj.update(error={"message": sentinel})):
            record = self.assert_blocked(self.mutate_result(mutation))
            self.assertNotIn(sentinel, json.dumps(record))

    def test_scopes_and_resource_identifiers_are_strict(self):
        for suffix in ("?query", "%2fother", "/../other", chr(92) + "other", " [unresolved]"):
            packet = self.mutate_result(lambda obj: obj["properties"]["changes"][0].update(
                resourceId=obj["properties"]["changes"][0]["resourceId"] + suffix))
            self.assert_blocked(packet)
        packet = self.mutate_result(lambda obj: obj["properties"]["changes"][2].update(
            resourceId=obj["properties"]["changes"][2]["resourceId"].replace("/secrets/", "/different/")))
        self.assert_blocked(packet)

    def test_duplicate_scope_bucket_and_unknown_envelope_fields_are_rejected(self):
        def duplicate_bucket(obj):
            obj["properties"]["changes"][3]["resourceId"] = (
                obj["properties"]["changes"][2]["resourceId"][:-1] + "9")
        self.assert_blocked(self.mutate_result(duplicate_bucket))
        self.assert_blocked(self.mutate_result(lambda obj: obj.update(unrecognized="value")))

    def test_compiled_template_is_inspected_before_acceptance(self):
        packet = self.packet()
        template = decode(packet[1])
        added = {"type": "Microsoft.Storage/storageAccounts", "name": "unrelated"}
        if isinstance(template["resources"], list): template["resources"].append(added)
        else: template["resources"]["unrelated"] = added
        packet[1] = json.dumps(template).encode()
        packet[3]["template_sha256"] = digest(packet[1])
        self.assert_blocked(packet)

    def test_json_bounds_duplicates_and_nonfinite_constants_are_rejected(self):
        for raw in (b"x"*(MAX_BYTES+1), b'{"status":"Succeeded","status":"Failed"}', b'{"value":NaN}', b"[]"):
            with self.subTest(raw_length=len(raw)), self.assertRaises(Blocked):
                decode(raw)

    def test_dirty_checkout_cannot_be_bound_to_a_clean_commit(self):
        with patch("scripts.nawa_plan_intake.subprocess.check_output", side_effect=["a"*40, " M infra/changed"]):
            with self.assertRaisesRegex(Blocked, "clean_source_required"):
                checkout_context()

    def test_synthetic_target_cannot_be_claimed_as_private_import(self):
        record = self.run_review(mode="private_import")
        self.assertFalse(record["scope_conditions_met"])
        self.assertFalse(record["deployment_authorized"])

    def test_cli_can_only_match_scope_and_never_become_deployable(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "review.json"
            result = subprocess.run([sys.executable, "-B", "-m", "scripts.nawa_plan_intake",
                "--fixture-compiled", str(self.directory), "--output", str(output), "--require-deployable"],
                cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 2, result.stderr)
            record = json.loads(output.read_text())
            self.assertTrue(record["scope_conditions_met"], record["blockers"])
            self.assertFalse(record["ready_to_deploy"])
            original = output.read_bytes()
            repeated = subprocess.run([sys.executable, "-B", "-m", "scripts.nawa_plan_intake",
                "--fixture-compiled", str(self.directory), "--output", str(output)],
                cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(repeated.returncode, 2)
            self.assertEqual(output.read_bytes(), original)


    def test_private_format_import_still_cannot_authenticate_or_authorize_a_capture(self):
        packet = self.packet()
        packet[0]["classification"] = "private_live_target"
        packet[0]["owner_reference"] = "independent-synthetic-review"
        params = decode(packet[2])
        params["parameters"]["ownerReference"]["value"] = packet[0]["owner_reference"]
        packet[2] = json.dumps(params).encode()
        packet[3].update(classification="private_capture", parameters_sha256=digest(packet[2]),
                         target_fingerprint=fingerprint(packet[0]))
        revision, inputs = checkout_context()
        packet[3].update(source_revision=revision, source_inputs_sha256=inputs,
                         recorded_utc=datetime.now(timezone.utc).isoformat())
        with TemporaryDirectory(prefix="synthetic-plan-private-path-", dir=ROOT / ".local") as directory:
            folder = Path(directory)
            for name, raw in (("main.json", packet[1]), ("parameters.json", packet[2]), ("what-if.json", packet[4]),
                              ("target.json", json.dumps(packet[0]).encode()), ("capture.json", json.dumps(packet[3]).encode())):
                (folder / name).write_bytes(raw)
            result = subprocess.run([sys.executable, "-B", "-m", "scripts.nawa_plan_intake",
                "--private-bundle", str(folder), "--output", str(folder / "report.json"), "--require-deployable"],
                cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 2, result.stderr)
            record = json.loads((folder / "report.json").read_text())
            self.assertTrue(record["scope_conditions_met"], record["blockers"])
            self.assertEqual(record["observation_mode"], "private_import")
            self.assertFalse(record["provider_origin_authenticated"])
            self.assertFalse(record["deployment_authorized"])
            self.assertNotIn(packet[0]["subscription_id"], json.dumps(record))

    def test_published_fixture_and_compilation_receipts_preserve_pending_gates(self):
        record = json.loads((ROOT / "evidence/nawa-plan-intake-fixture-20261223.json").read_text())
        compilation = json.loads((ROOT / "evidence/nawa-plan-intake-compilation-20261223.json").read_text())
        contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        self.assertTrue(record["scope_conditions_met"] and all(record["checks"].values()))
        self.assertEqual(record["observation_mode"], "synthetic_fixture")
        self.assertEqual(sum(record["change_counts"].values()), 6)
        self.assertEqual(record["source_revision"], compilation["source_revision"])
        self.assertEqual(record["nawa_source_revision"], contract["source"]["revision"])
        self.assertEqual(record["nawa_source_revision"], compilation["nawa_source_revision"])
        self.assertTrue(all(compilation["checks"].values()))
        for field in ("provider_origin_authenticated", "complete_provider_coverage_verified", "iam_properties_reviewed",
                      "cloud_mutation_performed", "provider_what_if_invoked", "what_if_review_approved",
                      "deployment_authorized", "ready_to_deploy"):
            self.assertIs(record[field], False)
        for field in ("azure_sign_in_performed", "provider_validate_performed", "what_if_performed",
                      "resources_deployed", "migration_executed", "ready_to_deploy"):
            self.assertIs(compilation[field], False)

    def test_an_arbitrary_uuid_at_an_allowed_role_scope_is_rejected(self):
        def change(obj):
            row = obj["properties"]["changes"][2]
            row["resourceId"] = row["resourceId"].rsplit("/", 1)[0] + "/00000000-0000-4000-8000-000000000002"
        self.assertEqual(self.assert_blocked(self.mutate_result(change))["blockers"][0], "unexpected_resource_scope")

    def test_exact_role_names_are_checked_without_publishing_ids_or_approval(self):
        record = self.run_review()
        self.assertTrue(record["checks"]["compiled_role_identity_contract"])
        self.assertTrue(record["checks"]["exact_role_assignment_names"])
        self.assertNotIn(self.packet()[0]["resource_group"], json.dumps(record))
        self.assertFalse(record["iam_properties_reviewed"])
        self.assertFalse(record["provider_origin_authenticated"])
        self.assertFalse(record["deployment_authorized"])

    def role_template_mutation(self, change):
        packet = self.packet()
        template = decode(packet[1])
        modules = template["resources"]
        for module in modules.values() if isinstance(modules, dict) else modules:
            if "runtimeIdentityName" in module.get("properties", {}).get("parameters", {}):
                change(module)
                break
        else:
            self.fail("Missing compiled access module")
        packet[1] = json.dumps(template).encode()
        packet[3]["template_sha256"] = digest(packet[1])
        return packet

    @staticmethod
    def compiled_role(module):
        rows = module["properties"]["template"]["resources"]
        return next(r for r in (rows.values() if isinstance(rows, dict) else rows)
                    if r["type"] == "Microsoft.Authorization/roleAssignments")

    def test_compiled_role_name_replacement_is_rejected_after_rehashing(self):
        packet = self.role_template_mutation(lambda m: self.compiled_role(m).update(
            name="00000000-0000-4000-8000-000000000002"))
        self.assertEqual(self.assert_blocked(packet)["blockers"][0], "compiled_role_identity_contract_mismatch")

    def test_substituted_guid_input_is_rejected(self):
        def change(m):
            row = self.compiled_role(m)
            row["name"] = row["name"].replace("variables('secretsUserRole')", "parameters('runtimeIdentityName')")
        self.assert_blocked(self.role_template_mutation(change))

    def test_access_module_forwarding_must_match_the_reviewed_parameters(self):
        for key in ("workloadName", "runtimeIdentityName", "registryName", "keyVaultName",
                    "runtimeDatabaseSecretName", "migrationDatabaseSecretName", "oidcSecretName"):
            def change(m):
                m["properties"]["parameters"][key] = {"value": "[parameters('ownerReference')]"}
            with self.subTest(key=key):
                self.assertEqual(self.assert_blocked(self.role_template_mutation(change))["blockers"][0],
                                 "compiled_role_identity_contract_mismatch")

    def test_whitespace_in_a_quoted_parameter_name_is_not_normalized_away(self):
        def change(m):
            forwarded = m["properties"]["parameters"]["runtimeIdentityName"]
            forwarded["value"] = "[parameters('runtime IdentityName')]"
        self.assert_blocked(self.role_template_mutation(change))

    def test_access_module_cannot_redirect_or_condition_the_role_contract(self):
        for key, value in (("condition", False), ("resourceGroup", "elsewhere"), ("subscriptionId", "elsewhere")):
            with self.subTest(key=key):
                self.assert_blocked(self.role_template_mutation(lambda m: m.update({key: value})))

    def test_compiled_role_variables_cannot_substitute_a_different_role(self):
        def change(m):
            variables = m["properties"]["template"]["variables"]
            variables["secretsUserRole"] = variables["acrPullRole"]
        self.assert_blocked(self.role_template_mutation(change))

    def test_role_principal_reference_must_retain_the_selected_identity(self):
        def change(m):
            row = self.compiled_role(m)
            row["properties"]["principalId"] = row["properties"]["principalId"].replace(
                "runtimeIdentityName", "registryName")
        self.assert_blocked(self.role_template_mutation(change))

    def test_conditional_or_copied_role_cannot_match_an_unconditional_bootstrap(self):
        for key, value in (("condition", False), ("copy", {"count": 2, "name": "extra"})):
            with self.subTest(key=key):
                self.assert_blocked(self.role_template_mutation(lambda m: self.compiled_role(m).update({key: value})))

    def test_migration_identity_name_must_match_the_name_used_for_role_derivation(self):
        def change(m):
            rows = m["properties"]["template"]["resources"]
            identity = next(r for r in (rows.values() if isinstance(rows, dict) else rows)
                            if r["type"] == "Microsoft.ManagedIdentity/userAssignedIdentities")
            identity["name"] = "another-identity"
        self.assert_blocked(self.role_template_mutation(change))

    def test_role_name_input_case_is_preserved_before_derivation(self):
        # ARM IDs are compared without case; guid inputs retain their exact case.
        # Changing a seed's case must not reuse an earlier differently named grant.
        packet = self.packet()
        document = decode(packet[2])
        document["parameters"]["runtimeDatabaseSecretName"] = {"value": "NAWA-database-runtime"}
        packet[2] = json.dumps(document).encode()
        packet[3]["parameters_sha256"] = digest(packet[2])
        self.assert_blocked(packet)

    def test_private_import_rejects_paths_outside_ignored_local_storage(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"
            result = subprocess.run([sys.executable, "-B", "-m", "scripts.nawa_plan_intake",
                "--private-bundle", directory, "--output", str(output)],
                cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
