"""R25d metadata contract tests; no real server or external network."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import evaluate_ai as e
from scripts import verify as v


class MetadataTests(unittest.TestCase):
    def test_archive_does_not_claim_git_commit_and_core_hash_is_scoped(self):
        with TemporaryDirectory() as d:
            root=Path(d); (root/'ruiki').mkdir(); core=root/'ruiki'/'sample.py'
            core.write_text('x=1',encoding='utf-8')
            with patch.object(v,'ROOT',root):
                first=v.source_identity()
                self.assertIsNone(first['git_commit'])
                self.assertIsNone(first['git_tracked_dirty'])
                self.assertEqual(first['git_status'],'NO_CHECKOUT_METADATA')
                (root/'notes.txt').write_text('unrelated',encoding='utf-8')
                self.assertEqual(first['core_sha256'],v.source_identity()['core_sha256'])
                core.write_text('x=2',encoding='utf-8')
                self.assertNotEqual(first['core_sha256'],v.source_identity()['core_sha256'])

    def test_checkout_metadata_reports_commit_and_tracked_dirty(self):
        with TemporaryDirectory() as d:
            root=Path(d); (root/'.git').mkdir()
            with patch.object(v,'ROOT',root),patch.object(v.subprocess,'run',side_effect=[
                    SimpleNamespace(stdout=str(root)+'\n'),
                    SimpleNamespace(stdout='a'*40+'\n'),
                    SimpleNamespace(stdout=' M ruiki/core.py\n')]):
                actual=v.source_identity()
            self.assertEqual(actual['git_commit'],'a'*40)
            self.assertTrue(actual['git_tracked_dirty'])
            self.assertEqual(actual['git_status'],'CHECKOUT_REPORTED')

    def test_turn_counts_and_timing_range(self):
        case=('TEST-01','instruction','off',[('one','answer','OK',None),('two','answer','OK',None)])
        good={'kind':'answer','text':'OK'}
        with TemporaryDirectory() as d:
            a=SimpleNamespace(profile='quick',repeat=2,target='raw',port=8080,model='local',
                              deadline=1,review=False,report_dir=Path(d))
            with patch.object(e,'CASES',[case]),patch.object(e,'raw_request',side_effect=[good,ValueError('HTTP'),good,good]):
                result=e.run(a)['targets']['raw']
        self.assertEqual(result['scenario_count'],1)
        self.assertEqual(result['planned_turns'],4)
        self.assertEqual(result['attempted_turns'],4)
        self.assertEqual(result['scored_turns'],3)
        self.assertEqual(result['errors'],1)
        self.assertEqual(result['objective'],{'PASS':3})
        self.assertEqual(result['status'],'FAIL')
        self.assertLessEqual(result['cases'][0]['latency_ms']['min'],result['cases'][0]['latency_ms']['max'])


if __name__=='__main__': unittest.main()
