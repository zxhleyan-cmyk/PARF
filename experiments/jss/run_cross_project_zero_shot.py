"""Learn in one frozen project and execute the library in each other project."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'cross_project_zero_shot_final'
PARSER_DIR = Path('/workspace/ILPandLLM/PARF_WORKSPACE/10_active_core/Agent‑Symbolic_Hybrid_Rule_Learning/code/latest/ParsingProject')
SOURCE = Path('/workspace/ILPandLLM/SUPPLEMENTARY_final/artifact/source')
sys.path[:0] = [str(ROOT / 'dependencies'), str(SOURCE)]
from Rulelearning.nshrl.prolog import load_task, literal_to_text, parse_example_line
from Rulelearning.nshrl.reasoner import export_rule_library, load_rule_library, BackwardChainingReasoner


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


parser = module('retained_parser', PARSER_DIR / 'ParsingJavaProjects.py')
export = module('retained_exporter', PARSER_DIR / 'export_to_nshrl.py')
original_atom = export.atom


def ground_atom(value):
    return 'c_' + original_atom(value)


export.atom = ground_atom


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + '\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(project):
    directory = OUT / 'facts' / project
    if (directory / 'relations.json').exists():
        return json.loads((directory / 'relations.json').read_text())
    directory.mkdir(parents=True, exist_ok=True)
    files = sorted(parser.scan_java_files(str(OUT / 'sources' / project)))
    parsed = [parser.JavaFileParser(path).parse() for path in files]
    classes = {c['fqn']: c['simple_name'] for p in parsed for c in p.classes}
    methods = {sig: (owner, name, params) for p in parsed for owner, name, sig, params in p.methods}
    name_index = parser.build_simple_name_index(classes)
    method_index, global_index = parser.build_method_index(methods)
    imports, extends, implements, calls = set(), set(), set(), set()
    class_packages = {c: parser.package_from_class_fqn(c) for c in classes}
    for p in parsed:
        pkg = p.package_name or ''
        for c in p.classes:
            for raw, dest in [(c.get('extends'), extends)] + [(v, implements) for v in c.get('implements', [])]:
                if not raw:
                    continue
                parent = parser.resolve_type_to_class_fqn(str(raw), pkg, p.imports, classes, name_index)
                parent = parent or (f'{pkg}.{raw}' if pkg and '.' not in str(raw) else str(raw))
                class_packages[parent] = parser.package_from_class_fqn(parent)
                dest.add((c['fqn'], parent))
        for raw, _, wildcard in p.imports:
            targets = [c for c in classes if parser.package_from_class_fqn(c) == raw] if wildcard else [
                parser.resolve_type_to_class_fqn(raw, pkg, p.imports, classes, name_index) or raw]
            for target in targets:
                class_packages[target] = parser.package_from_class_fqn(target)
                imports.update((c['fqn'], target) for c in p.classes)
        for caller, receiver, name in p.calls:
            callee = parser.resolve_method_call_target(caller, receiver, name, p, classes, name_index,
                                                       method_index, global_index)
            if callee:
                calls.add((caller, callee))
                if callee not in methods:
                    owner, method_name = parser.split_class_and_method(callee)
                    # The retained parser creates an unresolved zero-argument target.
                    methods[callee] = (owner, method_name, [])
                    class_packages[owner] = parser.package_from_class_fqn(owner)
    method_owners = {m: value[0] for m, value in methods.items()}
    method_names = {m: value[1] for m, value in methods.items()}
    packages = set(class_packages.values())
    package_edges = set()
    for package in list(packages):
        current = package
        while '.' in current:
            parent = current.rsplit('.', 1)[0]
            package_edges.add((parent, current))
            packages.add(parent)
            current = parent
    graph = dict(packages=packages, class_to_package=class_packages, method_to_class=method_owners,
                 method_name=method_names, imports=imports, extends=extends, implements=implements,
                 calls=calls, package_edges=package_edges)
    mapping = export.write_bk(directory / 'bk.pl', graph)
    relations = {}
    relations['package_dependency'] = sorted({(mapping['package'][class_packages[a]], mapping['package'][class_packages[b]])
                                             for a, b in imports if class_packages[a] != class_packages[b]})
    relations['class_interaction'] = sorted({(mapping['class'][method_owners[a]], mapping['class'][method_owners[b]])
                                            for a, b in calls if method_owners[a] != method_owners[b]})
    same_name, same_arity = export.build_same_method_facts(method_names)
    relations['method_signature'] = sorted((mapping['method'][a], mapping['method'][b]) for a, b in same_name & same_arity)
    relations['domains'] = {'package_dependency': sorted(mapping['package'].values()),
                            'class_interaction': sorted(mapping['class'].values()),
                            'method_signature': sorted(mapping['method'].values())}
    save(directory / 'relations.json', relations)
    save(directory / 'manifest.json', {'source_java_files': len(files),
         'source_hashes': {str(Path(f).relative_to(OUT / 'sources' / project)): sha(Path(f)) for f in files},
         'extractor_sha256': sha(PARSER_DIR / 'ParsingJavaProjects.py'),
         'exporter_sha256': sha(PARSER_DIR / 'export_to_nshrl.py'), 'bk_sha256': sha(directory / 'bk.pl'),
         'serialization_correction': 'All entity/name atoms have a lowercase c_ namespace prefix because the native parser removes quotation marks before variable detection.',
         'label_definitions': {'package_dependency': 'At least one class import crosses the package pair',
                               'class_interaction': 'At least one extracted method call crosses the class pair',
                               'method_signature': 'Distinct methods have equal name and arity'},
         'label_origin': 'Computed from the extracted graph before learning'})
    print('EXTRACTED', project, len(files), {k: len(v) for k, v in relations.items() if k != 'domains'}, flush=True)
    return relations


def examples(relations, family, seed):
    rng = random.Random(seed)
    positive_set = {tuple(pair) for pair in relations[family]}
    pos = rng.sample(sorted(positive_set), 20)
    domain = relations['domains'][family]
    neg = set()
    while len(neg) < 40:
        pair = tuple(rng.sample(domain, 2))
        if pair not in positive_set:
            neg.add(pair)
    return [(True, pair) for pair in pos] + [(False, pair) for pair in sorted(neg)]


def task(project, family, seed, relations):
    directory = OUT / 'tasks' / project / family / f's{seed}'
    directory.mkdir(parents=True, exist_ok=True)
    if not (directory / 'bk.pl').exists():
        os.link(OUT / 'facts' / project / 'bk.pl', directory / 'bk.pl')
    entity = {'package_dependency': 'package', 'class_interaction': 'class', 'method_signature': 'method'}[family]
    export.write_bias(directory / 'bias.pl', 'relation', (entity, entity))
    rows = examples(relations, family, seed)
    (directory / 'exs.pl').write_text('\n'.join(('pos' if label else 'neg') + f'(relation({a},{b})).'
                                              for label, (a, b) in rows) + '\n')
    return directory


def learn_cell(job):
    project, family, seed, provider, train = job
    directory = OUT / 'learn_sliced' / project / family / f's{seed}' / provider
    directory.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(SOURCE))
    command = [sys.executable, '-m', 'Rulelearning.nshrl.cli', 'learn', '--task-dir', str(train),
               '--output-dir', str(directory), '--guide-provider', provider, '--rounds', '1',
               '--min-f1', '0.8', '--candidate-first', '--strict-candidate-first',
               '--predicate-budget', '8', '--graphrag-constraint-mode', 'attribute',
               '--bk-slice-examples', '--bk-slice-depth', '2', '--json']
    save(directory / 'command.json', command)
    summary = directory / 'summary.json'
    failure = directory / 'failure.json'
    if not summary.exists() and not failure.exists():
        with (directory / 'run.log').open('w') as log:
            with subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT,
                                  start_new_session=True) as process:
                try:
                    returncode = process.wait(timeout=180)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
                    save(failure, {'status': 'timeout', 'seconds': 180})
                else:
                    if returncode != 0:
                        save(failure, {'status': 'command_failed', 'returncode': returncode})
                    elif not summary.exists():
                        save(failure, {'status': 'missing_summary'})
    result = {'source': project, 'family': family, 'seed': seed, 'provider': provider,
              'status': 'failed', 'directory': str(directory)}
    if failure.exists():
        result['failure'] = json.loads(failure.read_text())
    else:
        export_rule_library([summary], directory / 'rules.json', min_f1=0.8)
        result.update(status='completed', library=str(directory / 'rules.json'),
                      library_sha256=sha(directory / 'rules.json'), training_queries_sha256=sha(train / 'exs.pl'))
    print('LEARNED', project, family, seed, provider, result['status'], flush=True)
    return result


def main():
    projects = ['commons_lang', 'junit5', 'guava', 'dubbo']
    families = ['package_dependency', 'class_interaction', 'method_signature']
    relations = {p: extract(p) for p in projects}
    if '--evaluate-only' in sys.argv:
        libraries = json.loads((OUT / 'frozen_libraries.json').read_text())
    else:
        jobs = [(project, family, seed, provider, task(project, family, seed, relations[project]))
                for project in projects for family in families for seed in range(3)
                for provider in ['graphrag', 'heuristic']]
        # Each library is frozen before any destination test result is computed.
        with ThreadPoolExecutor(max_workers=4) as pool:
            libraries = list(pool.map(learn_cell, jobs))
        save(OUT / 'frozen_libraries.json', libraries)
    results = []
    index_checks = []
    for target_project in projects:
        for family in families:
            base = load_task(task(target_project, family, 0, relations[target_project]))
            engine_options = dict(threshold=0.8, max_depth=4, max_proofs=3, max_states=2000,
                                  max_paths=3, max_edges_per_node=120, excluded_facts=set(),
                                  include_path_evidence=False)
            indexed = BackwardChainingReasoner(task=replace(base, examples=[]), rules=[], **engine_options)
            checked = False
            for library in libraries:
                if library['source'] == target_project or library['family'] != family:
                    continue
                if library['status'] != 'completed':
                    results.append(dict(library, target_project=target_project))
                    continue
                rule_path = Path(library['library'])
                assert sha(rule_path) == library['library_sha256']
                rules = load_rule_library(rule_path)
                test_task = task(target_project, family, library['seed'], relations[target_project])
                test_examples = [example for line in (test_task / 'exs.pl').read_text().splitlines()
                                 if (example := parse_example_line(line)) is not None]
                engine = BackwardChainingReasoner(task=replace(base, examples=[], facts=[]),
                                                  rules=rules, **engine_options)
                engine.task = replace(base, examples=[])
                engine.facts = indexed.facts
                engine.fact_index = indexed.fact_index
                engine.relation_index = indexed.relation_index
                if rules and not checked:
                    independent = BackwardChainingReasoner(task=replace(base, examples=[]),
                                                           rules=rules, **engine_options)
                    probes = test_examples[:5] + test_examples[20:25]
                    assert all(bool(engine.prove(e.literal)) == bool(independent.prove(e.literal)) for e in probes)
                    index_checks.append(dict(project=target_project, family=family, queries=len(probes), passed=True))
                    save(OUT / 'index_reuse_checks.json', index_checks)
                    checked = True
                    del independent
                rows, proof_samples = [], []
                for example in test_examples:
                    proofs = engine.prove(example.literal)
                    query = literal_to_text(example.literal)
                    rows.append(dict(query=query, gold=example.positive, supported=bool(proofs),
                                     search_stats=dict(engine.last_search_stats)))
                    if proofs and len(proof_samples) < 2:
                        proof_samples.append(dict(query=query, proof=asdict(proofs[0])))
                tp = sum(r['gold'] and r['supported'] for r in rows)
                fp = sum(not r['gold'] and r['supported'] for r in rows)
                result = dict(library, target_project=target_project, admitted=bool(rules),
                              tp=tp, fp=fp, fn=20-tp, tn=40-fp, recall=tp/20,
                              negative_non_support=(40-fp)/40, accuracy=(tp+40-fp)/60,
                              test_queries=60, target_labels_used_for_learning=False)
                destination = OUT / 'evaluations' / f"{library['source']}_to_{target_project}" / family / f"s{library['seed']}_{library['provider']}.json"
                save(destination, dict(result, rows=rows, proof_samples=proof_samples))
                results.append(result)
                save(OUT / 'summary.json', results)
                print('TRANSFER', library['source'], target_project, family, library['seed'], library['provider'], tp, fp, flush=True)
    save(OUT / 'summary.json', results)


if __name__ == '__main__':
    main()
