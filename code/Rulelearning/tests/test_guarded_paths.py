import unittest

from Rulelearning.nshrl.guarded_paths import PathProgramError, compile_guarded_path, named_program_schema
from Rulelearning.nshrl.models import Literal, PredicateSpec


class NamedGuardedPathTest(unittest.TestCase):
    def setUp(self):
        types = dict(member=('package', 'class'), owns=('class', 'method'),
                     calls=('method', 'method'), edge=('class', 'class'))
        self.schema = {k: PredicateSpec(k, 2, v) for k, v in types.items()}
        self.target = PredicateSpec('target', 2, ('package', 'package'))
        self.spine = [
            dict(pred=pred, dir=direction, src=f'n{i}', dst=f'n{i+1}')
            for i, (pred, direction) in enumerate([
                ('member', '+'), ('owns', '+'), ('calls', '+'),
                ('owns', '-'), ('member', '-'),
            ])
        ]

    def compile(self, variables, **kwargs):
        return compile_guarded_path(
            dict(head_vars=['n0', 'n5'], spine=self.spine, guards=[dict(kind='chord', pred='edge', vars=variables)]),
            self.target, self.schema, require_named=True, **kwargs,
        )

    def test_named_chord_matches_positional_archive(self):
        rule = self.compile(['n1', 'n4'])
        archive = compile_guarded_path(
            dict(spine=[dict(pred=s['pred'], dir=s['dir']) for s in self.spine],
                 guards=[dict(kind='chord', pred='edge', vars=[1, 4])]),
            self.target, self.schema,
        )
        self.assertEqual(rule, archive)
        self.assertEqual(rule.body[-1], Literal('edge', ('V1', 'V4')))

    def test_chord_error_contains_types_without_suggesting_a_binding(self):
        with self.assertRaises(PathProgramError) as caught:
            self.compile(['n0', 'n3'])
        d = caught.exception.diagnostic
        self.assertEqual(d['location'], 'guards[0]')
        self.assertEqual(d['actual_types'], ['package', 'method'])
        self.assertEqual(d['expected_signature'], dict(predicate='edge', types=['class', 'class']))
        self.assertEqual(list(d['variable_types'].values()),
                         ['package', 'class', 'method', 'method', 'class', 'package'])

    def test_reversed_head_rejected_even_for_equal_endpoint_types(self):
        with self.assertRaises(PathProgramError) as caught:
            compile_guarded_path(dict(head_vars=['n5', 'n0'], spine=self.spine),
                                 self.target, self.schema, require_named=True)
        self.assertEqual(caught.exception.diagnostic['location'], 'head_vars')

    def test_schema_allows_short_unguarded_programs(self):
        fields = named_program_schema()['properties']['programs']['items']['properties']
        self.assertEqual((fields['steps']['minItems'], fields['steps']['maxItems']), (1, 5))
        self.assertEqual((fields['guards']['minItems'], fields['guards']['maxItems']), (0, 3))
        rule = compile_guarded_path(
            dict(head_vars=['first', 'last'], guards=[],
                 spine=[dict(pred='edge', dir='+', src='first', dst='last')]),
            PredicateSpec('t', 2, ('class', 'class')), self.schema, require_named=True)
        self.assertEqual(len(rule.body), 1)

    def test_chain_compiles_without_redundant_source_fields(self):
        program = dict(start_var='n0', head_vars=['n0', 'n5'],
                       steps=[dict(pred=s['pred'], dir=s['dir'], next_var=s['dst'])
                              for s in self.spine],
                       guards=[dict(kind='chord', pred='edge', vars=['n1', 'n4'])])
        self.assertEqual(compile_guarded_path(program, self.target, self.schema,
                                              require_chain=True), self.compile(['n1', 'n4']))
        program['steps'][2]['next_var'] = 'n1'
        with self.assertRaises(PathProgramError):
            compile_guarded_path(program, self.target, self.schema, require_chain=True)

    def test_disconnected_spine_and_numeric_named_guard_rejected(self):
        with self.assertRaises(PathProgramError):
            self.compile([1, 4])
        self.spine[2]['src'] = 'unbound'
        with self.assertRaises(PathProgramError):
            self.compile(['n1', 'n4'])


if __name__ == '__main__':
    unittest.main()
