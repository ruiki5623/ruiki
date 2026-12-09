"""Synthetic evaluator tests; no real model calls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from scripts import evaluate_language_r27 as e


def response(text):
    return {'reply':{'kind':'answer','text':text},'usage':None}


class LanguageEvaluationTests(TestCase):
    def test_all_attempts_retained(self):
        router=mock.Mock()
        router.route.side_effect=[response('first'),ValueError('JSON'),response('B')]
        case=('T','test',['a','b','c'],'Exact B','B')
        result=e.run_case(router,case,'structured')
        self.assertEqual(len(result['turns']),3)
        self.assertEqual(result['processing_failures'],1)
        self.assertTrue(result['exact_final_pass'])
        self.assertIsNone(result['turns'][1]['answer'])
        self.assertEqual(router.route.call_count,3)

    def test_exact_not_stripped(self):
        router=mock.Mock()
        router.route.return_value=response(' B ')
        self.assertFalse(e.run_case(router,('T','test',['a'],'Exact B','B'),'plain')['exact_final_pass'])

    def test_paired_packets_bound_and_blind(self):
        router=mock.Mock()
        router.route.return_value=response('fixture')
        with mock.patch('builtins.print'):
            packets,metrics,warmup=e.packets_and_metrics(router)
        self.assertEqual(len(packets),24)
        self.assertEqual(len(warmup),2)
        self.assertEqual(len({p['review_id'] for p in packets}),24)
        for p in packets:
            self.assertNotIn('arm',p)
            self.assertNotIn('usage',p)
            self.assertEqual(e.digest({k:v for k,v in p.items() if k!='packet_sha256'}),p['packet_sha256'])
        by={}
        for m in metrics:
            by.setdefault(m['case'],set()).add(m['arm'])
        self.assertEqual(len(by),12)
        self.assertTrue(all(v==set(e.ARMS) for v in by.values()))
        self.assertEqual(router.route.call_count,2*sum(len(c[2]) for c in e.CASES)+2)

    def test_report_replacement(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'review.json'
            e.write_report(path,{'v':1})
            e.write_report(path,{'v':2})
            self.assertEqual(path.read_bytes(),b'{"v":2}\n')
            self.assertEqual(list(Path(tmp).iterdir()),[path])
