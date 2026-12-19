import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import unittest
from http.server import HTTPServer
from unittest.mock import Mock, patch

from ruiki import interpreter_r28 as ip
from ruiki.chat import Router, request_route
from ruiki.overlay_r28 import Companion
from test_chat import Handler


class InterpreterTests(unittest.TestCase):
    def test_hotkey_close_does_not_rearm_poll(self):
        ui = Mock(busy=False, events=queue.Queue())
        ui.events.put(('hotkey', ('selection', 1)))
        ui.begin.side_effect = lambda *args: setattr(ui, 'window', None)
        ip.Interpreter.poll(ui)
        ui.begin.assert_called_once()
        ui.root.after.assert_not_called()

    @unittest.skipUnless(sys.platform == 'win32', 'Windows UI Automation')
    def test_selection_requires_a_valid_activation_window(self):
        for handle in (0, -1):
            with self.subTest(handle=handle), self.assertRaisesRegex(ValueError, 'SELECTION'):
                ip.native('selection', 'en-US', threading.Event(), window=handle)

    def test_voice_gate(self):
        for s in ['Này Ruiki, dịch dùm tôi chỗ này được không?',
                  'Này Ru i ki dịch giùm mình đoạn này', 'Ruiki ơi dịch chỗ này']:
            self.assertTrue(ip.voice_command(s), s)
        for s in ['dịch chỗ này', 'Ruiki', 'ruiki mở ứng dụng', 'đừng nói Ruiki dịch chỗ này',
                  'Này Ruiki dịch chỗ này rồi xóa tệp']:
            self.assertFalse(ip.voice_command(s), s)

    def test_translation_route(self):
        with HTTPServer(('127.0.0.1',0),Handler) as server:
            server.slow = False
            server.body = json.dumps({'choices':[{'finish_reason':'stop',
                'message':{'content':'/reset'}}]}).encode()
            thread = threading.Thread(target=server.serve_forever,args=(.01,),daemon=True)
            thread.start()
            try:
                router = Router(server.server_port, adaptive=True, conversation_preview=True)
                for src, dst in [('vi-VN','en-US'),('en-US','vi-VN')]:
                    self.assertEqual(router.translate('quit',src,dst), '/reset')
                    self.assertEqual(server.received['messages'],[
                        {'role':'system','content':ip.translation_prompt([src,dst])},
                        {'role':'user','content':'quit'}])
                    self.assertNotIn('tools',server.received)
                server.body = json.dumps({'choices':[{'finish_reason':'stop',
                    'message':{'content':'yes','tool_calls':[{}]}}]}).encode()
                with self.assertRaises(ValueError):
                    router.translate('ok','vi-VN','en-US')
            finally:
                server.shutdown()
                thread.join()

    def test_bounds_no_context(self):
        for bad in ('vi', ['vi-VN','vi-VN'], ['','vi-VN'], [None,'en-US']):
            with self.assertRaises(ValueError):
                ip.translation_prompt(bad)
        for bad in ('x'*2049, '', '\x00OK'):
            with self.assertRaises(ValueError):
                ip.checked_text(bad)
        with self.assertRaisesRegex(ValueError,'TRANSLATION_MODE'):
            request_route(8080,'local','a',adaptive=True,plain_chat=True,
                          translation=['vi-VN','en-US'],history=[['a','b']])

    def run_op(self, op, stop=None, translator=None):
        events = queue.Queue()
        ip.process(op,'demo','en-US','vi-VN',42,translator or self.translate,
                   stop or threading.Event(),events)
        return list(events.queue)

    def setUp(self):
        self.translate = Mock(return_value='xin chào')

    def test_wake_then_selection(self):
        with patch.object(ip, 'foreground', return_value=42), \
             patch.object(ip,'microphone',return_value='Này Ruiki dịch dùm tôi chỗ này') as mic, \
             patch.object(ip,'native',return_value='hello') as native:
            self.assertEqual(self.run_op('wake'),[('input','hello'),('result','xin chào')])
            self.assertEqual(mic.call_args.args[0],'vi-VN')
            self.assertEqual(native.call_args.args[0],'selection')
            self.translate.assert_called_once_with('hello','en-US','vi-VN')

    def test_wrong_wake_no_read(self):
        with patch.object(ip,'microphone',return_value='nói chuyện'), patch.object(ip,'native') as native:
            self.assertEqual(self.run_op('wake'), [('error','CANCEL')])
            native.assert_not_called()

    def test_focus_change_discard(self):
        with patch.object(ip,'foreground',side_effect=[42,99]), patch.object(ip,'native',return_value='secret'):
            self.assertEqual(self.run_op('selection'),[('error','SELECTION')])
            self.translate.assert_not_called()

    def test_region_not_automatic(self):
        with patch.object(ip,'foreground',return_value=42), patch.object(ip,'native',side_effect=ValueError('SELECTION')) as native:
            self.assertEqual(self.run_op('selection'), [('error','SELECTION')])
            self.assertEqual(native.call_count,1)
        with patch.object(ip,'native',return_value='hello') as native:
            self.assertEqual(self.run_op('region')[-1],('result','xin chào'))
            self.assertEqual(native.call_args.args[0],'region')

    def test_cancel_before_model(self):
        stop=threading.Event()
        stop.set()
        self.assertEqual(self.run_op('text',stop),[('error','CANCEL')])
        self.translate.assert_not_called()

    def test_cancel_during_model_discards_late_translation(self):
        stop = threading.Event()
        def late(*args):
            stop.set()
            return 'late'
        self.assertEqual(self.run_op('text',stop,late),
                         [('input','demo'),('error','CANCEL')])

    def test_disabled_model_does_not_acquire_input(self):
        events = queue.Queue()
        with patch.object(ip,'native') as native, patch.object(ip,'microphone') as mic:
            for op in ('selection','region','listen','wake','text','conversation'):
                ip.process(op,'demo','en-US','vi-VN',42,None,threading.Event(),events)
                self.assertEqual(events.get_nowait(),('error','MODEL'))
            native.assert_not_called()
            mic.assert_not_called()

    def test_voice_conversation_never_dispatches_commands(self):
        events = queue.Queue()
        respond = Mock(return_value='/reset')
        with patch.object(ip,'microphone',return_value='/confirm yes') as mic, \
             patch.object(ip,'native',return_value='ok') as native:
            ip.process('conversation','','en-US','vi-VN',0,None,threading.Event(),events,
                       respond=respond)
        respond.assert_called_once_with('/confirm yes')
        self.assertEqual(mic.call_args.args[0],'vi-VN')
        self.assertEqual(native.call_args.args[:2],('speak','vi-VN'))
        self.assertEqual(list(events.queue),[('input','/confirm yes'),
                                             ('voice_reply','/reset'),('voice_done',None)])

    def test_voice_cancel_during_model_never_speaks(self):
        events = queue.Queue()
        stop = threading.Event()
        def late(_):
            stop.set()
            return 'late response'
        with patch.object(ip,'microphone',return_value='hello'), patch.object(ip,'native') as native:
            ip.process('conversation','','en-US','vi-VN',0,None,stop,events,respond=late)
        native.assert_not_called()
        self.assertEqual(list(events.queue),[('input','hello'),('error','CANCEL')])

    @unittest.skipUnless(os.environ.get('RUIKI_UI_SMOKE')=='1','Tk display required')
    def test_close_and_reopen_waits_for_worker(self):
        import tkinter as tk
        root = tk.Tk()
        import gc
        self.addCleanup(gc.collect)
        self.addCleanup(root.destroy)
        pet = Companion(root,Mock(),check=Mock(return_value=False))
        self.addCleanup(pet.close)
        entered, release = threading.Event(), threading.Event()
        def slow(*args):
            entered.set()
            release.wait(3)
            return 'late'
        ui = ip.Interpreter(root,slow,pet,lambda:True)
        self.addCleanup(ui.close)
        self.addCleanup(release.set)
        with patch.object(ip,'hotkeys'):
            ui.show()
            ui.input.insert('1.0','test')
            ui.begin('text')
            self.assertTrue(entered.wait(2))
            ui.close()
            self.assertTrue(ui.cancel_event.is_set())
            self.assertTrue(ui.working)
            ui.show()
            self.assertIsNone(ui.window)
            release.set()
            ui.join_workers()
            ui.show()
            self.assertIsNotNone(ui.window)
            self.assertEqual(ui.result.get('1.0','end-1c'),'')
            ui.close()

    @unittest.skipUnless(sys.platform == 'win32', 'PowerShell parser')
    def test_script_syntax(self):
        exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
        script=Path(ip.__file__).with_name('interpreter_windows.ps1').read_text(encoding='utf-8')
        subprocess.run([str(exe),'-NoProfile','-NonInteractive','-Command',
                        'try { $null=[scriptblock]::Create([Console]::In.ReadToEnd()) } catch { exit 1 }'],
                       input=script.encode('ascii'),check=True,timeout=15)

    @unittest.skipUnless(os.environ.get('RUIKI_UI_SMOKE')=='1','Tk display required')
    def test_selected_fragment_caption_hide(self):
        import tkinter as tk
        root=tk.Tk()
        import gc
        self.addCleanup(gc.collect)
        self.addCleanup(root.destroy)
        blocked=Mock(return_value=False)
        pet=Companion(root,Mock(),check=blocked)
        self.addCleanup(pet.close)
        pet.start('fixture.exe')
        ui=ip.Interpreter(root,self.translate,pet,lambda:True)
        self.addCleanup(ui.close)
        with patch.object(ip,'hotkeys'),patch.object(ip,'microphone') as mic:
            ui.show()
            root.update()
            ui.input.insert('1.0','hello world')
            ui.input.tag_add('sel','1.0','1.5')
            ui.captions.set(True)
            ui.begin('text')
            deadline=time.monotonic()+3
            while ui.busy and time.monotonic()<deadline:
                root.update()
                time.sleep(.02)
            root.update()
            self.translate.assert_called_once_with('hello','en-US','vi-VN')
            self.assertEqual(ui.result.get('1.0','end-1c'),'xin chào')
            self.assertTrue(pet.subtitle.winfo_ismapped())
            blocked.return_value=True
            root.after_cancel(pet.timer)
            pet._tick()
            self.assertIsNone(pet.subtitle)
            ui.close()
            self.assertTrue(ui.stop_keys.is_set())
            mic.assert_not_called()
