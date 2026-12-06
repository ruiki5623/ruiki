"""R25d replay contract tests without a model download or inference."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace as Namespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import replay_e01 as r

class ReplayTests(unittest.TestCase):
    def test_original_fixture_and_distinct_report_directories(self):
        self.assertEqual(r.fixture_digest(),r.E01_FIXTURE)
        out=Path('synthetic-report')
        plan=r.plan(8080,out)
        self.assertEqual([x[0] for x in plan],['host','ai-1','ai-2','system'])
        for name,args,_,_ in plan:
            self.assertEqual(args[args.index('--report-dir')+1],str(out/name))
        for _,args,_,_ in plan[1:3]:
            self.assertEqual(args[args.index('--repeat')+1],'1')
            self.assertEqual(args[args.index('--profile')+1],'quick')

    def test_failed_evaluation_is_preserved_not_reclassified_as_success(self):
        with TemporaryDirectory() as td:
            out=Path(td);path=out/'ai-1';path.mkdir()
            (path/'latest.json').write_text(json.dumps({'status':'FAIL','source_stable':True}))
            with patch.object(r.subprocess,'run',return_value=Namespace(returncode=1)):
                result=r.stage(r.plan(8080,out)[1],out)
            self.assertEqual(result['status'],'FAIL')
            self.assertEqual(result['exit_code'],1)
            self.assertEqual(len(result['report_sha256']),64)

    def test_missing_report_rejected(self):
        with TemporaryDirectory() as td:
            with patch.object(r.subprocess,'run',return_value=Namespace(returncode=0)):
                with self.assertRaisesRegex(ValueError,'STAGE_FAILED'):
                    r.stage(r.plan(8080,Path(td))[1],Path(td))

if __name__=='__main__':unittest.main()
