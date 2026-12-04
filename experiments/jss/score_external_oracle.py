"""Compare independently extracted CodeQL relations with frozen queries."""
from __future__ import annotations

from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'external_oracle'
ARTIFACT = Path('/workspace/ILPandLLM/SUPPLEMENTARY_final/artifact')
sys.path.insert(0, str(ARTIFACT / 'source'))
from Rulelearning.nshrl.prolog import parse_fact_line, parse_example_line, literal_to_text


def read(path):
    return json.loads(path.read_text())


def tuples(name):
    return read(OUT / name)['#select']['tuples']


def atom(value):
    return re.sub('_+', '_', re.sub('[^0-9A-Za-z_]', '_', value)).strip('_')


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def metrics(rows, prediction):
    included = [r for r in rows if r.get('eligible', True)]
    tp = sum(r['gold'] and r[prediction] for r in included)
    fp = sum(not r['gold'] and r[prediction] for r in included)
    fn = sum(r['gold'] and not r[prediction] for r in included)
    tn = sum(not r['gold'] and not r[prediction] for r in included)
    return dict(queries=len(included), tp=tp, fp=fp, fn=fn, tn=tn,
                disagreement_rate=(fp + fn)/len(included) if included else None)


def checkstyle():
    calls = tuples('checkstyle_calls.json')
    policy = {(r[0], r[1]) for r in tuples('checkstyle_policy.json')}
    rows, summary = [], []
    for cell in ['class_calls_s0', 'package_calls_s0', 'policy_exemptions_s0']:
        directory = ARTIFACT / 'comparison/data/basic/cells' / cell
        entities = read(directory / 'public/entities.json')
        queries = read(directory / 'public/queries.json')
        labels = read(directory / 'private/labels.json')
        if cell == 'class_calls_s0':
            primary = {(r[0], r[1]) for r in tuples('checkstyle_class_calls.json')}
            diagnostic = {(r[0], r[1]) for r in calls}
        elif cell == 'package_calls_s0':
            primary = {(r[0], r[1]) for r in tuples('checkstyle_package_calls.json')}
            diagnostic = {(r[2], r[3]) for r in calls}
        else:
            primary = diagnostic = policy
        cell_rows = []
        prediction_path = Path('/workspace/ILPandLLM/PARF_WORKSPACE/20_experiments/rebuttal_20260923_unified/rule_discovery/constraint_extension/runs/v1_20260924/runs') / cell / 'predictions.json'
        predictions = {r['id']: r['decision'] == 'SUPPORTED' for r in read(prediction_path)['rows']}
        for q in queries:
            pair = tuple(entities[a] for a in q['args'])
            row = dict(cell=cell, id=q['id'], pair=pair, gold=labels[q['id']],
                       oracle=pair in primary, receiver_diagnostic=pair in diagnostic,
                       parf=predictions[q['id']])
            cell_rows.append(row)
        summary.append(dict(cell=cell, primary=metrics(cell_rows, 'oracle'),
                            receiver_diagnostic=metrics(cell_rows, 'receiver_diagnostic'),
                            parf_vs_primary_oracle=metrics([dict(r,gold=r['oracle']) for r in cell_rows], 'parf')))
        rows.extend(cell_rows)
    # These are independently extracted whole-domain disagreements, not query sampling.
    with gzip.open(ARTIFACT / 'comparison/data/build_inputs/relations.json.gz', 'rt') as f:
        relations = json.load(f)
    domains = {}
    for kind, indices in [('class',(0,1)),('package',(2,3))]:
        reference = {tuple(p.split('\t')) for p in relations[f'reference_{kind}_pairs']}
        external = {(r[indices[0]],r[indices[1]]) for r in calls}
        domains[kind] = dict(archived_pairs=len(reference),codeql_receiver_pairs=len(external),
                              only_archived=sorted(reference-external),only_codeql=sorted(external-reference))
    save(OUT / 'checkstyle_comparison.json', dict(summary=summary,rows=rows,domain_differences=domains,
        scope='Re-executed CodeQL queries on retained independently extracted base/mutated databases',
        receiver_scope='Previously defined post-hoc frontend diagnostic retained with primary declaration semantics'))
    print('CHECKSTYLE', json.dumps(summary), flush=True)


def spring():
    class_aliases = defaultdict(set)
    for name, package, simple in tuples('spring_classes.json'):
        class_aliases[atom(name)].add(name)
        class_aliases[atom(package+'.'+simple)].add(name)
    method_candidates = defaultdict(set)
    for owner, name, arity, signature in tuples('spring_methods.json'):
        method_candidates[(owner, name, arity)].add(signature)
    owners, names, arities = {}, {}, {}
    factfile = ARTIFACT / 'data/facts/8860e2eb192d1b0c.pl.gz'
    with gzip.open(factfile, 'rt') as stream:
        for line in stream:
            if line.startswith(('containsMethod(', 'methodName(', 'methodArity(')):
                fact = parse_fact_line(line)
                if fact is None:
                    continue
                a,b = fact.args
                if fact.predicate == 'containsMethod':
                    owners[b] = a
                elif fact.predicate == 'methodName':
                    names[a] = b.removeprefix('name_')
                else:
                    arities[a] = int(b.removeprefix('arity_'))
    def resolve_class(token):
        possible = class_aliases.get(token, set())
        return next(iter(possible)) if len(possible) == 1 else None
    def resolve_method(token):
        owner = resolve_class(owners.get(token, ''))
        name, arity = names.get(token), arities.get(token)
        candidates = method_candidates.get((owner,name,arity), set())
        if owner and len(candidates) == 1:
            return (owner, name, arity)
        return None
    calls = tuples('spring_calls.json')
    class_calls = {(r[0],r[1]) for r in calls}
    receiver_calls = {(r[0],r[2]) for r in calls}
    package_dependencies = {(r[3],r[4]) for r in calls} | {tuple(r) for r in tuples('spring_imports.json')}
    override_pairs = {(tuple(r[:3]),tuple(r[3:6])) for r in tuples('spring_overrides.json')}
    packages = {r[1] for r in tuples('spring_classes.json')}
    package_aliases = {atom(p):p for p in packages}
    summary, results = [], []
    for target in ['canCallClass','isAllowedToUse','overridesMethod']:
        case = ARTIFACT / 'data/cases' / f'spring_{target}_s0'
        predictions = {r['query'].rstrip('.'):r['decision']=='SUPPORTED' for r in read(case/'expected.json')['rows']}
        rows = []
        for line in (case/'test.pl').read_text().splitlines():
            example = parse_example_line(line)
            if example is None:
                continue
            a,b = example.literal.args
            resolver = {'canCallClass':resolve_class, 'overridesMethod':resolve_method,
                        'isAllowedToUse':package_aliases.get}[target]
            left, right = resolver(a), resolver(b)
            pair = (left,right)
            pairs = {'canCallClass':class_calls, 'isAllowedToUse':package_dependencies,
                     'overridesMethod':override_pairs}[target]
            key = literal_to_text(example.literal).rstrip('.')
            row = dict(target=target, query=key, gold=example.positive, eligible=left is not None and right is not None,
                       mapped_pair=pair, oracle=pair in pairs, parf=predictions[key])
            if target == 'canCallClass':
                row['receiver_diagnostic'] = pair in receiver_calls
            rows.append(row)
        record = dict(target=target, total_queries=len(rows), eligible_queries=sum(r['eligible'] for r in rows),
                      labels_vs_oracle=metrics(rows,'oracle'),
                      parf_vs_oracle=metrics([dict(r,gold=r['oracle']) for r in rows],'parf'),
                      unmapped_queries=sum(not r['eligible'] for r in rows))
        if target=='canCallClass':
            record['receiver_diagnostic']=metrics(rows,'receiver_diagnostic')
        summary.append(record)
        results.extend(rows)
    source = OUT / 'spring_source'
    manifest = {str(p.relative_to(source)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source.rglob('*.java'))}
    save(OUT/'spring_source_hashes.json',manifest)
    save(OUT/'spring_comparison.json',dict(summary=summary,rows=results,seeds=[0],codeql_version='2.27.1',build_mode='none',
        source='/workspace/ILPandLLM/PARF_WORKSPACE/40_external_projects/spring-framework',
        scope='Source snapshot cross-check with unambiguous endpoint mapping',
        limitations=['The original Spring label archive has no source commit/hash provenance, so source-version identity remains unconfirmed.',
                     'Buildless extraction lacks successfully resolved Gradle dependencies.',
                     'Unmapped or ambiguous entities are excluded explicitly from oracle scoring.',
                     'Method calls use declaration owners. Receiver-owner results are a separate pre-existing frontend diagnostic.',
                     'Override scoring uses CodeQL method override semantics and unique owner/name/arity endpoint mapping.',
                     'This retrospective audit includes source inspection and query implementation fixes for generic method declarations. Final queries are frozen with hashes for replay.']))
    print('SPRING',json.dumps(summary),flush=True)


if __name__=='__main__':
    checkstyle()
    spring()
