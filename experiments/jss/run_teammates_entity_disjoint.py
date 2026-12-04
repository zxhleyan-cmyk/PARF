"""Repeat learning on retained TEAMMATES tasks with source-disjoint labels."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/workspace/ILPandLLM/SUPPLEMENTARY_final/artifact/source')
TASKS = Path('/workspace/ILPandLLM/PARF_WORKSPACE/50_legacy_repos/paper_1_nshrl_symbolic/results/exploratory/deterministic_graphrag_optimization_20260601/teammates/clean9/end2end/optimized_attr_adaptive/runs')
OUT = ROOT / 'teammates_entity_disjoint'
sys.path.insert(0, str(SOURCE))
from Rulelearning.nshrl.prolog import load_task, parse_example_line, literal_to_text
from Rulelearning.nshrl.reasoner import export_rule_library, load_rule_library, BackwardChainingReasoner


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n')


def partition(examples, seed, source_classes=None):
    def source_key(example):
        method_or_class = example.literal.args[0]
        return source_classes[method_or_class] if source_classes is not None else method_or_class

    groups = defaultdict(list)
    for example in examples:
        groups[source_key(example)].append(example)
    keys = sorted(groups)
    random.Random(seed).shuffle(keys)
    reachable = {(0, 0): ()}
    for key in keys:
        group = groups[key]
        pos = sum(e.positive for e in group)
        neg = len(group) - pos
        for (p, n), selected in list(reachable.items()):
            score = (p + pos, n + neg)
            if score[0] <= 40 and score[1] <= 80 and score not in reachable:
                reachable[score] = selected + (key,)
        if (40, 80) in reachable:
            break
    if (40, 80) not in reachable:
        raise ValueError('Exact source-group partition is infeasible')
    train_keys = set(reachable[(40, 80)])
    return ([e for e in examples if source_key(e) in train_keys],
            [e for e in examples if source_key(e) not in train_keys])


def run_cell(target, scope, split_id, train, test, original):
    directory = OUT / target / scope / split_id
    directory.mkdir(parents=True, exist_ok=True)
    train_keys = {e.literal.args[0] for e in train}
    test_keys = {e.literal.args[0] for e in test}
    assert not train_keys & test_keys
    for split, examples in [('train', train), ('test', test)]:
        dest = directory / split
        dest.mkdir(exist_ok=True)
        for name in ['bias.pl', 'bk.pl']:
            if not (dest / name).exists():
                shutil.copy2(original / name, dest / name)
        (dest / 'exs.pl').write_text('\n'.join(
            ('pos' if e.positive else 'neg') + '(' + literal_to_text(e.literal) + ').'
            for e in examples) + '\n')
    write(directory / 'manifest.json', {
        'source': str(original), 'source_hashes': {n: sha(original / n) for n in ['exs.pl', 'bias.pl', 'bk.pl']},
        'train_entities': sorted(train_keys), 'test_entities': sorted(test_keys),
        'source_overlap': 0, 'train_positive': sum(e.positive for e in train),
        'train_negative': sum(not e.positive for e in train),
        'test_positive': sum(e.positive for e in test), 'test_negative': sum(not e.positive for e in test),
        'train_sha256': sha(directory / 'train/exs.pl'), 'test_sha256': sha(directory / 'test/exs.pl'),
        'provider': 'graphrag', 'minimum_training_f1': 0.8,
        'recovery_scope': 'Retained complete legacy clean9 tasks, not the unavailable final per-query archive',
    })
    command = [sys.executable, '-m', 'Rulelearning.nshrl.cli', 'learn', '--task-dir', str(directory / 'train'),
               '--output-dir', str(directory / 'learn'), '--guide-provider', 'graphrag', '--rounds', '1',
               '--min-f1', '0.8', '--candidate-first', '--strict-candidate-first', '--predicate-budget', '8',
               '--graphrag-constraint-mode', 'attribute', '--json']
    env = dict(os.environ, PYTHONPATH=str(SOURCE))
    if not (directory / 'learn/summary.json').exists():
        with (directory / 'learn.log').open('w') as log:
            proc = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180)
        if not (directory / 'learn/summary.json').exists():
            raise RuntimeError(f'Learning failed ({proc.returncode}), see {directory}')
    export_rule_library([directory / 'learn/summary.json'], directory / 'rules.json', min_f1=0.8)
    rules = load_rule_library(directory / 'rules.json')
    task = load_task(directory / 'test')
    engine = BackwardChainingReasoner(task=replace(task, examples=[]), rules=rules, threshold=0.8,
                                    max_depth=4, max_proofs=3, max_states=2000, max_paths=3,
                                    max_edges_per_node=120, excluded_facts=set(), include_path_evidence=False)
    rows = [{'query': literal_to_text(e.literal), 'gold': e.positive,
             'supported': bool(engine.prove(e.literal))} for e in task.examples]
    tp = sum(r['gold'] and r['supported'] for r in rows)
    fp = sum(not r['gold'] and r['supported'] for r in rows)
    positives = sum(r['gold'] for r in rows)
    negatives = len(rows) - positives
    result = {'target': target, 'scope': scope, 'split': split_id, 'admitted': bool(rules),
              'rules': [r.rule for r in rules], 'test_positive': positives, 'test_negative': negatives,
              'tp': tp, 'fp': fp, 'fn': positives - tp, 'tn': negatives - fp,
              'supported_recall': tp / positives if positives else None,
              'negative_non_support': (negatives - fp) / negatives if negatives else None,
              'accuracy': (tp + negatives - fp) / len(rows), 'source_overlap': 0}
    write(directory / 'results.json', dict(result, rows=rows))
    print(json.dumps(result), flush=True)
    return result


def main():
    results = []
    for target in ['canCallClass', 'isAllowedToUse', 'overridesMethod']:
        expected = None
        for scope in ['small', 'mid', 'xlarge']:
            original = TASKS / f'{target}__{scope}__clean/round_1/popper_task'
            examples = [e for line in (original / 'exs.pl').read_text().splitlines()
                        if (e := parse_example_line(line)) is not None]
            query_labels = {(e.literal, e.positive) for e in examples}
            if expected is None:
                expected = query_labels
            assert query_labels == expected, 'Scope label sets differ'
            if target == 'isAllowedToUse':
                # Six ordered pairs have two examples for each of three source packages.
                for fold, key in enumerate(sorted({e.literal.args[0] for e in examples})):
                    train = [e for e in examples if e.literal.args[0] != key]
                    test = [e for e in examples if e.literal.args[0] == key]
                    results.append(run_cell(target, scope, f'leave_source_out_{fold}', train, test, original))
            else:
                for seed in range(3):
                    train, test = partition(examples, seed)
                    results.append(run_cell(target, scope, f's{seed}', train, test, original))
            write(OUT / 'summary.json', results)


if __name__ == '__main__':
    main()
