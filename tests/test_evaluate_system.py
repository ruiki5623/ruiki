"""Synthetic evaluator integration tests; never contact a real model server."""
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import evaluate_system as e

def fake_route(self,task,*,session=None,memory=None):
    if memory is not None:
        return {'reply':{'kind':'answer','text':'quạt mẫu 123'},'usage':None}
    if task.startswith('Chỉ trả lời đúng chuỗi: '):
        return {'reply':{'kind':'answer','text':task.split(': ',1)[1]},'usage':{'completion_tokens':4}}
    return {'reply':{'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':10,'pulses':2}}},'usage':None}

class SystemEvaluationTests(unittest.TestCase):
    def test_host_checks(self):
        result=e.host_checks()
        self.assertEqual(len(result),6)
        self.assertTrue(all(v=='PASS' for v in result.values()),result)

    def test_live_checks_mock(self):
        a=SimpleNamespace(port=8080,model='local',deadline=1)
        with patch.object(e.Router,'route',fake_route):
            report=e.live_checks(a)
        self.assertEqual(len(report),6)
        self.assertTrue(all(v=='PASS' for v in report.values()),report)

    def test_recall_preview_not_answer(self):
        a=SimpleNamespace(port=8080,model='local',deadline=1)
        def wrong(self,task,*,session=None,memory=None):
            if memory is not None: return {'reply':{'kind':'answer','text':'unknown'},'usage':None}
            return fake_route(self,task,session=session,memory=memory)
        with patch.object(e.Router,'route',wrong):
            report=e.live_checks(a)
        self.assertEqual(report['approved_recall_scope'],'PASS')
        self.assertEqual(report['approved_recall_answer'],'FAIL')

    def test_continuous_soak_mock(self):
        a=SimpleNamespace(port=8080,model='local',deadline=1,turns=100,gpu=False)
        with patch.object(e.Router,'route',fake_route),patch.object(e,'memory',return_value={}):
            result=e.soak(a)
        self.assertEqual(result['status'],'PASS')
        self.assertEqual(result['completed_turns'],100)
        self.assertEqual(result['max_history_pairs'],6)
        self.assertLessEqual(result['max_history_bytes'],4096)
        self.assertEqual(result['server_usage']['completion_tokens'],400)
        self.assertLessEqual(len(result['resource_samples']),11)

    def test_soak_stops_on_transport_error(self):
        a=SimpleNamespace(port=8080,model='local',deadline=1,turns=100,gpu=False)
        with patch.object(e.Router,'route',side_effect=ValueError('TRANSPORT')),patch.object(e,'memory',return_value={}):
            result=e.soak(a)
        self.assertEqual(result['status'],'FAIL')
        self.assertEqual(result['completed_turns'],0)
        self.assertEqual(result['failures'],{'TRANSPORT':1})

if __name__=='__main__':unittest.main()
