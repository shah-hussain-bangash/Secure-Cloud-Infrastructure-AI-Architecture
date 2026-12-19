"""Local functional acceptance using temporary keys, signed test identities and generated data."""
from datetime import datetime, timedelta, timezone
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient

from securecloud.access import AccessSettings
from securecloud.app import create_app
from securecloud.persistence import Database

HEADER='participant_code,task_id,scenario_version,condition,order_in_pair,outcome,active_seconds,answer_correct,rework_count\n'
CSV=HEADER+'FICT1234,T1,SC-EVAL-V1,reference,1,completed,40,yes,0\nFICT1234,T1,SC-EVAL-V1,portal,2,completed,20,yes,0\n'


class LocalImplementation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings('bearer',public,'urn:securecloud:local-test','securecloud-local-api')

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'local.sqlite'
        self.client=TestClient(create_app(self.path,access_settings=self.settings));self.addCleanup(self.client.close)

    def headers(self,subject='analyst-a',roles=None,**overrides):
        now=datetime.now(timezone.utc)
        claims={'sub':subject,'roles':roles if roles is not None else ['analyst'],'iat':now,'exp':now+timedelta(minutes=5),'iss':self.settings.issuer,'aud':self.settings.audience}
        claims.update(overrides)
        return {'Authorization':'Bearer '+jwt.encode(claims,self.key,algorithm='RS256')}

    def case(self,headers=None):
        result=self.client.post('/api/cases',headers=headers or self.headers(),json={'event_id':'EVT-DEMO-02','note':'Generated local test case'})
        self.assertEqual(result.status_code,201)
        return result.json()['id']

    def test_api_requires_token_and_health_remains_public(self):
        self.assertEqual(self.client.get('/api/inventory').status_code,401)
        self.assertEqual(self.client.get('/api/health').status_code,200)
        self.assertEqual(self.client.get('/api/auth/config').json()['mode'],'bearer')
        self.assertEqual(self.client.get('/api/implementation-status').status_code,401)

    def test_viewer_can_read_but_cannot_write(self):
        headers=self.headers(roles=['viewer'])
        self.assertEqual(self.client.get('/api/inventory',headers=headers).status_code,200)
        self.assertEqual(self.client.post('/api/cases',headers=headers,json={'event_id':'EVT-DEMO-02','note':'Generated'}).status_code,403)
        self.assertEqual(self.client.post('/api/evaluation-analysis',headers=headers,json={'csv_text':CSV}).status_code,403)

    def test_session_reports_roles_without_subject(self):
        result=self.client.get('/api/auth/me',headers=self.headers()).json()
        self.assertTrue(result['authenticated']);self.assertEqual(result['roles'],['analyst']);self.assertNotIn('sub',result)

    def test_expired_and_wrong_audience_not_accepted(self):
        for headers in [self.headers(exp=datetime.now(timezone.utc)-timedelta(seconds=2)),self.headers(aud='different-api')]:
            with self.subTest(case=headers['Authorization'][:7]):
                result=self.client.get('/api/inventory',headers=headers)
                self.assertEqual(result.status_code,401);self.assertNotIn('eyJ',result.text)

    def test_missing_roles_and_malformed_token_not_accepted(self):
        for headers in [self.headers(roles=[]),{'Authorization':'Bearer local-invalid-test'}]:
            self.assertEqual(self.client.get('/api/inventory',headers=headers).status_code,401)

    def test_separate_reviewer_decision_and_actor_record(self):
        case=self.case()
        result=self.client.post(f'/api/cases/{case}/demo-review',headers=self.headers('reviewer-b',['reviewer']),json={'decision':'approved','rationale':'Reviewed generated evidence'})
        self.assertEqual(result.status_code,200)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT subject FROM demo_review_actor').fetchone()[0],'reviewer-b')
            self.assertEqual(db.execute('SELECT subject FROM demo_case_actor').fetchone()[0],'analyst-a')

    def test_same_subject_cannot_review_even_with_both_roles(self):
        headers=self.headers(roles=['analyst','reviewer']);case=self.case(headers)
        result=self.client.post(f'/api/cases/{case}/demo-review',headers=headers,json={'decision':'approved','rationale':'Generated'})
        self.assertEqual(result.status_code,403)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT state FROM demo_case').fetchone()[0],'IN_REVIEW')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM demo_review_actor').fetchone()[0],0)

    def test_admin_has_no_implicit_review_authority(self):
        case=self.case()
        self.assertEqual(self.client.post(f'/api/cases/{case}/demo-review',headers=self.headers('admin-c',['admin']),json={'decision':'approved','rationale':'Generated'}).status_code,403)

    def test_only_author_creates_draft(self):
        case=self.case()
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts',headers=self.headers('analyst-b')).status_code,403)
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts',headers=self.headers()).status_code,201)

    def test_separate_latest_draft_review_and_history(self):
        headers=self.headers(roles=['analyst','reviewer']);case=self.case(headers)
        for _ in range(2):
            self.assertEqual(self.client.post(f'/api/cases/{case}/drafts',headers=headers).status_code,201)
        body={'decision':'accepted_demo','rationale':'Generated evidence matches'}
        reviewer=self.headers('reviewer-b',['reviewer'])
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts/1/review',headers=reviewer,json=body).status_code,409)
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts/2/review',headers=headers,json=body).status_code,403)
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts/2/review',headers=reviewer,json=body).status_code,200)
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts/2/review',headers=reviewer,json=body).status_code,409)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM demo_draft_actor').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT revision,subject FROM demo_review_actor').fetchone(),(2,'reviewer-b'))

    def test_actor_state_survives_restart(self):
        case=self.case()
        with TestClient(create_app(self.path,access_settings=self.settings)) as reopened:
            result=reopened.post(f'/api/cases/{case}/demo-review',headers=self.headers('reviewer-b',['reviewer']),json={'decision':'returned','rationale':'Generated review'})
            self.assertEqual(result.status_code,200)

    def test_legacy_case_does_not_gain_invented_authorship(self):
        with TestClient(create_app(self.path,access_settings=AccessSettings())) as demo:
            case=demo.post('/api/cases',json={'event_id':'EVT-DEMO-02','note':'Legacy generated'}).json()['id']
        result=self.client.post(f'/api/cases/{case}/demo-review',headers=self.headers('reviewer-b',['reviewer']),json={'decision':'approved','rationale':'Generated'})
        self.assertEqual(result.status_code,409)

    def test_csv_aggregate_excludes_codes_and_is_not_stored(self):
        result=self.client.post('/api/evaluation-analysis',headers=self.headers(),json={'csv_text':CSV,'planned_participants':3})
        self.assertEqual(result.status_code,200)
        report=result.json();self.assertEqual(report['paired_time']['median_reference_minus_portal_seconds'],20)
        self.assertIsNone(report['coverage']['consenting_participant_count'])
        self.assertNotIn('FICT1234',result.text)
        self.assertNotIn(b'FICT1234',self.path.read_bytes())
        self.assertEqual(result.headers['cache-control'],'no-store')

    def test_invalid_csv_and_oversize_errors_do_not_echo_rows(self):
        for text in ['FICT1234,not-the-template', 'FICT1234'*9000]:
            result=self.client.post('/api/evaluation-analysis',headers=self.headers(),json={'csv_text':text})
            self.assertEqual(result.status_code,422);self.assertNotIn('FICT1234',result.text)

    def test_runtime_status_keeps_providers_disconnected(self):
        report=self.client.get('/api/implementation-status',headers=self.headers()).json()
        self.assertFalse(report['external_connections_allowed']);self.assertFalse(report['model_connected']);self.assertFalse(report['cloud_connected'])
        self.assertEqual(report['database'],'sqlite');self.assertEqual(len(report['capabilities']),8)

    def test_environment_comparison_is_read_only_and_not_a_test_claim(self):
        before=self.path.read_bytes()
        response=self.client.get('/api/implementation-status',headers=self.headers(roles=['viewer']))
        self.assertEqual(response.status_code,200)
        report=response.json()['environment']
        self.assertTrue(report['available'])
        self.assertEqual(report['python']['expected_minor'],'3.12')
        self.assertEqual({p['name'] for p in report['packages']},{'fastapi','uvicorn','pydantic','httpx','PyJWT'})
        self.assertFalse(report['tests_executed']);self.assertFalse(report['hosted_ci_verified'])
        self.assertNotIn('unsupported_requirement_lines',report)
        self.assertEqual(before,self.path.read_bytes())
        self.assertEqual(response.headers['cache-control'],'no-store')

    def test_environment_read_failure_is_redacted_and_not_a_match(self):
        with patch('securecloud.implementation.audit_environment',side_effect=OSError('private-local-path-and-configuration')):
            response=self.client.get('/api/implementation-status',headers=self.headers())
        self.assertEqual(response.status_code,200)
        report=response.json()['environment']
        self.assertFalse(report['available']);self.assertFalse(report['reference_environment_matches'])
        self.assertFalse(report['tests_executed'])
        self.assertNotIn('private-local-path',response.text)

    def test_environment_unsupported_source_is_not_returned(self):
        sample={'python':{'expected_minor':'3.12','actual':'3.12.9','matches':True},'packages':[],
                'unsupported_requirement_lines':['private-unsupported-source'],
                'reference_environment_matches':False,'scope':'Direct version metadata only.'}
        with patch('securecloud.implementation.audit_environment',return_value=sample):
            response=self.client.get('/api/implementation-status',headers=self.headers())
        self.assertEqual(response.json()['environment']['unsupported_requirement_count'],1)
        self.assertNotIn('private-unsupported-source',response.text)

    def test_postgres_disabled_before_any_connection(self):
        with self.assertRaisesRegex(ValueError,'connection disabled'):
            Database(self.path,'postgresql://fictional.invalid/example')

    def test_database_transaction_rolls_back(self):
        database=Database(self.path)
        with self.assertRaises(RuntimeError):
            with database.connect() as db:
                db.execute('CREATE TABLE IF NOT EXISTS rollback_test(value TEXT)')
                db.execute('INSERT INTO rollback_test VALUES (?)',('generated',))
                raise RuntimeError('Local rollback check')
        with database.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM rollback_test').fetchone()[0],0)

    def test_bearer_configuration_never_silently_falls_back(self):
        with self.assertRaises(ValueError):AccessSettings('bearer')
        with self.assertRaises(ValueError):AccessSettings('typo')
        with self.assertRaises(ValueError):Database(self.path,'sqlite://unsupported')

if __name__=='__main__':unittest.main()
