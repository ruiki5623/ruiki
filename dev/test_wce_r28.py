import unittest
from dev.wce_r28 import SCHEMA, GIB, compare, probe


class WCETests(unittest.TestCase):
    def setUp(self):
        self.source=dict(schema=SCHEMA,system="Linux",python="3.13.4",fts5=True,tk="8.6")
        self.target=dict(schema=SCHEMA,system="Windows",python="3.13.4",fts5=True,tk="8.6",
                         process_snapshot=True,hotkeys=True,idle_monitor=True,
                         powershell=True,uia=True,ocr_languages=["en-US"],
                         stt_languages=["en-US"],tts_languages=["en-US"],
                         vosk_languages=[],available_ram_bytes=12*GIB,free_vram_bytes=6*GIB)
    def test_different_os_not_equivalent(self):
        report=compare(self.source,self.target)
        self.assertEqual(report["acceptance"],"NOT_ASSESSED")
        self.assertFalse(report["comparison"]["system_match"])
        finding=report["findings"]
        self.assertEqual(finding["core"]["status"],"PREDICTED_COMPATIBLE")
        self.assertEqual(finding["hotkeys"]["status"],"CONDITIONAL")
        self.assertEqual(finding["ocr"]["status"],"INCOMPATIBLE")
        self.assertTrue(all(not r["workflow_verified"] for r in finding.values()))
    def test_architecture_alias_and_python_patch_distinction(self):
        self.source["architecture"]="x86_64"
        self.target["architecture"]="AMD64"
        self.target["python"]="3.13.17"
        result=compare(self.source,self.target)["comparison"]
        self.assertTrue(result["architecture_match"])
        self.assertTrue(result["python_family_match"])
        self.assertFalse(result["python_match"])
        self.source.pop("architecture")
        self.assertFalse(compare(self.source,self.target)["comparison"]["architecture_match"])

    def test_missing_telemetry_not_pass(self):
        self.target["free_vram_bytes"]=None
        self.target["uia"]=None
        self.assertEqual(compare(self.source,self.target)["findings"]["owned_gpu_model"]["status"],"UNKNOWN")
        self.assertEqual(compare(self.source,self.target)["findings"]["selection"]["status"],"UNKNOWN")
    def test_below_gate(self):
        self.target["free_vram_bytes"]=4*GIB
        self.assertEqual(compare(self.source,self.target)["findings"]["owned_gpu_model"]["status"],"INCOMPATIBLE")
    def test_language_choice_and_vosk(self):
        self.target["vosk_languages"]=["vi-VN"]
        findings=compare(self.source,self.target)["findings"]
        self.assertEqual(findings["stt"]["status"],"CONDITIONAL")
        self.assertEqual(findings["tts"]["status"],"INCOMPATIBLE")
        self.assertEqual(compare(self.source,self.target,language="en-US")["findings"]["ocr"]["status"],"CONDITIONAL")
    def test_probe_no_hardware_by_default(self):
        data=probe()
        self.assertEqual(data["schema"],SCHEMA)
        self.assertIsNone(data["free_vram_bytes"])
        self.assertIsNone(data["stt_languages"])


if __name__=="__main__":
    unittest.main()


class DatabaseLifetimeTests(unittest.TestCase):
    def test_probe_closes_database_even_on_error(self):
        from unittest.mock import patch
        from dev import wce_r28
        import sqlite3

        for fail in (False, True):
            with self.subTest(fail=fail), patch.object(wce_r28.sqlite3, "connect") as connect:
                db = connect.return_value
                if fail:
                    db.execute.side_effect = sqlite3.OperationalError("FTS5 unavailable")
                else:
                    db.execute.return_value.fetchone.return_value = (1,)
                self.assertEqual(wce_r28.fts5(), not fail)
                db.close.assert_called_once_with()
