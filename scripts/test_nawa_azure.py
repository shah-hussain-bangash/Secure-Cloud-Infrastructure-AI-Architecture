"""Mutate compiled ARM and review parameters to exercise acceptance boundaries."""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

from scripts.verify_nawa_azure import inspect_template, parameter_checks, ROOT


def raw_resource(template, resource_type):
    resources = template.get("resources", [])
    for resource in resources.values() if isinstance(resources, dict) else resources:
        if resource["type"] == resource_type:
            return resource
        if resource["type"] == "Microsoft.Resources/deployments":
            try:
                return raw_resource(resource["properties"]["template"], resource_type)
            except LookupError:
                pass
    raise LookupError(resource_type)


def app(template):
    return raw_resource(template, "Microsoft.App/containerApps")


def job(template):
    return raw_resource(template, "Microsoft.App/jobs")


class NawaAzureBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = json.loads(Path(os.environ["NAWA_COMPILED_TEMPLATE"]).read_text())
        cls.contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        parameter_file = Path(os.environ["NAWA_COMPILED_PARAMETERS"])
        cls.parameters = {name: spec["defaultValue"] for name, spec in cls.template["parameters"].items() if "defaultValue" in spec}
        cls.parameters.update({name: spec["value"] for name, spec in json.loads(parameter_file.read_text())["parameters"].items()})

    def test_actual_compilation_and_parameters_satisfy_boundaries(self):
        self.assertTrue(all(inspect_template(self.template, self.contract).values()))
        self.assertTrue(all(parameter_checks(self.parameters).values()))

    def test_stale_source_output_is_rejected(self):
        contract = deepcopy(self.contract)
        contract["source"]["revision"] = "a" * 40
        with self.assertRaisesRegex(ValueError, "review_outputs_never_approve_deployment"):
            inspect_template(self.template, contract)

    def test_unsafe_compiled_mutations_are_rejected(self):
        def container(template, name):
            return next(c for c in app(template)["properties"]["template"]["containers"] if c["name"] == name)
        mutations = [
            lambda t: app(t)["properties"]["configuration"]["ingress"].update(external=True),
            lambda t: app(t)["properties"]["configuration"]["ingress"].update(allowInsecure=True),
            lambda t: app(t).update(condition=True),
            lambda t: app(t)["properties"]["configuration"]["secrets"][0].update(value="generated"),
            lambda t: app(t)["properties"]["template"]["scale"].update(minReplicas=0),
            lambda t: container(t, "worker")["probes"][0].update(failureThreshold=32),
            lambda t: container(t, "worker").update(command=["python", "-m", "uae_ai.worker"]),
            lambda t: next(e for e in container(t, "api")["env"] if e["name"] == "APP_ENV").update(value="local"),
            lambda t: container(t, "web").update(volumeMounts=[{"volumeName": "evidence", "mountPath": "/app/.data"}]),
            lambda t: job(t)["properties"]["configuration"].update(triggerType="Schedule"),
            lambda t: job(t)["properties"]["configuration"].update(replicaRetryLimit=1),
            lambda t: job(t)["properties"]["template"]["containers"][0]["env"].append(
                {"name": "OIDC_CLIENT_SECRET", "secretRef": "nawa-oidc-client-secret"}),
            lambda t: job(t).update(identity=deepcopy(app(t)["identity"])),
            lambda t: raw_resource(t, "Microsoft.Authorization/roleAssignments").update(scope="/subscriptions/generated"),
            lambda t: raw_resource(t, "Microsoft.Authorization/roleAssignments")["properties"].update(roleDefinitionId="unapproved-role"),
            lambda t: job(t)["properties"]["configuration"]["secrets"][0].update(
                keyVaultUrl="[parameters('runtimeDatabaseSecretName')]"),
        ]
        for index, mutation in enumerate(mutations):
            candidate = deepcopy(self.template)
            mutation(candidate)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                inspect_template(candidate, self.contract)

    def test_semantically_invalid_review_parameters_are_rejected(self):
        mutations = [
            lambda p: p.update(runtimeDatabaseSecretName=p["migrationDatabaseSecretName"].upper()),
            lambda p: p.update(runtimeIdentityName=p["workloadName"] + "-migration"),
            lambda p: p.update(webOrigin="http://nawa.example.invalid"),
            lambda p: p.update(webOrigin="https://nawa.example.invalid/unexpected"),
            lambda p: p.update(oidcIssuer="https://generated@issuer.example.invalid/tenant"),
            lambda p: p.update(apiImage="reviewonly.azurecr.io/nawa-api:" + "mutable" * 20),
            lambda p: p.update(enableApplication="false"),
            lambda p: p.update(runtimeDatabaseSecretVersion="z" * 32),
            lambda p: p.update(apiImage="otherregistry.azurecr.io/nawa-api@sha256:" + "a" * 64),
        ]
        for index, mutation in enumerate(mutations):
            candidate = deepcopy(self.parameters)
            mutation(candidate)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                parameter_checks(candidate)


if __name__ == "__main__":
    unittest.main()
