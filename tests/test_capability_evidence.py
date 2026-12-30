"""Recorded evidence boundaries; never contact GitHub or execute captured workflows."""
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError
from securecloud.app import create_app
from securecloud.capability_evidence import Registry, load_capability_evidence, REGISTRY

ROOT = Path(__file__).resolve().parents[1]


class CapabilityEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads((ROOT/REGISTRY).read_text())

    def invalid(self, change):
        raw=copy.deepcopy(self.raw);change(raw)
        with self.assertRaises(ValidationError):Registry.model_validate(raw)

    def test_record_is_revision_bound_and_not_a_live_or_release_claim(self):
        report=load_capability_evidence(ROOT)
        self.assertTrue(report['available']);self.assertEqual(len(report['capabilities']),10)
        self.assertFalse(report['cloud_accepted']);self.assertFalse(report['production_approved'])
        self.assertFalse(report['live_ci_query']);self.assertFalse(report['tests_executed'])
        self.assertEqual(report['registry_sha256'],hashlib.sha256((ROOT/REGISTRY).read_bytes()).hexdigest())
        states={row['status'] for row in report['capabilities']}
        self.assertEqual(states,{'implemented','simulated','blocked','pending'})

    def test_release_and_cloud_approval_cannot_be_promoted_by_record(self):
        for key in ['cloud_accepted','production_approved']:
            with self.subTest(key=key):self.invalid(lambda raw:raw.update({key:True}))
        self.invalid(lambda raw:raw.update(independent_review='approved'))
        self.invalid(lambda raw:raw['capabilities'][0].update(status='cloud_verified'))

    def test_duplicate_missing_and_unsupported_records_are_rejected(self):
        self.invalid(lambda raw:raw['capabilities'].append(copy.deepcopy(raw['capabilities'][0])))
        self.invalid(lambda raw:raw['capabilities'][0].update(evidence=[]))
        self.invalid(lambda raw:raw.update(ready_score=100))
        self.invalid(lambda raw:raw.update(recorded_on='2026-02-30'))

    def test_implemented_and_blocked_require_matching_recorded_results(self):
        def remove_passes(raw):
            for evidence in raw['capabilities'][0]['evidence']:evidence['result']='failed'
        self.invalid(remove_passes)
        self.invalid(lambda raw:next(r for r in raw['capabilities'] if r['status']=='blocked')['evidence'][0].update(result='passed'))

    def test_foreign_and_mutable_evidence_links_are_rejected(self):
        self.invalid(lambda raw:raw['capabilities'][0]['evidence'][0].update(url='https://example.com/actions/runs/1'))
        self.invalid(lambda raw:raw['capabilities'][0]['evidence'][0].update(revision='main'))
        row=next(i for i,r in enumerate(self.raw['capabilities']) if r['status']=='simulated')
        self.invalid(lambda raw:raw['capabilities'][row]['evidence'][0].update(url='javascript:alert(1)'))
        self.invalid(lambda raw:raw['capabilities'][row]['evidence'][0].update(url=raw['capabilities'][row]['evidence'][0]['url'].replace('/blob/'+raw['capabilities'][row]['evidence'][0]['revision']+'/', '/blob/main/')))

    def test_invalid_or_missing_file_returns_no_partial_rows(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'fixtures').mkdir()
            for content in [b'{}',b'not-json',b'x'*65537]:
                (root/REGISTRY).write_bytes(content);report=load_capability_evidence(root)
                self.assertFalse(report['available']);self.assertEqual(report['capabilities'],[])
                self.assertFalse(report['production_approved']);self.assertNotIn(tmp,json.dumps(report))
            (root/REGISTRY).unlink();self.assertFalse(load_capability_evidence(root)['available'])

    def test_status_api_keeps_runtime_and_recorded_evidence_separate(self):
        with TemporaryDirectory() as tmp,TestClient(create_app(Path(tmp)/'capabilities.sqlite')) as client:
            response=client.get('/api/implementation-status');self.assertEqual(response.status_code,200)
            report=response.json();self.assertEqual(report['database'],'sqlite')
            self.assertTrue(report['recorded_evidence']['available'])
            self.assertFalse(report['environment']['hosted_ci_verified'])
            ci=next(r for r in report['capabilities'] if r['id']=='ci')
            self.assertNotIn('billing',ci['detail']);self.assertIn('OS release gate failed',ci['detail'])

    def test_registry_failure_does_not_erase_runtime_information(self):
        with TemporaryDirectory() as tmp,TestClient(create_app(Path(tmp)/'unavailable.sqlite')) as client:
            with patch('securecloud.capability_evidence.Registry.model_validate_json',side_effect=ValueError('private path')):
                report=client.get('/api/implementation-status').json()
            self.assertEqual(report['database'],'sqlite');self.assertFalse(report['recorded_evidence']['available'])
            self.assertNotIn('private path',json.dumps(report))
