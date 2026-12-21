"""Projection accuracy, privacy, pagination and existing workspace access boundary."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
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
from securecloud.workflow_audit import workflow_audit


class WorkflowAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings('bearer',public,'urn:audit-local','audit-api','private-workspace-a')

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'audit.sqlite'
        self.client=TestClient(create_app(self.path,access_settings=self.settings));self.addCleanup(self.client.close)

    def headers(self,role='analyst',workspace='private-workspace-a'):
        now=datetime.now(timezone.utc)
        return {'Authorization':'Bearer '+jwt.encode({'sub':'PRIVATE-SUBJECT-'+role,'roles':[role],
            'iss':self.settings.issuer,'aud':self.settings.audience,'workspace_id':workspace,
            'iat':now,'exp':now+timedelta(minutes=5)},self.key,algorithm='RS256')}

    def populate(self,client=None,authenticated=True):
        client=client or self.client
        analyst=self.headers() if authenticated else {}
        reviewer=self.headers('reviewer') if authenticated else {}
        created=client.post('/api/cases',headers=analyst,json={'event_id':'EVT-DEMO-02','note':'PRIVATE-NOTE-MARKER'})
        self.assertEqual(created.status_code,201);case=created.json()['id']
        self.assertEqual(client.post(f'/api/cases/{case}/drafts',headers=analyst).status_code,201)
        self.assertEqual(client.post(f'/api/cases/{case}/drafts/1/review',headers=reviewer,json={'decision':'accepted_demo','rationale':'PRIVATE-RATIONALE-MARKER'}).status_code,200)
        self.assertEqual(client.post(f'/api/cases/{case}/demo-review',headers=reviewer,json={'decision':'approved','rationale':'PRIVATE-RATIONALE-MARKER'}).status_code,200)
        return case

    def audit(self,**params):
        response=self.client.get('/api/workflow-audit',headers=self.headers('viewer'),params=params)
        self.assertEqual(response.status_code,200)
        return response.json()

    def test_empty_report_is_not_a_ledger_or_identity_claim(self):
        result=self.audit()
        self.assertEqual(result['records'],[])
        self.assertEqual(result['pagination']['total'],0)
        self.assertFalse(result['human_identity_established'])
        self.assertFalse(result['free_text_included'])
        self.assertIn('not an immutable ledger',result['scope'])

    def test_completed_workflow_has_four_distinct_records(self):
        case=self.populate();result=self.audit(case_id=case)
        self.assertEqual(result['pagination']['total'],4)
        self.assertEqual({r['kind'] for r in result['records']},{'case_created','draft_created','draft_reviewed','case_reviewed'})
        self.assertEqual(len({r['event_key'] for r in result['records']}),4)
        self.assertTrue(all(r['actor_recorded'] for r in result['records']))
        self.assertTrue(all(r['separate_review'] is True for r in result['records'] if r['kind'].endswith('reviewed')))

    def test_projection_excludes_private_free_text_subjects_and_workspace(self):
        self.populate()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("UPDATE demo_draft SET body=?",('PRIVATE-BODY-MARKER',));db.commit()
        response=self.client.get('/api/workflow-audit',headers=self.headers('viewer'))
        for private in ('PRIVATE-NOTE-MARKER','PRIVATE-RATIONALE-MARKER','PRIVATE-BODY-MARKER','PRIVATE-SUBJECT','private-workspace-a'):
            self.assertNotIn(private,response.text)
        self.assertEqual(response.headers['cache-control'],'no-store')

    def test_read_does_not_modify_database(self):
        self.populate();before=self.path.read_bytes();self.audit()
        self.assertEqual(before,self.path.read_bytes())

    def test_fixture_history_is_not_given_invented_attribution(self):
        with TestClient(create_app(self.path.parent/'fixture.sqlite',access_settings=AccessSettings())) as client:
            self.populate(client,authenticated=False)
            result=client.get('/api/workflow-audit').json()
        self.assertEqual(len(result['records']),4)
        self.assertTrue(all(not r['actor_recorded'] and r['separate_review'] is None for r in result['records']))

    def test_ambiguous_case_review_history_remains_unattributed(self):
        case=self.populate()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("INSERT INTO demo_history(case_id,kind,detail,at) VALUES (?,?,?,?)",(case,'demo_review','PRIVATE-LEGACY-DETAIL','2026-01-01T00:00:00Z'));db.commit()
        rows=self.audit(kind='case_reviewed')['records']
        self.assertEqual(len(rows),2)
        self.assertTrue(all(not r['actor_recorded'] and r['separate_review'] is None for r in rows))

    def test_missing_authorship_does_not_establish_separation(self):
        self.populate()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('DELETE FROM demo_case_actor');db.commit()
        row=self.audit(kind='draft_reviewed')['records'][0]
        self.assertTrue(row['actor_recorded']);self.assertIsNone(row['separate_review'])

    def test_same_stored_subject_is_reported_as_not_separate(self):
        self.populate()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('UPDATE demo_review_actor SET subject=?',('PRIVATE-SUBJECT-analyst',));db.commit()
        rows=self.audit()['records']
        self.assertTrue(all(r['separate_review'] is False for r in rows if r['kind'].endswith('reviewed')))

    def test_stable_pagination_handles_equal_timestamps(self):
        for _ in range(3):
            self.client.post('/api/cases',headers=self.headers(),json={'event_id':'EVT-DEMO-02','note':'Generated'})
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("UPDATE demo_case SET created_at='2026-01-01T00:00:00Z'");db.commit()
        first=self.audit(limit=2);second=self.audit(limit=2,offset=first['pagination']['next_offset'])
        combined=first['records']+second['records']
        self.assertEqual(first['pagination']['total'],3)
        self.assertEqual(len({r['event_key'] for r in combined}),3)
        self.assertEqual([r['event_key'] for r in combined],sorted([r['event_key'] for r in combined],reverse=True))
        self.assertIsNone(second['pagination']['next_offset'])

    def test_kind_and_case_filters_are_combined(self):
        case=self.populate();self.populate()
        rows=self.audit(case_id=case,kind='draft_reviewed')['records']
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['case_id'],case)
        self.assertEqual(self.audit(case_id='CASE-DEMO-00000000')['records'],[])

    def test_invalid_page_and_filter_parameters_are_rejected(self):
        for params in ({'limit':0},{'limit':101},{'offset':-1},{'offset':10001},{'kind':'unknown'},{'case_id':"' OR 1=1"}):
            with self.subTest(params=params):
                self.assertEqual(self.client.get('/api/workflow-audit',headers=self.headers(),params=params).status_code,422)

    def test_authentication_and_workspace_boundary_apply_to_audit(self):
        self.assertEqual(self.client.get('/api/workflow-audit').status_code,401)
        self.assertEqual(self.client.get('/api/workflow-audit',headers=self.headers('admin',workspace='other-workspace')).status_code,401)
        self.assertEqual(self.client.get('/api/workflow-audit',headers=self.headers('viewer')).status_code,200)

    def test_exhausted_offset_window_is_explicit(self):
        self.populate()
        with patch('securecloud.workflow_audit.MAX_OFFSET',0):
            result=workflow_audit(Database(self.path),limit=1)
        self.assertTrue(result['pagination']['window_exhausted'])
        self.assertIsNone(result['pagination']['next_offset'])
        self.assertEqual(result['pagination']['returned'],1)

    def test_current_state_is_not_presented_as_creation_snapshot(self):
        self.populate()
        row=self.audit(kind='case_created')['records'][0]
        self.assertEqual(row['current_state'],'APPROVED_DEMO')
        self.assertIsNone(row['decision'])
        self.assertIn('not event-time snapshots',self.audit()['scope'])

    def test_projection_uses_portable_null_types_and_parameterized_filters(self):
        from securecloud.workflow_audit import PROJECTION
        self.assertIn("CAST(NULL AS INTEGER) AS separate_review",PROJECTION)
        self.populate()
        # The same fixed projection is exercised against the real engine by verify_postgres_lab.
        self.assertEqual(self.audit(kind="case_created")["pagination"]["total"],1)
