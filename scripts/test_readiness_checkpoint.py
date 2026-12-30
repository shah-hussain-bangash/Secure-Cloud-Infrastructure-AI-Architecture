"""Checkpoint restart, atomicity and process-lock checks in owned temporary paths."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from uuid import uuid4

from scripts.observe_readiness import observe
from scripts.readiness_checkpoint import checkpoint
from scripts.test_readiness_observer import body
from securecloud.readiness_alert import ReadinessAlert

ORIGIN='http://127.0.0.1:8918'
POLICY={'origin':ORIGIN,'fire_after':2,'resolve_after':2}


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'state.json'
        self.alert=ReadinessAlert();self.alert.observe('not_ready');self.alert.observe('not_ready')

    def save(self):
        with checkpoint(self.path,**POLICY) as store:store.save(self.alert.checkpoint_state(),['a'*32])

    def test_roundtrip_is_private_and_does_not_store_authority_or_streaks(self):
        self.save()
        with checkpoint(self.path,**POLICY) as store:
            state,ids=store.load()
        self.assertTrue(state['active']);self.assertEqual(ids,['a'*32])
        self.assertEqual(set(state),{'active','samples','opened','resolved'})
        if os.name=='posix':self.assertEqual(self.path.stat().st_mode&0o077,0)
        resumed=ReadinessAlert.from_checkpoint(state)
        self.assertEqual(resumed.snapshot()['state'],'unknown')
        self.assertTrue(resumed.snapshot()['alert_active'])
        with self.assertRaises(ValueError):store.save(state,ids)

    def test_target_policy_and_corrupt_state_are_rejected_without_overwrite(self):
        self.save();original=self.path.read_bytes()
        for changes in [{'origin':'http://127.0.0.1:8919'},{'fire_after':3}]:
            with self.assertRaises(ValueError),checkpoint(self.path,**{**POLICY,**changes}):pass
            self.assertEqual(self.path.read_bytes(),original)
        values=[b'',b'PRIVATE-INVALID',b'x'*16385,b'{"format_version":1,"format_version":1}']
        for value in values:
            self.path.write_bytes(value)
            with self.assertRaises(ValueError),checkpoint(self.path,**POLICY):pass
            self.assertEqual(self.path.read_bytes(),value)

    def test_failed_atomic_replace_preserves_last_committed_incident(self):
        self.save();original=self.path.read_bytes()
        self.alert.observe('ready');self.alert.observe('ready')
        with checkpoint(self.path,**POLICY) as store,patch('scripts.readiness_checkpoint.os.replace',side_effect=OSError('controlled failure')):
            with self.assertRaises(OSError):store.save(self.alert.checkpoint_state(),[])
        self.assertEqual(self.path.read_bytes(),original)
        self.assertFalse(list(self.path.parent.glob('.readiness-checkpoint-*')))
        with checkpoint(self.path,**POLICY) as store:self.assertTrue(store.load()[0]['active'])

    def test_single_writer_and_process_exit_release_the_lock(self):
        code='''import sys,time
from pathlib import Path
from scripts.readiness_checkpoint import checkpoint
from securecloud.readiness_alert import ReadinessAlert
alert=ReadinessAlert();alert.observe('not_ready');alert.observe('not_ready')
with checkpoint(Path(sys.argv[1]),origin='http://127.0.0.1:8918',fire_after=2,resolve_after=2) as store:
 store.save(alert.checkpoint_state(),[])
 print('COMMITTED',flush=True)
 time.sleep(30)
'''
        process=subprocess.Popen([sys.executable,'-c',code,str(self.path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        lines=Queue();reader=Thread(target=lambda:lines.put(process.stdout.readline()),daemon=True);reader.start()
        try:
            self.assertEqual(lines.get(timeout=5).strip(),'COMMITTED')
            with self.assertRaises(ValueError),checkpoint(self.path,**POLICY):pass
            process.kill();process.wait(timeout=5)
            with checkpoint(self.path,**POLICY) as store:self.assertTrue(store.load()[0]['active'])
        finally:
            if process.poll() is None:process.kill();process.wait(timeout=5)
            reader.join(timeout=1);process.stdout.close();process.stderr.close()

    def test_recent_response_window_survives_observer_runs(self):
        sample={'observation':'ready','reason':'validated_readiness','status':200,'request_id':'a'*32,'failed_checks':[]}
        with patch('scripts.observe_readiness.probe',return_value=sample),patch('scripts.observe_readiness.sleep'):
            first=observe(ORIGIN,samples=1,interval=.5,state_file=self.path)
            second=observe(ORIGIN,samples=2,interval=.5,state_file=self.path)
        self.assertTrue(first['checkpoint_committed']);self.assertTrue(second['checkpoint_resumed'])
        self.assertEqual(second['final']['state'],'unknown')
        self.assertTrue(all(row['reason']=='repeated_request_id' for row in second['observations']))

    def test_permissions_and_links_do_not_silently_reset_state(self):
        self.save();original=self.path.read_bytes()
        if os.name=='posix':
            self.path.chmod(0o644)
            with self.assertRaises(ValueError),checkpoint(self.path,**POLICY):pass
            self.path.chmod(0o600)
            link=self.path.parent/'linked.json';link.symlink_to(self.path)
            with self.assertRaises((OSError,ValueError)),checkpoint(link,**POLICY):pass
            self.assertEqual(self.path.read_bytes(),original)
            missing=self.path.parent/'missing-target'
            dangling=self.path.parent/'dangling.json';dangling.symlink_to(missing)
            with self.assertRaises((OSError,ValueError)),checkpoint(dangling,**POLICY):pass
            self.assertFalse(missing.exists())
        with checkpoint(self.path,**POLICY) as store:
            for ids in [['a'*32]*2,['PRIVATE'],['a'*32]*121]:
                with self.assertRaises(ValueError):store.save(self.alert.checkpoint_state(),ids)
        self.assertEqual(self.path.read_bytes(),original)

    def test_actual_cli_resumes_incident_and_requires_two_new_ready_samples(self):
        control={'ready':False};requests=[]
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path);self.send_response(200 if control['ready'] else 503)
                self.send_header('X-Request-ID',uuid4().hex);self.end_headers()
                self.wfile.write(json.dumps(body(control['ready'])).encode())
            def log_message(self,*args):pass
        service=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        worker=Thread(target=service.serve_forever,daemon=True);worker.start()
        origin='http://127.0.0.1:'+str(service.server_port)
        def run(samples,name):
            output=self.path.parent/name
            result=subprocess.run([sys.executable,'-m','scripts.observe_readiness','--origin',origin,'--samples',str(samples),'--interval','.5','--state-file',str(self.path),'--output',str(output)],capture_output=True,text=True,timeout=10)
            return result,json.loads(output.read_text())
        try:
            first,opened=run(2,'opened.json');self.assertEqual(first.returncode,2)
            self.assertTrue(opened['final']['alert_active']);self.assertTrue(opened['final']['persistent'])
            control['ready']=True
            second,pending=run(1,'pending.json');self.assertEqual(second.returncode,2)
            self.assertTrue(pending['checkpoint_resumed']);self.assertTrue(pending['final']['alert_active'])
            third,resolved=run(2,'resolved.json');self.assertEqual(third.returncode,0)
            self.assertEqual(resolved['final']['opened'],1);self.assertEqual(resolved['final']['resolved'],1)
            self.assertFalse(resolved['final']['alert_active']);self.assertEqual(len(requests),5)
            self.assertNotIn('PRIVATE',json.dumps(resolved))
        finally:service.shutdown();service.server_close();worker.join(timeout=2)


if __name__=='__main__':unittest.main()
