import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('r24',Path(__file__).resolve().parents[1]/'benchmarks/r24.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)


class Tests(unittest.TestCase):
    def test_sqlite(self):
        self.assertTrue(b.sqlite_checks()['fts5'])
        self.assertTrue(b.sqlite_checks()['serialize_roundtrip'])
    def test_smoke(self):
        with patch.object(b,'Router',side_effect=AssertionError('model invoked')):
            result=b.smoke(3)
        self.assertEqual(result['status'],'ok')
        self.assertEqual(set(result['timings']),{'scale','rpm','memory'})
        self.assertEqual(result['timings']['scale']['samples'],3)
    def test_rounds(self):
        for n in (True,0,201):
            with self.assertRaisesRegex(ValueError,'ROUNDS'):b.smoke(n)
    def test_gpu_absent(self):
        with patch.object(b.shutil,'which',return_value=None):
            self.assertEqual(b.gpu(),{'status':'unavailable'})
    def test_model(self):
        with patch.object(b,'Router') as router:
            router.return_value.route.return_value={'reply':{'kind':'answer','text':'test'},'usage':{'total_tokens':12}}
            result=b.model_probe(8080,'local',30)
        self.assertEqual(result['status'],'ok');self.assertFalse(result['quality_evaluated'])
        self.assertNotIn('text',result)
    def test_model_error(self):
        with patch.object(b,'Router',side_effect=ValueError('test')):
            self.assertEqual(b.model_probe(8080,'local',30)['status'],'error')
