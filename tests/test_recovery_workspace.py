"""Disposable recovery checks for workflow and reviewer attribution records."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient

from securecloud.access import AccessSettings
from securecloud.app import create_app
from securecloud.recovery import rehearse_recovery, RecoveryError, WORKFLOW_TABLES


class RecoveryWorkspace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings('bearer',public,'urn:securecloud:recovery-test','recovery-api')

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);self.directory=Path(temp.name);self.path=self.directory/'demo.sqlite'
        self.client=TestClient(create_app(self.path,access_settings=self.settings));self.addCleanup(self.client.close)

    def headers(self,role,subject=None):
        now=datetime.now(timezone.utc)
        claims={'sub':subject or 'generated-'+role,'roles':[role],'iss':self.settings.issuer,'aud':self.settings.audience,'iat':now,'exp':now+timedelta(minutes=5)}
        return {'Authorization':'Bearer '+jwt.encode(claims,self.key,algorithm='RS256')}

    def populate(self):
        analyst=self.headers('analyst');reviewer=self.headers('reviewer')
        result=self.client.post('/api/cases',headers=analyst,json={'event_id':'EVT-DEMO-02','note':'PRIVATE-GENERATED-NOTE'})
        self.assertEqual(result.status_code,201);case=result.json()['id']
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts',headers=analyst).status_code,201)
        self.assertEqual(self.client.post(f'/api/cases/{case}/drafts/1/review',headers=reviewer,json={'decision':'accepted_demo','rationale':'PRIVATE-GENERATED-REVIEW'}).status_code,200)
        self.assertEqual(self.client.post(f'/api/cases/{case}/demo-review',headers=reviewer,json={'decision':'approved','rationale':'PRIVATE-GENERATED-REVIEW'}).status_code,200)

    def test_all_seven_populated_tables_restore_and_source_is_unchanged(self):
        self.populate();before=self.path.read_bytes()
        response=self.client.post('/api/recovery/rehearse',headers=self.headers('admin'))
        self.assertEqual(response.status_code,200);report=response.json()
        self.assertTrue(report['passed']);self.assertTrue(all(report['checks'].values()))
        self.assertEqual({r['table'] for r in report['tables']},WORKFLOW_TABLES | {'demo_workspace_binding','demo_case_request'})
        self.assertTrue(all(r['matched'] for r in report['tables']))
        self.assertTrue(all(r['rows']>0 for r in report['tables'] if r['table'] in WORKFLOW_TABLES))
        self.assertEqual(before,self.path.read_bytes());self.assertFalse(report['active_workspace_modified']);self.assertFalse(report['copies_retained'])
        for private in ['PRIVATE-GENERATED-NOTE','PRIVATE-GENERATED-REVIEW','generated-analyst','generated-reviewer']:
            self.assertNotIn(private,response.text)

    def test_only_admin_can_run_in_bearer_mode(self):
        self.assertEqual(self.client.post('/api/recovery/rehearse').status_code,401)
        for role in ['viewer','analyst','reviewer']:
            headers=self.headers(role)
            self.assertEqual(self.client.post('/api/recovery/rehearse',headers=headers).status_code,403)
            self.assertFalse(self.client.get('/api/recovery/status',headers=headers).json()['can_rehearse'])
        self.assertTrue(self.client.get('/api/recovery/status',headers=self.headers('admin')).json()['can_rehearse'])

    def test_status_retains_completed_result_only_in_current_process(self):
        headers=self.headers('admin')
        self.assertIsNone(self.client.get('/api/recovery/status',headers=headers).json()['last_rehearsal'])
        report=self.client.post('/api/recovery/rehearse',headers=headers).json()
        self.assertEqual(self.client.get('/api/recovery/status',headers=headers).json()['last_rehearsal'],report)
        with TestClient(create_app(self.path,access_settings=self.settings)) as reopened:
            self.assertIsNone(reopened.get('/api/recovery/status',headers=headers).json()['last_rehearsal'])

    def test_missing_source_is_not_created(self):
        missing=self.directory/'missing.sqlite'
        with self.assertRaises(RecoveryError):rehearse_recovery(missing)
        self.assertFalse(missing.exists())

    def test_size_limit_prevents_copy(self):
        with self.assertRaisesRegex(RecoveryError,'limit'):
            rehearse_recovery(self.path,max_bytes=1)

    def test_additional_table_and_sequence_are_compared(self):
        self.populate()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('CREATE TABLE extra_reference(id INTEGER PRIMARY KEY AUTOINCREMENT,value TEXT)')
            db.execute('INSERT INTO extra_reference(value) VALUES (?)',('generated',))
            db.execute('INSERT INTO extra_reference(value) VALUES (?)',('deleted-example',))
            db.execute('DELETE FROM extra_reference WHERE id=2');db.commit()
        report=rehearse_recovery(self.path)
        self.assertTrue(report['passed']);self.assertEqual(report['table_count'],10)
        self.assertTrue(report['checks']['autoincrement_sequence_equal'])

    def test_incomplete_schema_fails_and_disposable_copies_are_removed(self):
        invalid=self.directory/'old.sqlite'
        with closing(sqlite3.connect(invalid)) as db:db.execute('CREATE TABLE old(value TEXT)');db.commit()
        created=[]
        def temporary(**kwargs):
            result=TemporaryDirectory(dir=self.directory,**kwargs);created.append(Path(result.name));return result
        with patch('securecloud.recovery.TemporaryDirectory',side_effect=temporary):
            with self.assertRaisesRegex(RecoveryError,'complete current workflow schema'):rehearse_recovery(invalid)
        self.assertTrue(created);self.assertTrue(all(not p.exists() for p in created))

    def test_concurrent_rehearsal_returns_busy_without_second_copy(self):
        entered,release=Event(),Event()
        def paused(path):
            entered.set()
            if not release.wait(10):raise RecoveryError('Test timeout')
            return {'passed':True}
        with patch('securecloud.app.rehearse_recovery',side_effect=paused) as mocked,ThreadPoolExecutor(max_workers=1) as executor:
            pending=executor.submit(self.client.post,'/api/recovery/rehearse',headers=self.headers('admin'))
            try:
                self.assertTrue(entered.wait(5))
                self.assertEqual(self.client.post('/api/recovery/rehearse',headers=self.headers('admin')).status_code,409)
            finally:release.set()
            self.assertEqual(pending.result(timeout=5).status_code,200);self.assertEqual(mocked.call_count,1)

    def test_failure_releases_lock_and_sanitizes_api_error(self):
        headers=self.headers('admin')
        with patch('securecloud.app.rehearse_recovery',side_effect=RecoveryError('Bounded local check failed')):
            response=self.client.post('/api/recovery/rehearse',headers=headers)
            self.assertEqual(response.status_code,422)
        self.assertEqual(self.client.post('/api/recovery/rehearse',headers=headers).status_code,200)

    def test_fixture_mode_can_run_without_real_identity_or_external_services(self):
        with TestClient(create_app(self.path,access_settings=AccessSettings())) as demo:
            report=demo.post('/api/recovery/rehearse').json()
            self.assertTrue(report['passed']);self.assertEqual(report['table_count'],9)
            self.assertTrue(all(row['rows']==0 for row in report['tables'] if row['table'] in WORKFLOW_TABLES))

if __name__=='__main__':unittest.main()
