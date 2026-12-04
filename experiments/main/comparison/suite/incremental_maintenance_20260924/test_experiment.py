"""Unit tests and independent checks of the completed offline pilot."""
import csv
import os
import unittest
from pathlib import Path

from run import ROOT, LIBRARIES, changed_predicates, dependencies, oracle, read, digest, file_hashes

RUN = Path(os.environ.get('PARF_MAINTENANCE_OUTPUT', ROOT / 'runs/v1'))


def fact(predicate, *args):
    return dict(predicate=predicate, args=list(args))


class MechanismTests(unittest.TestCase):
    def test_delta_add_remove(self):
        before = [fact('a', 'x'), fact('b', 'y')]
        after = [fact('a', 'z'), fact('c', 'x')]
        self.assertEqual(changed_predicates(before, after), {'a', 'b', 'c'})

    def test_delta_order_and_duplicates(self):
        a, b = fact('a', 'x'), fact('b', 'y')
        self.assertEqual(changed_predicates([a, b], [b, a, a]), set())

    def test_exported_dependencies_and_unused_change(self):
        lib = read(LIBRARIES / 'api.json')
        self.assertEqual(dependencies(lib), {'apiClass', 'edgeFrom', 'edgeTo', 'internalUtilityClass', 'notExempt'})
        self.assertFalse({'auditTag'} & dependencies(lib))
        lib['dependency_graph']['recursive_predicates'] = ['learnedRelation/2']
        with self.assertRaises(ValueError):
            dependencies(lib)

    def test_oracle_requires_scope_and_same_edge(self):
        facts = [fact('edgeFrom', 'e1', 'a'), fact('edgeTo', 'e1', 'b'),
                 fact('edgeFrom', 'e2', 'c'), fact('edgeTo', 'e2', 'd'),
                 fact('apiClass', 'a'), fact('internalUtilityClass', 'b'),
                 fact('internalUtilityClass', 'd'), fact('notExempt', 'e1'), fact('notExempt', 'e2')]
        queries = [dict(id='yes', args=['a', 'b']), dict(id='scope', args=['c', 'd']),
                   dict(id='wrong_edge', args=['a', 'd'])]
        self.assertEqual(oracle(facts, queries, 'apiClass'), {'yes': True, 'scope': False, 'wrong_edge': False})
        facts.remove(fact('notExempt', 'e1'))
        self.assertFalse(any(oracle(facts, queries, 'apiClass').values()))


class ArchivedRunTests(unittest.TestCase):
    def test_frozen_inputs(self):
        manifest = read(RUN / 'manifest.json')
        self.assertEqual(manifest['inputs_sha256'], file_hashes(RUN / 'inputs'))
        for name, spec in manifest['libraries'].items():
            self.assertEqual(spec['sha256'], digest(RUN / 'libraries' / (name + '.json')))
        for spec in read(RUN / 'candidate_protocol.json')['candidates'].values():
            self.assertEqual(spec['sha256'], digest(Path(spec['path'])))

    def test_no_query_labels_or_train_overlap(self):
        for public in (RUN / 'inputs').iterdir():
            self.assertEqual(read(public / 'train.json'), [])
            self.assertTrue(all('label' not in q for q in read(public / 'queries.json')))
        for public in (RUN / 'admission_runs').glob('*/public'):
            train = read(public / 'train.json')
            queries = read(public / 'queries.json')
            self.assertFalse({tuple(x['args']) for x in train} & {tuple(x['args']) for x in queries})
            self.assertTrue(all('label' not in q for q in queries))

    def test_dependency_answers_equal_full_recompute(self):
        with (RUN / 'per_query.csv').open() as f:
            rows = list(csv.DictReader(f))
        by_mode = {}
        for row in rows:
            by_mode.setdefault(row['mode'], {})[(row['version'], row['rule'], row['id'])] = row['decision']
        self.assertEqual(by_mode['always_recompute'], by_mode['dependency_invalidation'])
        self.assertNotEqual(by_mode['always_recompute'], by_mode['no_invalidation'])

    def test_aggregate_counts_from_query_rows(self):
        summary = read(RUN / 'summary.json')['dependency']
        with (RUN / 'per_query.csv').open() as f:
            rows = list(csv.DictReader(f))
        for mode, s in summary.items():
            subset = [r for r in rows if r['mode'] == mode and r['version'] != 'base']
            self.assertEqual(len(subset), s['total_query_checks'])
            self.assertEqual(sum((r['positive'] == 'True') == (r['decision'] == 'SUPPORTED') for r in subset), s['correct'])
            self.assertEqual(sum(r['required_change'] == 'True' for r in subset), s['required_answer_updates'])
            self.assertEqual(sum(r['missed_update'] == 'True' for r in subset), s['missed_answer_updates'])

    def test_refresh_decisions_follow_dependencies(self):
        for row in read(RUN / 'dependency_results.json'):
            if row['mode'] != 'dependency_invalidation':
                continue
            deps = dependencies(read(RUN / 'libraries' / (row['rule'] + '.json')))
            expected = row['version'] == 'base' or bool(deps & set(row['changed_predicates']))
            self.assertEqual(row['recomputed'], expected)
        s = read(RUN / 'summary.json')['dependency']
        self.assertEqual(s['dependency_invalidation']['query_executions'], 528)
        self.assertEqual(s['always_recompute']['query_executions'], 1056)

    def test_gate_and_training_coverage_limit(self):
        results = {r['mode']: r for r in read(RUN / 'admission_results.json')}
        full = results['native_gate_full_training']
        self.assertEqual([r['status'] for r in full['trials']], ['candidate_rejected', 'admitted'])
        self.assertEqual(full['metrics']['fp'], 0)
        for mode in ('no_revalidation', 'native_gate_api_only_training'):
            self.assertEqual(results[mode]['selected'], 'archived_missing_scope')
            self.assertEqual(results[mode]['metrics']['fp'], 16)
        self.assertEqual(results['native_gate_api_only_training']['training_examples'], 22)

    def test_integrity_and_native_processes(self):
        self.assertEqual(read(RUN / 'summary.json')['integrity'], dict(core_unchanged=True, inputs_unchanged=True, libraries_unchanged=True, model_calls=0))
        logs = list(RUN.glob('**/process.json'))
        self.assertGreater(len(logs), 0)
        self.assertTrue(all(read(p)['returncode'] == 0 for p in logs))


if __name__ == '__main__':
    unittest.main(verbosity=2)
