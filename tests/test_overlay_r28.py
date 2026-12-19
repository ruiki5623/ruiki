"""Run with RUIKI_UI_SMOKE=1 on a desktop for the real Tk interaction checks."""
from http.server import HTTPServer
import json
import os
import sys
import threading
import unittest
from unittest.mock import Mock

from ruiki.overlay_r28 import Companion, blocked_windows, exclusions, KEY
from ruiki.product_runtime import ProductRuntime
from test_chat import Handler


class OverlayTests(unittest.TestCase):
    def test_exact_names(self):
        names = exclusions(' Game.exe\nGAME.EXE\n  Ứng dụng.exe\n')
        self.assertEqual(names, {'game.exe', 'ứng dụng.exe'})
        self.assertNotIn('OtherGame.exe'.casefold(), names)
        self.assertFalse(exclusions(''))

    def test_invalid_names(self):
        for text in ('*game.exe', 'app', '.exe', 'a/b.exe', 'C:\\a.exe',
                     'a\x00.exe', '\n'.join(f'{i}.exe' for i in range(65))):
            with self.assertRaises(ValueError):
                exclusions(text)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows process snapshot')
    def test_windows_self_process(self):
        self.assertTrue(blocked_windows({os.path.basename(sys.executable).casefold()}))
        self.assertFalse(blocked_windows({'ruiki-fixture-never-running-51b35.exe'}))

    def test_product_router_uses_contextual_style_in_worker(self):
        with HTTPServer(('127.0.0.1', 0), Handler) as server:
            server.slow = False
            server.body = json.dumps({'choices': [{'finish_reason': 'stop',
                                      'message': {'content': 'fixture'}}]}).encode()
            thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
            thread.start()
            try:
                product = ProductRuntime(server.server_port, emotion='on')
                product.session.mood = 'cheerful'
                for task, expected in [('Tôi vừa thi trượt và đang buồn', 'concerned'),
                                       ('Toi vua thi truot', 'concerned'),
                                       ('Hôm qua mẹ tôi qua đời', 'concerned'),
                                       ('Xin chào', 'cheerful')]:
                    product.router.route(task, session=product.session)
                    system = server.received['messages'][0]['content']
                    self.assertIn('mood: '+expected+'.', system)
                    self.assertNotIn('tools', server.received)
                    self.assertEqual(product.session.mood, 'cheerful')
            finally:
                server.shutdown()
                thread.join()


@unittest.skipUnless(os.environ.get('RUIKI_UI_SMOKE') == '1', 'Tk display required')
class OverlayDesktopTests(unittest.TestCase):
    def release_tk(self):
        import gc
        self.pet = self.root = None
        gc.collect()

    def setUp(self):
        import tkinter as tk
        self.root = tk.Tk()
        self.root.geometry('350x200+380+120')
        self.open = Mock()
        self.blocked = Mock(return_value=False)
        self.pet = Companion(self.root, self.open, check=self.blocked)
        self.root.update()
        self.addCleanup(self.release_tk)
        self.addCleanup(self.root.destroy)
        self.addCleanup(self.pet.close)

    def tick(self):
        self.root.after_cancel(self.pet.timer)
        self.pet._tick()
        self.root.update()

    def test_hide_restore_failure_stop(self):
        pet = self.pet
        self.assertIsNone(pet.window)
        self.blocked.return_value = True
        pet.start('game.exe')
        self.root.update()
        self.assertFalse(pet.window.winfo_ismapped())
        self.blocked.return_value = False
        self.tick()
        self.assertTrue(pet.window.winfo_ismapped())
        self.assertTrue(pet.window.overrideredirect())
        if sys.platform == 'win32':
            self.assertTrue(pet.window.attributes('-topmost'))
            self.assertEqual(str(pet.window.attributes('-transparentcolor')).lower(), KEY)
        self.blocked.side_effect = OSError('unavailable')
        self.tick()
        self.assertFalse(pet.window.winfo_ismapped())
        self.blocked.side_effect = None
        self.tick()
        self.assertTrue(pet.window.winfo_ismapped())
        self.blocked.return_value = True
        self.tick()
        self.assertFalse(pet.window.winfo_ismapped())
        pet.stop()
        self.assertIsNone(pet.timer)
        self.open.assert_not_called()

    def test_policy_retained_without_overlay(self):
        pet = self.pet
        pet.configure_exclusions('game.exe')
        self.assertFalse(pet.enabled)
        self.assertIsNone(pet.window)
        self.blocked.return_value=True
        self.assertEqual(pet.block_reason(),'EXCLUDED_PROCESS')
        pet.stop()
        self.assertEqual(pet.block_reason(),'EXCLUDED_PROCESS')
        self.blocked.side_effect=OSError('snapshot')
        self.assertEqual(pet.block_reason(),'PROCESS_SNAPSHOT_UNAVAILABLE')
        pet.configure_exclusions('')
        self.assertIsNone(pet.block_reason())

    def test_drag_click_open_and_right_click_stop(self):
        pet = self.pet
        pet.start('')
        self.root.update()
        self.blocked.assert_not_called()
        canvas = pet.canvas
        before = pet.window.winfo_x()
        canvas.event_generate('<ButtonPress-1>', x=90, y=90)
        canvas.event_generate('<B1-Motion>', x=130, y=100)
        self.root.update()
        canvas.event_generate('<ButtonRelease-1>', x=90, y=90)
        self.assertGreater(pet.window.winfo_x(), before)
        self.open.assert_not_called()
        for mode in ('ready', 'busy', 'quiet', 'happy', 'review'):
            pet.state(mode)
            self.assertGreater(len(canvas.find_all()), 10)
        canvas.event_generate('<ButtonPress-1>', x=90, y=90)
        canvas.event_generate('<ButtonRelease-1>', x=90, y=90)
        self.open.assert_called_once_with()
        canvas.event_generate('<Button-3>', x=90, y=90)
        self.root.update()
        self.assertFalse(pet.window.winfo_ismapped())
        self.assertIsNone(pet.timer)

    def test_settings_and_no_duplicate_timer(self):
        pet = self.pet
        pet.settings()
        self.root.update()
        editor = pet.editor
        pet.settings()
        self.assertIs(editor, pet.editor)
        pet.start('')
        old = pet.timer
        pet.start('')
        self.assertNotIn(old, self.root.tk.call('after', 'info'))
        with self.assertRaises(ValueError):
            pet.start('*.exe')
        self.assertTrue(pet.enabled)
        pet.stop()
        self.assertFalse(pet.enabled)
