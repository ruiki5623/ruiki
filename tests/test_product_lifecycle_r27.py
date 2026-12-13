"""Lifecycle checks with real fixture processes, no real model/GPU or GUI."""
import io
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki import desktop,product,product_health


class LifecycleTests(TestCase):
    def test_bounded_health_response(self):
        for payload,expected in ((b'{"status":"ok"}','READY_REPORTED'),
                                 (b'[]','UNAVAILABLE'),(b'{"status":"loading"}','UNAVAILABLE'),
                                 (b'{"status":"ok","status":"ok"}','UNAVAILABLE'),(b'x'*4097,'UNAVAILABLE')):
            with mock.patch.object(product_health.http.client,'HTTPConnection') as conn:
                obj=conn.return_value
                response=obj.getresponse.return_value
                response.status=200
                response.getheader.return_value='identity'
                response.read.return_value=payload
                result=product_health.health_report(8080)
                self.assertEqual(result['status'],expected)
                self.assertEqual(result['model_identity'],'NOT_VERIFIED')
                conn.assert_called_once_with('127.0.0.1',8080,timeout=2)
                response.read.assert_called_once_with(4097)
                obj.close.assert_called_once()

    def test_attach_does_not_start_or_stop_external_process(self):
        with mock.patch.object(product.sys,'argv',['ruiki.product','--cli']), \
                mock.patch.object(product,'health_report',return_value={'status':'READY_REPORTED'}), \
                mock.patch.object(product,'owned_model') as own, \
                mock.patch.object(product,'ProductRuntime') as runtime, \
                mock.patch('sys.stdout',io.StringIO()):
            self.assertEqual(product.main(),0)
            own.assert_not_called()
            runtime.return_value.run.assert_called_once()

    def test_unready_endpoint_does_not_enter_session(self):
        with mock.patch.object(product.sys,'argv',['ruiki.product','--cli']), \
                mock.patch.object(product,'health_report',return_value={'status':'UNAVAILABLE'}), \
                mock.patch.object(product,'ProductRuntime') as runtime, \
                mock.patch('sys.stderr',io.StringIO()):
            self.assertEqual(product.main(),2)
            runtime.return_value.run.assert_not_called()

    def test_explicit_no_model_preserves_tools_without_model_transport(self):
        commands = ('/fact demo.key = NOVA\n/get demo.key\n'
                    '/goal fan.temp < 35 °C\n/observe fan.temp 32 °C\n/goals fan\n'
                    'rpm 10 2\nno\nrpm 10 2\nyes\n'
                    '/plan tìm file sample.txt\nno\n'
                    'explain DNS\n/learn sample\nghi nhớ: sample\n'
                    '/plan-ai find sample.txt\n/recall sample\n/reset\n/facts\nquit\n')
        out = io.StringIO()
        with mock.patch.object(product.sys,'argv',['ruiki.product','--cli','--no-model']), \
                mock.patch.object(product,'health_report') as health, \
                mock.patch.object(product,'owned_model') as own, \
                mock.patch('ruiki.product_runtime.Router') as router, \
                mock.patch('ruiki.product_plan.bounded_proposal') as planner, \
                mock.patch('sys.stdin',io.StringIO(commands)), mock.patch('sys.stdout',out):
            self.assertEqual(product.main(),0)
            for transport in (health,own,router,planner):
                transport.assert_not_called()
        body=out.getvalue()
        rows=[json.loads(line) for line in body.splitlines() if line.startswith('{')]
        self.assertTrue(any(r.get('fact',{}).get('value')=='NOVA' for r in rows if 'fact' in r))
        self.assertIn('MET_REPORTED',body)
        results=[r['result'] for r in rows if 'result' in r]
        self.assertIsNone(results[0])
        self.assertEqual(results[1]['out']['number'],300.0)
        self.assertIn('PLAN_CANCELLED',body)
        self.assertEqual(body.count('Rejected: MODEL_DISABLED'),4)
        self.assertIn('Rejected: MEMORY_DISABLED',body)
        self.assertEqual(rows[-1]['facts'],[])
        self.assertNotIn('endpoint reported ready',body)

    def test_no_model_is_separate_from_health_and_owned_start(self):
        for option in ('--check','--start-owned-model'):
            with self.subTest(option=option), \
                    mock.patch.object(product.sys,'argv',['ruiki.product','--no-model',option]), \
                    mock.patch.object(product,'ProductRuntime') as runtime, \
                    mock.patch('sys.stderr',io.StringIO()), self.assertRaises(SystemExit) as error:
                product.main()
            self.assertEqual(error.exception.code,2)
            runtime.assert_not_called()

    def test_owned_child_cleaned_up_on_ready_failure_or_session_error(self):
        for fail_ready in (True,False):
            with TemporaryDirectory() as tmp, \
                    mock.patch('scripts.diagnose_r25.verified_install',return_value=(Path(tmp)/'model.gguf',Path(tmp)/'server.exe',99,{'server_sha256':desktop.SERVER_SHA})), \
                    mock.patch('scripts.install.resources',return_value={'available_ram_bytes':12*desktop.GIB,'free_vram_bytes':6*desktop.GIB}), \
                    mock.patch('scripts.setup_windows.wait_ready',side_effect=ValueError('NOT_READY') if fail_ready else None), \
                    mock.patch.object(desktop,'port_available',return_value=True), \
                    mock.patch.object(desktop.subprocess,'Popen') as spawn, \
                    mock.patch.object(desktop,'stop_owned') as stop, \
                    mock.patch('sys.stdout',io.StringIO()):
                child=spawn.return_value
                child.poll.return_value=None
                with self.assertRaises(ValueError):
                    with desktop.owned_model(tmp):
                        self.assertFalse(fail_ready)
                        raise ValueError('SESSION_ERROR')
                stop.assert_called_once_with(child)
                self.assertFalse(spawn.call_args.kwargs['shell'])

    def test_owned_child_exits_but_unrelated_fixture_process_stays_alive(self):
        real_popen=subprocess.Popen

        def stop_fixture(child):
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)

        def launch_fixture():
            child=real_popen([sys.executable,'-E','-B','-c','import time; time.sleep(60)'],
                             stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,shell=False)
            self.addCleanup(stop_fixture,child)
            return child

        sentinel=launch_fixture()
        for fail_ready in (False,True):
            with self.subTest(fail_ready=fail_ready), TemporaryDirectory() as tmp:
                started=[]
                def replace_launch(*args,**kwargs):
                    self.assertIs(kwargs['shell'],False)
                    child=launch_fixture()
                    started.append(child)
                    return child

                pinned=(Path(tmp)/'model.gguf',Path(tmp)/'server.exe',99,{'server_sha256':desktop.SERVER_SHA})
                resources={'available_ram_bytes':12*desktop.GIB,'free_vram_bytes':6*desktop.GIB}
                ready_error=ValueError('NOT_READY') if fail_ready else None
                with mock.patch('scripts.diagnose_r25.verified_install',return_value=pinned), \
                        mock.patch('scripts.install.resources',return_value=resources), \
                        mock.patch('scripts.setup_windows.wait_ready',side_effect=ready_error), \
                        mock.patch.object(desktop,'port_available',return_value=True), \
                        mock.patch.object(desktop.subprocess,'Popen',side_effect=replace_launch), \
                        mock.patch('sys.stdout',io.StringIO()):
                    if fail_ready:
                        with self.assertRaisesRegex(ValueError,'NOT_READY'):
                            with desktop.owned_model(tmp):
                                self.fail('unready child entered session')
                    else:
                        with desktop.owned_model(tmp) as child:
                            self.assertIsNone(child.poll())
                self.assertEqual(len(started),1)
                self.assertIsNotNone(started[0].poll(),'Ruiki-owned fixture still running')
                self.assertIsNone(sentinel.poll(),'unrelated fixture was stopped')

    def test_busy_port_never_spawns_child(self):
        with TemporaryDirectory() as tmp, \
                mock.patch('scripts.diagnose_r25.verified_install',return_value=(Path(tmp)/'model.gguf',Path(tmp)/'server.exe',99,{'server_sha256':desktop.SERVER_SHA})), \
                mock.patch('scripts.install.resources',return_value={'available_ram_bytes':12*desktop.GIB,'free_vram_bytes':6*desktop.GIB}), \
                mock.patch.object(desktop,'port_available',return_value=False), \
                mock.patch.object(desktop.subprocess,'Popen') as spawn:
            with self.assertRaisesRegex(ValueError,'PORT_BUSY'):
                with desktop.owned_model(tmp):
                    self.fail('must not enter')
            spawn.assert_not_called()
