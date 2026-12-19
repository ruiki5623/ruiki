import json
import os
import subprocess
import sys
from threading import Event, Thread, Timer
from time import monotonic
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from ruiki.product_tasks_r28 import TaskGate, run_owned_worker
from ruiki.product_router_r28 import ProductRouter
from ruiki.foreground_r28 import foreground_slot, foreground_busy
from ruiki import raee_r28


class TaskTests(unittest.TestCase):
    def test_pause_cancels_active_slot_without_reviving_closed_session(self):
        gate = TaskGate()
        with self.assertRaisesRegex(ValueError, 'MODEL_CANCELED'):
            with gate.slot():
                gate.pause()
                self.assertFalse(gate.resume())
        with self.assertRaisesRegex(ValueError, 'MODEL_CANCELED'):
            with gate.slot():
                self.fail('paused admission')
        self.assertTrue(gate.resume())
        with gate.slot():
            self.assertFalse(gate.cancelled())
        gate.close()
        self.assertFalse(gate.resume())
        self.assertTrue(gate.cancelled())

    def test_scope_cancel_and_reuse(self):
        gate = TaskGate()
        token = Event()
        with gate.scope(token):
            token.set()
            with self.assertRaisesRegex(ValueError,'MODEL_CANCELED'):
                with gate.slot():
                    self.fail('canceled work entered')
        with gate.slot():
            with self.assertRaisesRegex(ValueError,'MODEL_BUSY'):
                with gate.slot():
                    self.fail('parallel work entered')
        with gate.slot():
            pass
        gate.close()
        with self.assertRaisesRegex(ValueError,'MODEL_CANCELED'):
            with gate.slot():
                self.fail('closed session reopened')

    def test_owned_client_cancel_reaps_its_child_and_not_other_process(self):
        stop=Event()
        started=[]
        real_spawn=subprocess.Popen
        sentinel=real_spawn([sys.executable,'-c','import time; time.sleep(15)'])
        self.addCleanup(lambda: (sentinel.kill() if sentinel.poll() is None else None,sentinel.wait()))
        def track(*args,**kwargs):
            p=real_spawn(*args,**kwargs)
            started.append(p)
            timer=Timer(.2,stop.set)
            timer.start()
            self.addCleanup(timer.cancel)
            return p
        before=monotonic()
        with patch('ruiki.product_tasks_r28.subprocess.Popen',side_effect=track):
            with self.assertRaisesRegex(ValueError,'MODEL_CANCELED'):
                run_owned_worker([sys.executable,'-c','import time; time.sleep(15)'],
                                 b'',10,cancelled=stop.is_set,deadline_code='DEADLINE')
        self.assertLess(monotonic()-before,5)
        self.assertEqual(len(started),1)
        self.assertIsNotNone(started[0].poll())
        self.assertIsNone(sentinel.poll())

    def test_worker_deadline_and_success(self):
        with self.assertRaisesRegex(ValueError,'PLANNER_DEADLINE'):
            run_owned_worker([sys.executable,'-c','import time; time.sleep(10)'],
                             b'',.15,cancelled=lambda:False,deadline_code='PLANNER_DEADLINE')
        result=run_owned_worker([sys.executable,'-c','import sys; print(sys.stdin.read())'],
                                b'hello',5,cancelled=lambda:False,deadline_code='DEADLINE')
        self.assertEqual(result.stdout.strip(),b'hello')
        with patch('ruiki.product_tasks_r28.subprocess.Popen') as spawn:
            with self.assertRaisesRegex(ValueError,'MODEL_CANCELED'):
                run_owned_worker(['not launched'],b'',1,cancelled=lambda:True,deadline_code='DEADLINE')
            spawn.assert_not_called()

    def test_router_gate_includes_planner_and_translation(self):
        router=ProductRouter(8080,adaptive=True,conversation_preview=True)
        entered,release=Event(),Event()
        output=[]
        def invoke(encoded):
            entered.set()
            release.wait(5)
            return subprocess.CompletedProcess([],0,json.dumps({'reply':{'kind':'answer','text':'ok'},'usage':None}),None)
        with patch.object(router,'_invoke',side_effect=invoke):
            def first():
                try:
                    output.append(router.route('hello')['reply']['text'])
                except Exception as exc:
                    output.append(str(exc))
            t=Thread(target=first)
            t.start()
            try:
                self.assertTrue(entered.wait(3))
                with self.assertRaisesRegex(ValueError,'MODEL_BUSY'):
                    router.translate('hello','en-US','vi-VN')
                with self.assertRaisesRegex(ValueError,'MODEL_BUSY'):
                    router.planner_worker(['not launched'],b'',1,None)
            finally:
                release.set()
                t.join(5)
            self.assertEqual(output,['ok'])
            self.assertEqual(router.translate('hello','en-US','vi-VN'),'ok')
            router.cancel_session()
            with self.assertRaisesRegex(ValueError,'MODEL_CANCELED'):
                router.route('hello again')

    def test_raee_admission_respects_foreground(self):
        monitor=Mock()
        monitor.sample.return_value=(3600,1,10*1024**3)
        args=SimpleNamespace(idle_minutes=15,cpu_percent=60)
        with patch.object(raee_r28,'foreground_busy',return_value=True):
            self.assertFalse(raee_r28.admitted(monitor,args))
            monitor.sample.assert_not_called()
        with patch.object(raee_r28,'foreground_busy',return_value=False):
            self.assertTrue(raee_r28.admitted(monitor,args))

    @unittest.skipUnless(os.name=='nt','Windows session-local mutex')
    def test_windows_foreground_signal_from_other_thread(self):
        results=[]
        def probe():
            results.append(foreground_busy())
            try:
                with foreground_slot():
                    results.append('entered')
            except ValueError as exc:
                results.append(str(exc))
        with foreground_slot():
            t=Thread(target=probe)
            t.start()
            t.join(5)
            self.assertFalse(t.is_alive())
            self.assertEqual(results,[True,'MODEL_BUSY'])
            child=subprocess.run([sys.executable,'-B','-c','from ruiki.foreground_r28 import foreground_busy; print(foreground_busy())'],capture_output=True,timeout=10,check=True)
            self.assertEqual(child.stdout.strip(),b'True')
        self.assertFalse(foreground_busy())


if __name__=='__main__':
    unittest.main()
