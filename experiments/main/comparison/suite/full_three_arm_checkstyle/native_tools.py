"""Shared transport to native PARF admission/export/search, not a new verifier."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'code'))
os.environ['PARF_CORE_ROOT'] = str(ROOT / 'code')


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def command(args, directory, timeout=240):
    directory.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('NSHRL_', 'ASHRL_')) and 'API_KEY' not in k}
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['PYTHONPATH'] = str(ROOT / 'code')
    with (directory / 'stdout.log').open('x') as out, (directory / 'stderr.log').open('x') as err:
        try:
            result = subprocess.run(args, cwd=ROOT, env=env, stdout=out, stderr=err, timeout=timeout)
            code, timed_out = result.returncode, False
        except subprocess.TimeoutExpired:
            code, timed_out = None, True
    status = dict(command=args, returncode=code, timed_out=timed_out, seconds=time.perf_counter()-started)
    save(directory / 'status.json', status)
    return status


def serialize(payload, destination):
    from nshrl.prolog import load_task, parse_rule
    from nshrl.guidance import ProofStrategyGuideProvider, _normalize_strategy_rule
    spec = read(ROOT / 'public/task.json')
    if not isinstance(payload, dict) or set(payload) - {'candidate_rules', 'rationale'}:
        raise ValueError('Only candidate_rules and rationale are permitted; scores/bounds are controller-owned')
    rules = payload.get('candidate_rules')
    if not isinstance(rules, list) or not 1 <= len(rules) <= spec['candidate_limit']:
        raise ValueError('Invalid number of candidate rules')
    for index, text in enumerate(rules):
        rule = parse_rule(_normalize_strategy_rule(text))
        if (rule.head.predicate, rule.head.arity) != (spec['target'], len(spec['target_types'])):
            raise ValueError(f'The target is {spec["target"]}/{len(spec["target_types"])} with argument types '
                             f'{spec["target_types"]}; received {rule.head.predicate}/{rule.head.arity}. '
                             'The rule head must have exactly the declared target arguments. Other variables belong only in the body.')
        if not 1 <= len(rule.body) <= spec['max_body']:
            raise ValueError(f'Candidate {index+1} has {len(rule.body)} body literals; maximum is {spec["max_body"]}. Return a shorter rule, not repeated literals.')
        for literal in rule.body:
            if literal.predicate not in spec['schema']:
                raise ValueError('Unknown predicate: ' + literal.predicate)
            types = spec['schema'][literal.predicate]
            if literal.arity != len(types):
                raise ValueError(f'{literal.predicate} requires exactly {len(types)} arguments of types {types}, '
                                 f'but received {literal.arity}. Use its declared signature; do not repeat this invalid candidate.')
        # This checks only declared variable types, not whether the rule is true.
        from nshrl.models import is_variable
        variable_types = {}
        for literal, types in [(rule.head, spec['target_types'])] + [(lit, spec['schema'][lit.predicate]) for lit in rule.body]:
            for variable, kind in zip(literal.args, types):
                if not is_variable(variable):
                    continue
                previous = variable_types.setdefault(variable, kind)
                if previous != kind:
                    raise ValueError(f'Candidate {index+1}: variable {variable} is used as both {previous} and {kind}; distinct entity types need distinct variables.')
    save(destination, payload)
    guidance = ProofStrategyGuideProvider(destination).guide(load_task(ROOT / 'train'), spec['policy'], len(spec['schema']))
    if len(guidance.candidate_rules) != len(rules):
        raise ValueError('Native strategy parser dropped a candidate')


def admit(provider, output, payload=None):
    # Learning reads the training directory; held-out queries are evaluated later.
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    spec = read(ROOT / 'public/task.json')
    started = time.perf_counter()
    args = [sys.executable, '-B', '-m', 'nshrl.cli', 'learn', '--task-dir', str(ROOT / 'train'),
            '--output-dir', str(output / 'learn'), '--guide-provider', provider,
            '--objective', spec['policy'], '--min-f1', str(spec['threshold']),
            '--predicate-budget', str(len(spec['schema'])), '--rounds', '1', '--timeout', '180',
            '--candidate-first', '--strict-candidate-first', '--json']
    if provider == 'proof-strategy':
        save(output / 'submitted_proposal.json', payload)
        try:
            serialize(payload, output / 'strategy.json')
        except (ValueError, TypeError, KeyError) as exc:
            result = dict(status='proposal_format_error', error=str(exc), train_metrics=None, rule=None, library_sha256=None)
            save(output / 'source_record.json', result)
            return result
        args += ['--proof-strategy-json', str(output / 'strategy.json')]
    process = command(args, output / 'commands/learn')
    native = read(output / 'learn/summary.json') if (output / 'learn/summary.json').exists() else {}
    state = ('execution_timeout' if process['timed_out'] else 'execution_failed' if process['returncode'] != 0 else
             {'ok': 'admitted', 'candidate_rejected': 'candidate_rejected', 'guidance_failed': 'proposal_failed'}.get(native.get('status'), 'native_failure'))
    library_hash = None
    if state == 'admitted':
        # Export only a rule that passed the configured training threshold.
        export = command([sys.executable, '-B', '-m', 'nshrl.cli', 'export-rule-library', '--summary',
            str(output / 'learn/summary.json'), '--output', str(output / 'library.json'),
            '--min-f1', str(spec['threshold']), '--json'], output / 'commands/export', 60)
        if export['returncode'] or not (output / 'library.json').exists() or not read(output / 'library.json').get('rules'):
            state = 'export_failed'
        else:
            library_hash = digest(output / 'library.json')
    result = dict(status=state, train_metrics=native.get('metrics') or native.get('best_candidate_metrics'),
                  rule=native.get('final_rule') or native.get('best_candidate_rule'), library_sha256=library_hash,
                  seconds=time.perf_counter()-started,
                  feedback=[r.get('feedback') for r in native.get('rounds', [])])
    save(output / 'source_record.json', result)
    return result


def predict(library, output):
    from nshrl.prolog import load_task, parse_literal, literal_to_text
    from nshrl.models import Literal
    from nshrl.reasoner import BackwardChainingReasoner, load_rule_library
    from parf_rebuttal.checks import check_tree
    task = load_task(ROOT / 'query_input')
    if task.examples:
        raise ValueError('Query engine must receive NO example labels')
    config = read(ROOT / 'protocol.json')
    if config.get('training_only'):
        raise ValueError('Strategy agent tool cannot run held-out queries')
    rules = load_rule_library(library)
    start = time.perf_counter()
    engine = BackwardChainingReasoner(task=task, rules=rules, threshold=config['threshold'],
        **config['search'], excluded_facts=set(), include_path_evidence=False)
    build_seconds = time.perf_counter()-start
    facts = read(ROOT / 'public/facts.json')
    spec = read(ROOT / 'public/task.json')
    rows = []
    for query in read(ROOT / 'public/queries.json'):
        goal = literal_to_text(Literal(spec['target'], tuple(query['args'])))
        start = time.perf_counter()
        proofs = engine.prove(parse_literal(goal))
        seconds = time.perf_counter()-start
        # Check each derivation against the admitted rules and current facts.
        checks = [check_tree(p.trace, goal, [r.rule for r in rules], facts) for p in proofs]
        rows.append(dict(id=query['id'], query=goal, decision='SUPPORTED' if proofs else 'INCONCLUSIVE',
                         proofs=[p.trace for p in proofs], proof_checks=checks, search_seconds=seconds,
                         search_stats=dict(engine.last_search_stats)))
    result = dict(rows=rows, labels_loaded=False, engine_build_seconds=build_seconds,
                  search_seconds=sum(r['search_seconds'] for r in rows))
    save(output, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('show')
    check = sub.add_parser('check-rule')
    check.add_argument('--rule', required=True)
    check.add_argument('--output', default='checked')
    args = parser.parse_args()
    if args.action == 'show':
        from nshrl.models import Literal
        from nshrl.prolog import literal_to_text
        spec = read(ROOT / 'public/task.json')
        head = spec['target'] + '(' + ','.join(f'X{i}' for i in range(len(spec['target_types']))) + ')'
        print('REQUIRED RULE HEAD: ' + head + '; argument types: ' + ','.join(spec['target_types']))
        print('BODY SIGNATURES: ' + '; '.join(p + '(' + ','.join(t) + ')' for p, t in spec['schema'].items()))
        for name in ('task', 'entities', 'train', 'queries'):
            print(name + ': ' + json.dumps(read(ROOT / 'public' / (name + '.json'))))
        print('FACTS:')
        for fact in read(ROOT / 'public/facts.json'):
            print(literal_to_text(Literal(fact['predicate'], tuple(fact['args']))) + '.')
        return
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to(ROOT) or output == ROOT:
        raise ValueError('Output must be inside work directory')
    payload = dict(candidate_rules=[args.rule], rationale='Rule proposed by the generic agent')
    if output.exists():
        existing = output / 'submitted_proposal.json'
        if not existing.exists() or read(existing) != payload:
            suffix = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]
            output = output.with_name(output.name + '_' + suffix)
    if (output / 'source_record.json').exists():
        if read(output / 'submitted_proposal.json') != payload:
            raise ValueError('Submission identity mismatch')
        record = read(output / 'source_record.json')
    else:
        record = admit('proof-strategy', output, payload)
    response = dict(record)
    if record['status'] == 'admitted' and not read(ROOT / 'protocol.json').get('training_only'):
        path = output / 'predictions.json'
        prediction = read(path) if path.exists() else predict(output / 'library.json', path)
        response['predictions'] = []
        for row in prediction['rows']:
            evidence = []
            def collect(node):
                if node.get('kind') == 'edb_fact':
                    evidence.append(node['fact'])
                for child in node.get('subproofs', []):
                    collect(child)
            if row['proofs']:
                collect(row['proofs'][0])
            response['predictions'].append(dict(id=row['id'], decision=row['decision'], evidence=evidence))
        response['proof_records'] = str(path.relative_to(ROOT))
        response['checked_proofs'] = sum(len(r['proofs']) for r in prediction['rows'])
        response['query_labels_used'] = False
    print(json.dumps(response, indent=2))


if __name__ == '__main__':
    main()
