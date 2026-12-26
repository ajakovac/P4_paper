"""Regression: correct F3 replay does not license incomplete KS metadata."""
import copy
import unittest
from test_checked import source, response, padded, ROWS, runner, ksu


class F3DescriptionTests(unittest.TestCase):
    def setUp(self):
        self.ks, self.task, self.tid = source('06')
        self.row = ROWS['06']
        self.data = padded(response(self.ks, self.task, self.tid, '06'))
        self.assertEqual(self.data['binding']['value'], 'A2B4')

    def check_rejected_without_state_change(self, data):
        result = runner.gate(self.row, self.ks, data)
        self.assertEqual(result['decision'], 'REJECT')
        self.assertEqual(result['reason'], 'unlicensed or duplicate KS description')
        self.assertEqual(result['ks_after'], self.ks)
        self.assertEqual(result['admitted'], [])
        self.assertEqual(result['proposal_decisions'], [])

    def test_incomplete_rule_and_valid_schema_reproduce_recorded_rejection(self):
        data = copy.deepcopy(self.data)
        rule = next(p for p in data['proposals'] if p['description']['kind'] == 'rule')
        rule['description'].update(component_mode='', structure_arity='')
        binding, trace = ksu.replay(self.ks, self.task, self.tid, data['route'])
        self.assertEqual(binding, data['binding'])
        self.assertEqual(trace, data['trace'])
        self.check_rejected_without_state_change(data)

    def test_each_field_is_required_for_both_kinds(self):
        for kind in ('rule', 'schema'):
            for field in ('component_mode', 'structure_arity'):
                with self.subTest(kind=kind, field=field):
                    data = copy.deepcopy(self.data)
                    item = next(p for p in data['proposals'] if p['description']['kind'] == kind)
                    item['description'][field] = ''
                    self.check_rejected_without_state_change(data)

    def test_complete_rule_and_schema_are_accepted(self):
        result = runner.gate(self.row, self.ks, self.data)
        self.assertEqual(result['decision'], 'ACCEPT')
        self.assertEqual(len(result['admitted']), 2)

    def test_valid_schema_alone_remains_admissible(self):
        data = copy.deepcopy(self.data)
        data['proposals'] = [p for p in data['proposals'] if p['description']['kind'] == 'schema']
        result = runner.gate(self.row, self.ks, data)
        self.assertEqual(result['decision'], 'ACCEPT')
        self.assertEqual(len(result['admitted']), 1)


if __name__ == '__main__':
    unittest.main()
