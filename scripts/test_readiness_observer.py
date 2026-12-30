"""Owned loopback HTTP fixtures; no cloud, notifications or third-party probes."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import subprocess
import sys
from uuid import uuid4
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.error import URLError

from scripts.observe_readiness import probe, observe, read_token, validated_origin

ID='a'*32


def body(ready=True):
    return {'classification':'local_reference_readiness','ready_for_local_reference':ready,
            'checks':{'database_query':ready,'required_tables':True,'reference_environment':True},
            'untrusted_extra':'PRIVATE-INSTRUCTION'}


@contextmanager
def server(status=200, data=None, location=None):
    requests=[]
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append((self.path,self.headers.get('Authorization')))
            self.send_response(status);self.send_header('X-Request-ID',uuid4().hex)
            if location:self.send_header('Location',location)
            self.end_headers()
            self.wfile.write(data if isinstance(data,bytes) else json.dumps(body() if data is None else data).encode())
        def log_message(self,*args):pass
    service=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    worker=Thread(target=service.serve_forever,daemon=True);worker.start()
    try:yield 'http://127.0.0.1:'+str(service.server_port),requests
    finally:service.shutdown();service.server_close();worker.join(timeout=2)


class ReadinessObserverTests(unittest.TestCase):
    def test_only_explicit_loopback_origins_are_accepted(self):
        self.assertEqual(validated_origin('http://127.0.0.1:8918/'),'http://127.0.0.1:8918')
        for value in ['https://127.0.0.1:8918','http://localhost:8918','http://example.com:8918','http://127.0.0.1:80','http://user:PRIVATE@127.0.0.1:8918','http://127.0.0.1:8918/api','http://127.0.0.1:8918?PRIVATE=1']:
            with self.assertRaises(ValueError):validated_origin(value)

    def test_actual_ready_and_unready_contracts_preserve_only_diagnostics(self):
        for status,ready,expected in [(200,True,'ready'),(503,False,'not_ready')]:
            with server(status,body(ready)) as (origin,requests):
                result=probe(origin,token='generated-token')
            self.assertEqual(result['observation'],expected);self.assertRegex(result['request_id'],r'^[a-f0-9]{32}$')
            self.assertEqual(requests,[('/api/operations/readiness','Bearer generated-token')])
            self.assertNotIn('PRIVATE',json.dumps(result));self.assertNotIn('generated-token',json.dumps(result))

    def test_auth_denial_is_unknown_and_never_a_service_recovery(self):
        with server(401,b'PRIVATE-ERROR') as (origin,_):result=probe(origin,token='invalid-generated-token')
        self.assertEqual(result['observation'],'unknown');self.assertEqual(result['reason'],'access_denied')
        self.assertNotIn('PRIVATE',json.dumps(result))

    def test_malformed_oversized_duplicate_and_contradictory_responses_stay_unknown(self):
        values=[b'PRIVATE-NOT-JSON',b'x'*65537,b'{"classification":"local_reference_readiness","classification":"other"}',body(False),{'classification':'local_reference_readiness','ready_for_local_reference':True,'checks':{'database_query':1,'required_tables':True,'reference_environment':True}}]
        for value in values:
            with self.subTest(value_type=type(value).__name__),server(200,value) as (origin,_):
                result=probe(origin)
            self.assertEqual(result['observation'],'unknown');self.assertNotIn('PRIVATE',json.dumps(result))

    def test_redirect_does_not_forward_token_even_to_another_owned_server(self):
        with server() as (destination,dest_requests),server(302,location=destination+'/api/operations/readiness') as (origin,requests):
            result=probe(origin,token='generated-private-token')
        self.assertEqual(result['observation'],'unknown');self.assertEqual(dest_requests,[])
        self.assertEqual(len(requests),1)

    def test_environment_proxy_is_not_used(self):
        with server() as (proxy,proxy_requests),server() as (origin,requests):
            with patch.dict(os.environ,{'http_proxy':proxy,'HTTP_PROXY':proxy,'no_proxy':'','NO_PROXY':''}):result=probe(origin)
        self.assertEqual(result['observation'],'ready');self.assertEqual(proxy_requests,[]);self.assertEqual(len(requests),1)

    def test_transport_error_is_fixed_and_does_not_expose_exception(self):
        with patch('scripts.observe_readiness.build_opener') as factory:
            factory.return_value.open.side_effect=URLError('PRIVATE-TOKEN-DETAIL')
            result=probe('http://127.0.0.1:8918')
        self.assertEqual(result['observation'],'unreachable');self.assertNotIn('PRIVATE',json.dumps(result))

    def test_finite_observation_journal_and_interrupt_are_truthful(self):
        samples=[{'observation':v,'reason':'generated','status':None,'request_id':None} for v in ['ready','not_ready','unreachable','unknown','ready','ready']]
        with patch('scripts.observe_readiness.probe',side_effect=samples),patch('scripts.observe_readiness.sleep'):
            report=observe('http://127.0.0.1:8918',samples=6,interval=.5)
        self.assertTrue(report['completed']);self.assertEqual(report['final']['state'],'healthy')
        self.assertEqual(report['final']['opened'],1);self.assertEqual(report['final']['resolved'],1)
        with patch('scripts.observe_readiness.probe',side_effect=KeyboardInterrupt):
            interrupted=observe('http://127.0.0.1:8918',samples=2,interval=.5)
        self.assertFalse(interrupted['completed']);self.assertEqual(interrupted['final']['state'],'unknown')

    def test_repeated_response_identifier_cannot_establish_health(self):
        sample={'observation':'ready','reason':'validated_readiness','status':200,'request_id':ID}
        with patch('scripts.observe_readiness.probe',return_value=sample),patch('scripts.observe_readiness.sleep'):
            report=observe('http://127.0.0.1:8918',samples=2,interval=.5)
        self.assertEqual(report['final']['state'],'unknown')
        self.assertEqual(report['observations'][-1]['reason'],'repeated_request_id')
        self.assertEqual(report['final']['resolved'],0)

    def test_actual_cli_writes_private_finite_report_and_refuses_overwrite(self):
        with TemporaryDirectory() as directory,server() as (origin,requests):
            output=Path(directory)/'report.json'
            args=[sys.executable,'-m','scripts.observe_readiness','--origin',origin,'--samples','2','--interval','.5','--output',str(output)]
            result=subprocess.run(args,capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads(output.read_text());self.assertTrue(report['completed'])
            self.assertEqual(report['final']['state'],'healthy');self.assertEqual(len(requests),2)
            self.assertNotIn('PRIVATE',output.read_text())
            if os.name=='posix':self.assertEqual(output.stat().st_mode&0o077,0)
            before=output.read_bytes()
            repeated=subprocess.run(args,capture_output=True,text=True,timeout=10)
            self.assertNotEqual(repeated.returncode,0)
            self.assertEqual(output.read_bytes(),before);self.assertEqual(len(requests),2)

    def test_bounds_are_checked_before_network_and_credentials_are_not_command_arguments(self):
        with patch('scripts.observe_readiness.probe') as transport:
            for changes in [{'samples':0},{'samples':121},{'interval':0},{'fire_after':True}]:
                with self.assertRaises(ValueError):observe('http://127.0.0.1:8918',**{'samples':2,'interval':1,**changes})
            transport.assert_not_called()
        with TemporaryDirectory() as directory:
            path=Path(directory)/'generated-token';path.write_text('generated-token\n');path.chmod(0o600)
            self.assertEqual(read_token(path),'generated-token')
            path.write_text('a'*16386)
            with self.assertRaises(ValueError):read_token(path)
            if os.name=='posix':
                path.write_text('generated-token');path.chmod(0o644)
                with self.assertRaises(ValueError):read_token(path)


if __name__=='__main__':unittest.main()
