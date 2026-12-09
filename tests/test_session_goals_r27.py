"""Numeric goal assessment and freshness; synthetic owner reports only."""
import io
from unittest import TestCase,mock
from ruiki import chat
from ruiki.session_knowledge_r27 import SessionKnowledge
from ruiki.session_goals_r27 import declare,observe,assess


def group(k):
    return assess(k,'fan')['groups'][0]


class SessionGoalTests(TestCase):
    def test_missing_violation_and_boundary(self):
        k=SessionKnowledge()
        declare(k,'fan.temp','< 35 °C')
        self.assertEqual(group(k)['state'],'UNKNOWN')
        observe(k,'fan.temp','38 °C')
        self.assertEqual(group(k)['state'],'VIOLATED_REPORTED')
        observe(k,'fan.temp','35 °C')
        self.assertEqual(group(k)['state'],'VIOLATED_REPORTED')
        observe(k,'fan.temp','34.9 °C')
        self.assertEqual(group(k)['state'],'MET_REPORTED')
        self.assertFalse(group(k)['completion_verified'])

    def test_all_criteria_and_unknown(self):
        k=SessionKnowledge()
        declare(k,'fan.temp','<= 35 °C')
        declare(k,'fan.noise','<= 40 dB')
        observe(k,'fan.temp','35 °C')
        self.assertEqual(group(k)['state'],'UNKNOWN')
        observe(k,'fan.noise','45 dB')
        self.assertEqual(group(k)['state'],'VIOLATED_REPORTED')
        self.assertEqual(group(k)['matched'],1)
        observe(k,'fan.noise','39 dB')
        self.assertEqual(group(k)['state'],'MET_REPORTED')
        self.assertEqual(group(k)['total'],2)

    def test_revised_criterion_requires_new_report_even_same_value(self):
        k=SessionKnowledge()
        declare(k,'fan.temp','<= 35 °C')
        obs=observe(k,'fan.temp','34 °C')
        declare(k,'fan.temp','<= 33 °C')
        self.assertEqual(group(k)['criteria'][0]['reason'],'OBSERVATION_PREDATES_CRITERION')
        newer=observe(k,'fan.temp','34 °C')
        self.assertGreater(newer['revision'],obs['revision'])
        self.assertEqual(group(k)['state'],'VIOLATED_REPORTED')

    def test_units_and_invalid_input_no_write(self):
        k=SessionKnowledge()
        declare(k,'fan.temp','<= 35 °C')
        for bad in ('95 °F','NaN °C','1e2 °C','34,5 °C','+inf °C'):
            before=k.facts()
            with self.assertRaises(ValueError): observe(k,'fan.temp',bad)
            self.assertEqual(k.facts(),before)
        with self.assertRaises(ValueError): declare(k,'fan.temp','!= 35 °C')
        with self.assertRaises(ValueError): observe(k,'fan.other','12 V')
        self.assertEqual(group(k)['state'],'UNKNOWN')

    def test_manual_slots_are_not_independent_evidence(self):
        k=SessionKnowledge()
        declare(k,'fan.temp','<= 35 °C')
        k.set_fact('fan.obs.temp','fake')
        self.assertEqual(group(k)['criteria'][0]['reason'],'INVALID_REPORTED_SLOT')
        k.set_fact('fan.obs.temp','95 °F')
        self.assertEqual(group(k)['criteria'][0]['reason'],'UNIT_MISMATCH')
        k.forget('fan.goal.temp')
        self.assertEqual(assess(k)['state'],'NO_CRITERIA')
        self.assertFalse(assess(k)['external_truth_verified'])

    def test_shell_no_model_and_reset(self):
        s=chat.Session(structured=True,adaptive_context=True)
        router=mock.Mock(adaptive=True,conversation_preview=True)
        out=io.StringIO()
        chat.shell(router,io.StringIO('/goal fan.temp < 35 °C\n/observe fan.temp 38 °C\n/goals fan\n/reset\n/goals\nquit\n'),
                   out,session=s,grounded_calculations=True)
        self.assertIn('VIOLATED_REPORTED',out.getvalue())
        self.assertIn('NO_CRITERIA',out.getvalue())
        router.route.assert_not_called()
        router.propose_facts.assert_not_called()

    def test_namespace_selection_keeps_goal_and_observation(self):
        k=SessionKnowledge()
        declare(k,'fan.temp','<= 35 °C')
        observe(k,'fan.temp','34 °C')
        k.set_fact('printer.model','PX-12')
        _,data=k.adaptive_select('fan temp',[])
        self.assertEqual({r['key'] for r in data['facts']},{'fan.goal.temp','fan.obs.temp'})
