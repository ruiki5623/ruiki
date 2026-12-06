import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from scripts.install import install, recommend, GIB


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.parent=Path(self.tmp.name); self.root=self.parent/'Ruiki'; self.model=self.parent/'fixture.gguf'
        self.model.write_bytes(b'GGUFsynthetic-not-a-real-model')
        self.digest=hashlib.sha256(self.model.read_bytes()).hexdigest()
    def tearDown(self): self.tmp.cleanup()
    def test_recommend(self):
        self.assertEqual(recommend({'available_ram_bytes':32*GIB,'free_vram_bytes':8*GIB})['profile'],'balanced')
        self.assertEqual(recommend({'available_ram_bytes':12*GIB,'free_vram_bytes':None})['backend'],'cpu_candidate')
        self.assertIsNone(recommend({'available_ram_bytes':None,'free_vram_bytes':8*GIB})['profile'])
    def test_plan(self):
        r=install(self.root,'custom',self.model,self.digest)
        self.assertFalse(self.root.exists()); self.assertEqual(r['model'],'models/selected.gguf')
    def test_existing(self):
        self.root.mkdir(); marker=self.root/'keep';marker.write_text('keep')
        with self.assertRaisesRegex(ValueError,'NEW_ROOT_REQUIRED'):install(self.root,apply=True)
        self.assertEqual(marker.read_text(),'keep')
    def test_bad_digest(self):
        with self.assertRaisesRegex(ValueError,'MODEL_HASH'): install(self.root,'custom',self.model,'0'*64,apply=True)
        self.assertEqual(list(self.root.iterdir()),[]); self.assertTrue(self.model.exists())
    def test_bad_header(self):
        self.model.write_bytes(b'not a model')
        with self.assertRaisesRegex(ValueError,'MODEL_HEADER'):install(self.root,'custom',self.model,self.digest,apply=True)
        self.assertFalse(self.root.exists())
    def test_disk(self):
        with patch('scripts.install.shutil.disk_usage') as d:
            d.return_value.free=0
            with self.assertRaisesRegex(ValueError,'DISK_SPACE'):install(self.root,apply=True)
        self.assertFalse(self.root.exists())
    def test_failed_bootstrap_cleanup(self):
        with patch('scripts.install.subprocess.run') as run, patch('scripts.install.resources', return_value={'available_ram_bytes':12*GIB,'free_vram_bytes':None}):
            run.return_value.returncode=1
            with self.assertRaisesRegex(ValueError,'BOOTSTRAP_FAILED'):install(self.root,'custom',self.model,self.digest,apply=True)
        self.assertTrue(self.model.exists());self.assertFalse(any(self.root.glob('.install-*')))
        self.assertFalse((self.root/'models/selected.gguf').exists())
    def test_fresh_install(self):
        r=install(self.root,'custom',self.model,self.digest,apply=True)
        self.assertEqual(r['status'],'ok'); self.assertTrue(r['scratch_cleaned'])
        self.assertEqual((self.root/'models/selected.gguf').read_bytes(),self.model.read_bytes())
        self.assertTrue(self.model.exists());self.assertTrue((self.root/'data').is_dir())
        self.assertFalse(any(self.root.glob('.install-*')))
        self.assertEqual(json.loads((self.root/'config/install.json').read_text())['runtime_validated'],False)
