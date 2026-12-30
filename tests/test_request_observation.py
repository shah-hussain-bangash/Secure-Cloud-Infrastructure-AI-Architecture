"""Server correlation, privacy and error-path integration; no external systems."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from securecloud.access import AccessSettings
from securecloud.app import create_app
from securecloud.request_observation import LOGGER


class RequestObservationTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'generated.sqlite'
        env=patch.dict(os.environ,{'SECURECLOUD_API_LOGGING':'true'});env.start();self.addCleanup(env.stop)

    def app(self, **kwargs):
        return create_app(self.path,access_settings=kwargs.pop('access_settings',AccessSettings()),**kwargs)

    def record(self, captured):
        return [json.loads(row.getMessage()) for row in captured.records]

    def test_ids_are_unique_and_client_values_cannot_inject_correlation(self):
        with TestClient(self.app()) as client,self.assertLogs(LOGGER,level='INFO') as logs:
            a=client.get('/api/health',headers={'X-Request-ID':'PRIVATE-CLIENT-ID'})
            b=client.get('/api/health',headers={'X-Request-ID':a.headers['x-request-id']})
        ids=[r.headers['x-request-id'] for r in [a,b]]
        for identifier in ids:self.assertRegex(identifier,r'^[a-f0-9]{32}$')
        self.assertNotEqual(*ids)
        self.assertEqual([r['request_id'] for r in self.record(logs)],ids)
        self.assertTrue(all(datetime.fromisoformat(row['observed_at']).utcoffset()==timedelta(0) for row in self.record(logs)))
        self.assertNotIn('PRIVATE',str(self.record(logs)))

    def test_route_templates_and_fixed_events_exclude_private_input(self):
        with TestClient(self.app()) as client,self.assertLogs(LOGGER,level='INFO') as logs:
            response=client.post('/api/cases?PRIVATE-QUERY=VALUE',headers={'Authorization':'PRIVATE-TOKEN'},json={'event_id':'EVT-DEMO-02','note':'PRIVATE-BODY'})
            case=response.json()['id']
            client.post('/api/cases/'+case+'/drafts')
            client.get('/api/PRIVATE-PATH?key=PRIVATE-QUERY')
            client.request('PRIVATE-METHOD','/api/health')
            client.get('/')
        rows=self.record(logs);encoded=json.dumps(rows)
        self.assertEqual(len(rows),4)
        for value in ['PRIVATE','VALUE',case]:self.assertNotIn(value,encoded)
        self.assertEqual(rows[1]['route_template'],'/api/cases/{case_id}/drafts')
        self.assertEqual(rows[2]['route_template'],'unresolved')
        self.assertEqual(rows[3]['method'],'OTHER')
        self.assertTrue(all(set(r)=={'event','observed_at','request_id','route_template','method','status','header_duration_ms'} for r in rows))

    def test_unauthorized_and_forbidden_responses_keep_their_ids(self):
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        settings=AccessSettings('bearer',public,'urn:request-test','request-test','generated')
        now=datetime.now(timezone.utc)
        token=jwt.encode({'sub':'PRIVATE-ACTOR','roles':['viewer'],'iss':settings.issuer,'aud':settings.audience,'workspace_id':'generated','iat':now,'exp':now+timedelta(minutes=2)},key,algorithm='RS256')
        with TestClient(self.app(access_settings=settings)) as client,self.assertLogs(LOGGER,level='INFO') as logs:
            responses=[client.get('/api/operations/metrics'),client.get('/api/operations/metrics',headers={'Authorization':'Bearer '+token})]
        self.assertEqual([r.status_code for r in responses],[401,403])
        self.assertEqual([r.headers['x-request-id'] for r in responses],[r['request_id'] for r in self.record(logs)])
        self.assertNotIn('PRIVATE',str(self.record(logs)))
        self.assertNotIn(token,str(self.record(logs)))

    def test_unhandled_failure_has_correlated_generic_500(self):
        app=self.app()
        @app.get('/api/generated-failure/{private}')
        def fail(private):raise RuntimeError('PRIVATE-EXCEPTION')
        app.router.routes.insert(0,app.router.routes.pop())
        with TestClient(app,raise_server_exceptions=False) as client,self.assertLogs(LOGGER,level='INFO') as logs:
            response=client.get('/api/generated-failure/PRIVATE-PATH')
        self.assertEqual(response.status_code,500)
        self.assertEqual(response.json(),{'detail':'Internal server error'})
        self.assertEqual(response.headers['cache-control'],'no-store')
        row=self.record(logs)[0]
        self.assertEqual(row['request_id'],response.headers['x-request-id'])
        self.assertEqual(row['event'],'api_pre_header_failure')
        self.assertEqual(row['status'],500);self.assertNotIn('PRIVATE',str(row))

    def test_unready_response_is_correlated_and_not_a_success_event(self):
        with TestClient(self.app()) as client,self.assertLogs(LOGGER,level='INFO') as logs:
            with patch('securecloud.operations.environment_status',return_value={'reference_environment_matches':False}):
                response=client.get('/api/operations/readiness')
        row=self.record(logs)[0]
        self.assertEqual(response.status_code,503)
        self.assertEqual(row['request_id'],response.headers['x-request-id'])
        self.assertEqual(row['event'],'api_response_headers');self.assertEqual(row['status'],503)

    def test_disabled_logging_still_returns_server_id(self):
        with patch.dict(os.environ,{'SECURECLOUD_API_LOGGING':'false'}):app=self.app()
        with TestClient(app) as client,self.assertNoLogs(LOGGER,level='INFO'):
            response=client.get('/api/health')
        self.assertEqual(response.status_code,200)
        self.assertRegex(response.headers['x-request-id'],r'^[a-f0-9]{32}$')

    def test_broken_sink_does_not_change_a_successful_response(self):
        with TestClient(self.app()) as client,patch.object(LOGGER,'log',side_effect=OSError('PRIVATE-SINK')):
            response=client.get('/api/health')
        self.assertEqual(response.status_code,200)
        self.assertRegex(response.headers['x-request-id'],r'^[a-f0-9]{32}$')

    def test_invalid_logging_configuration_stops_before_database_creation(self):
        with patch.dict(os.environ,{'SECURECLOUD_API_LOGGING':'unsupported'}):
            with self.assertRaisesRegex(ValueError,'must be true or false'):self.app()
        self.assertFalse(self.path.exists())

    def test_concurrent_requests_do_not_share_or_swap_ids(self):
        paths=['/api/health','/api/unknown-generated','/api/auth/config']*8
        with TestClient(self.app()) as client,self.assertLogs(LOGGER,level='INFO') as logs:
            with ThreadPoolExecutor(max_workers=6) as executor:
                responses=list(executor.map(client.get,paths))
        ids=[r.headers['x-request-id'] for r in responses];rows=self.record(logs)
        self.assertEqual(len(set(ids)),24);self.assertEqual(len(rows),24)
        by_id={r['request_id']:r for r in rows}
        self.assertEqual(set(ids),set(by_id))
        for path,response in zip(paths,responses):
            row=by_id[response.headers['x-request-id']]
            self.assertEqual(row['status'],response.status_code)
            self.assertEqual(row['route_template'],path if path!='/api/unknown-generated' else 'unresolved')
            self.assertGreaterEqual(row['header_duration_ms'],0)

    def test_multiple_app_factories_do_not_duplicate_stream_handlers(self):
        self.app();before=list(LOGGER.handlers);self.app()
        self.assertEqual(LOGGER.handlers,before)


if __name__=='__main__':unittest.main()
