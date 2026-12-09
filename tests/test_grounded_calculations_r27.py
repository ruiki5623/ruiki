"""Synthetic lexical provenance tests for opt-in calculation confirmation."""
import io
from unittest import TestCase, mock
from ruiki import chat

RPM = {'goal':'rpm','inputs':{'frequency':10,'pulses':2}}
SCALE = {'goal':'scale','inputs':{'length':7.5,'factor':3}}


class GroundedCalculationTests(TestCase):
    def test_exact_source_fields(self):
        task='Tính RPM với 10.0 Hz, 2 xung/vòng'
        fields=chat.grounded_fields(task,RPM)
        self.assertEqual([r['field'] for r in fields],['frequency','pulses'])
        self.assertEqual([r['unit'] for r in fields],['hz','ppr'])
        self.assertEqual([task[r['span'][0]:r['span'][1]] for r in fields],['10.0','2'])
        self.assertEqual([r['literal'] for r in chat.grounded_fields(
            'Tính chiều dài sau khi nhân tỷ lệ: 7.5 mm, hệ số 3',SCALE)],['7.5','3'])
        self.assertEqual(len(chat.grounded_fields('Calculate rpm with 10 Hz, 2 pulses/rev',RPM)),2)

    def test_invented_or_swapped_values_rejected(self):
        task='Tính RPM với 10 Hz, 2 xung/vòng'
        for values in ({'frequency':10,'pulses':3},{'frequency':2,'pulses':10}):
            with self.assertRaisesRegex(ValueError,'GROUNDING_VALUE_MISMATCH'):
                chat.grounded_fields(task,{'goal':'rpm','inputs':values})
        with self.assertRaisesRegex(ValueError,'GROUNDING_GOAL_MISMATCH'):
            chat.grounded_fields(task,SCALE)

    def test_ambiguity_units_and_history_not_bound(self):
        for task in ('Tính RPM','Tính RPM với 10 Hz','Tính RPM với 10 kHz, 2 xung/vòng',
                     'Tính RPM với 10 Hz, 2 xung/vòng hay 4?',
                     'Không tính RPM với 10 Hz, 2 xung/vòng',
                     'Tính RPM với 10,0 Hz, 2 xung/vòng',
                     'Tính RPM với -10 Hz, 2 xung/vòng',
                     'Tính RPM với 10 Hz, 2 xung/vòng. Đây chỉ là ví dụ',
                     'Dùng dữ kiện cũ'):
            with self.subTest(task=task),self.assertRaisesRegex(ValueError,'GROUNDING_UNSUPPORTED'):
                chat.grounded_fields(task,RPM)

    def test_shell_blocks_unbound_before_confirmation(self):
        router=mock.Mock(adaptive=True)
        router.route.return_value={'reply':{'kind':'calculation','proposal':RPM},'usage':None}
        out=io.StringIO()
        with mock.patch.object(chat,'execute_confirmed') as execute:
            chat.shell(router,io.StringIO('Tính RPM với 10 Hz\nquit\n'),out,grounded_calculations=True)
            execute.assert_not_called()
        self.assertIn('GROUNDING_UNSUPPORTED',out.getvalue())
        self.assertNotIn('Type yes',out.getvalue())

    def test_shell_bound_still_requires_confirmation(self):
        router=mock.Mock(adaptive=True)
        router.route.return_value={'reply':{'kind':'calculation','proposal':RPM},'usage':None}
        out=io.StringIO()
        chat.shell(router,io.StringIO('Tính RPM với 10 Hz, 2 xung/vòng\nyes\nquit\n'),out,grounded_calculations=True)
        self.assertIn('"source_fields"',out.getvalue())
        self.assertIn('Type yes',out.getvalue())
        self.assertIn('"number": 300.0',out.getvalue())
        out=io.StringIO()
        chat.shell(router,io.StringIO('Tính RPM với 10 Hz, 2 xung/vòng\nno\nquit\n'),out,grounded_calculations=True)
        self.assertIn('"result": null',out.getvalue())

    def test_legacy_and_direct_routes_unchanged(self):
        router=mock.Mock(adaptive=True)
        router.route.return_value={'reply':{'kind':'calculation','proposal':RPM},'usage':None}
        out=io.StringIO()
        chat.shell(router,io.StringIO('Tính RPM\nyes\nquit\n'),out)
        self.assertIn('"number": 300.0',out.getvalue())
        self.assertNotIn('"source_fields"',out.getvalue())
        router.reset_mock()
        out=io.StringIO()
        chat.shell(router,io.StringIO('rpm 10 2\nyes\nquit\n'),out,grounded_calculations=True)
        router.route.assert_not_called()
        self.assertIn('"number": 300.0',out.getvalue())
