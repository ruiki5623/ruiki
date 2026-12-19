import io
import json
import sys
from pathlib import Path
from unittest import TestCase, mock, skipUnless
from threading import Event
from ruiki import product, product_diagnostics_r28 as diag
from ruiki.interpreter_r28 import native


class DiagnosticTests(TestCase):
    def test_diagnose_no_runtime_or_model_start(self):
        out=io.StringIO()
        with mock.patch.object(product.sys,'argv',['ruiki.product','--diagnose']), \
                mock.patch.object(diag,'report',return_value={'status':'OBSERVED_ONLY'}) as report, \
                mock.patch.object(product,'ProductRuntime') as runtime, \
                mock.patch.object(product,'owned_model') as model, \
                mock.patch('sys.stdout',out):
            self.assertEqual(product.main(),0)
            runtime.assert_not_called()
            model.assert_not_called()
            report.assert_called_once_with(8080,product.BASELINE,verify_baseline=False)
        self.assertEqual(json.loads(out.getvalue())['status'],'OBSERVED_ONLY')

    def test_inventory_distinguishes_absent_from_unknown(self):
        with mock.patch.object(diag.sys,'platform','win32'), \
                mock.patch.object(diag,'native',return_value='{"uia":true,"ocr":false,"stt":null,"tts":true}'):
            self.assertEqual(diag.inventory('vi-VN'),{'uia':'DETECTED','ocr':'MISSING','stt':'UNKNOWN','tts':'DETECTED'})
        with mock.patch.object(diag.sys,'platform','win32'), \
                mock.patch.object(diag,'native',side_effect=ValueError('TIMEOUT')):
            self.assertEqual(set(diag.inventory('vi-VN').values()),{'UNKNOWN'})

    def test_missing_baseline_not_claimed_verified(self):
        self.assertEqual(diag.baseline_observed(Path('not-inspected'),False)['status'],'NOT_CHECKED')
        self.assertEqual(diag.baseline_observed(Path('not-inspected'),True)['status'],'NOT_VERIFIED')

    def test_report_remains_observation(self):
        with mock.patch.object(diag,'inventory',return_value={'stt':'MISSING'}), \
                mock.patch.object(diag,'resources_observed',return_value={'owned_gpu_headroom':'UNKNOWN'}), \
                mock.patch.object(diag,'health_report',return_value={'status':'UNAVAILABLE'}):
            data=diag.report(8080,Path('not-inspected'))
        self.assertEqual(data['acceptance'],'NOT_ASSESSED')
        self.assertEqual(data['core']['sqlite_fts5'],True)
        self.assertEqual(data['baseline']['status'],'NOT_CHECKED')
        self.assertEqual(data['languages']['vi-VN']['vosk']['model_verified'],False)

    @skipUnless(sys.platform=='win32','Windows native capability inventory')
    def test_actual_inventory_envelope(self):
        data=json.loads(native('inventory','en-US',Event()))
        self.assertEqual(set(data),{'uia','ocr','stt','tts'})
        self.assertTrue(all(v is None or type(v) is bool for v in data.values()))
