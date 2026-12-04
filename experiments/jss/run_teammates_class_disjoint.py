"""Strengthen the override split by holding out whole declaring classes."""
from pathlib import Path

import run_teammates_entity_disjoint as experiment
from Rulelearning.nshrl.prolog import parse_example_line, parse_fact_line


def main():
    experiment.OUT = Path(__file__).resolve().parent / 'teammates_class_disjoint'
    original = experiment.TASKS / 'overridesMethod__xlarge__clean/round_1/popper_task'
    owners = {}
    for line in (original / 'bk.pl').read_text().splitlines():
        if line.startswith('containsMethod('):
            fact = parse_fact_line(line)
            if fact is not None:
                owner, method = fact.args
                owners[method] = owner
    results = []
    for scope in ['small', 'mid', 'xlarge']:
        source = experiment.TASKS / f'overridesMethod__{scope}__clean/round_1/popper_task'
        examples = [e for line in (source / 'exs.pl').read_text().splitlines()
                    if (e := parse_example_line(line)) is not None]
        assert all(e.literal.args[0] in owners for e in examples)
        for seed in range(3):
            train, test = experiment.partition(examples, seed, source_classes=owners)
            train_classes = {owners[e.literal.args[0]] for e in train}
            test_classes = {owners[e.literal.args[0]] for e in test}
            assert train_classes.isdisjoint(test_classes)
            row = experiment.run_cell('overridesMethod', scope, f's{seed}', train, test, source)
            row.update(grouping='declaring_class', train_classes=sorted(train_classes),
                       test_classes=sorted(test_classes), class_overlap=0)
            directory = experiment.OUT / 'overridesMethod' / scope / f's{seed}'
            experiment.write(directory / 'class_partition.json', row)
            results.append(row)
            experiment.write(experiment.OUT / 'summary.json', results)


if __name__ == '__main__':
    main()
