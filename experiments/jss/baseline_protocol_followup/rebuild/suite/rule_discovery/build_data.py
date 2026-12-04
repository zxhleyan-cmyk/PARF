"""Build discovery tasks from the retained Checkstyle relation extraction."""
import argparse
import gzip
import hashlib
import json
import itertools
from pathlib import Path
import random
import shutil
from common import ROOT, SUITE, digest, file_hashes, logged, read, save


def split_pairs(positive, near_negative, universe, seed, train_cap, test_cap):
    """Group by first argument BEFORE sampling. No source entity is in both sets."""
    rng = random.Random(seed)
    origins = sorted({a for a, b in positive})
    rng.shuffle(origins)
    cut = max(1, len(origins)//2)
    groups = [set(origins[:cut]), set(origins[cut:])]
    rows = []
    for sources, cap in zip(groups, [train_cap, test_cap]):
        pos = sorted(p for p in positive if p[0] in sources)
        near = sorted(p for p in near_negative-positive if p[0] in sources)
        far = sorted(p for p in universe-positive-near_negative if p[0] in sources)
        for values in (pos, near, far):
            rng.shuffle(values)
        chosen = [(p, True, 'positive') for p in pos[:cap]]
        chosen += [(p, False, 'dependency_without_target_relation') for p in near[:cap]]
        chosen += [(p, False, 'no_target_relation') for p in far[:cap]]
        rng.shuffle(chosen)
        rows.append(chosen)
    return rows


def write_cell(out, name, seed, schema, types, facts, entities, provenance, groups, reference, hypotheses, max_body):
    cell = out / 'cells' / f'{name}_s{seed}'
    train, test = groups
    queries = [dict(id=f'q{i:03}', args=list(p)) for i, (p, _, _) in enumerate(test)]
    task = dict(id=f'{name}_s{seed}', target='learnedRelation', target_types=types, schema=schema,
        policy='Infer learnedRelation from the labeled training examples using the declared typed predicates. '
               'The intended conjunction and intermediate joins are not supplied. A positive label means the target relation is present.',
        threshold=1.0, max_body=max_body, candidate_limit=8,
        scope='Static relation discovery from examples; no runtime-semantic or new-policy claim.',
        predicate_descriptions={p: p+'('+','.join(t)+'): extracted relation with arguments in the declared order.' for p,t in schema.items()})
    save(cell/'public/task.json', task)
    save(cell/'public/facts.json', facts)
    save(cell/'public/entities.json', entities)
    save(cell/'public/fact_provenance.json', provenance)
    save(cell/'public/train.json', [dict(args=list(p),positive=v) for p,v,_ in train])
    save(cell/'public/queries.json', queries)
    save(cell/'private/labels.json', {q['id']: row[1] for q,row in zip(queries,test)})
    save(cell/'private/categories.json', {q['id']: row[2] for q,row in zip(queries,test)})
    save(cell/'private/reference.json', dict(rule=reference, hypotheses=hypotheses,
        role='Capability test and reference only. Never mount this file or its parent in a model workspace.'))
    counts = dict(train_positive=sum(v for _,v,_ in train), train_negative=sum(not v for _,v,_ in train),
                  test_positive=sum(v for _,v,_ in test), test_negative=sum(not v for _,v,_ in test))
    capable = all(counts.values()) and not ({p[0] for p,_,_ in train}&{p[0] for p,_,_ in test})
    manifest = dict(task=name, seed=seed, counts=counts, facts=len(facts), source_disjoint=True,
        status='ready_for_capability_check' if capable else 'insufficient_data',
        public_hashes=file_hashes(cell/'public'), private_hashes=file_hashes(cell/'private'))
    save(cell/'manifest.json', manifest)
    return dict(cell=str(cell.relative_to(out)), **manifest)


def build(out, seeds):
    out.mkdir(parents=True, exist_ok=False)
    old=SUITE.parent/'data/build_inputs'
    with gzip.open(old/'relations.json.gz', 'rb') as stream:
        raw_bytes=stream.read()
    raw=json.loads(raw_bytes)
    extracted_digest=hashlib.sha256(raw_bytes).hexdigest()
    raw_digest=digest(old/'relations.json.gz')
    names=sorted({c['name'] for c in raw['classes']}|{d[k] for d in raw['dependencies'] for k in ('from','to')})
    classes={n:f'c{i:05}' for i,n in enumerate(names)}
    methods={m['name']:f'm{i:05}' for i,m in enumerate(raw['methods'])}
    packages={n:f'p{i:04}' for i,n in enumerate(sorted({c['package'] for c in raw['classes']}))}
    entity={v:k for mapping in (classes,methods,packages) for k,v in mapping.items()}
    tuples=set()
    for c in raw['classes']:
        tuples.add(('inPackage',(classes[c['name']],packages[c['package']])))
        if c['public']: tuples.add(('publicClass',(classes[c['name']],)))
        if c['interface']: tuples.add(('interfaceClass',(classes[c['name']],)))
    for m in raw['methods']: tuples.add(('owns',(classes[m['owner']],methods[m['name']])))
    for c in raw['calls']: tuples.add(('calls',(methods[c['from']],methods[c['to']])))
    for d in raw['dependencies']: tuples.add(('depends',(classes[d['from']],classes[d['to']])))
    facts=[dict(predicate=p,args=list(a)) for p,a in sorted(tuples)]
    schema=dict(owns=['class','method'],calls=['method','method'],inPackage=['class','package'],
                depends=['class','class'],publicClass=['class'],interfaceClass=['class'])
    class_pos={tuple(classes[n] for n in p.split('\t')) for p in raw['reference_class_pairs']}
    package_pos={tuple(packages[n] for n in p.split('\t')) for p in raw['reference_package_pairs']}
    cls_pkg={classes[c['name']]:packages[c['package']] for c in raw['classes']}
    deps={(classes[d['from']],classes[d['to']]) for d in raw['dependencies']}
    pkg_deps={(cls_pkg[a],cls_pkg[b]) for a,b in deps if a in cls_pkg and b in cls_pkg}
    reports=[]
    for seed in seeds:
        for name,positive,near,types,rule,hyps,length in [
            ('class_calls',class_pos,deps,['class','class'],
             'learnedRelation(X,Y) :- owns(X,M),calls(M,N),owns(Y,N).',
             ['learnedRelation(X,Y) :- depends(X,Y).',
              'learnedRelation(X,Y) :- owns(Y,M),calls(M,N),owns(X,N).'],3),
            ('package_calls',package_pos,pkg_deps,['package','package'],
             'learnedRelation(X,Y) :- inPackage(C,X),owns(C,M),calls(M,N),owns(D,N),inPackage(D,Y).',
             ['learnedRelation(X,Y) :- inPackage(C,X),depends(C,D),inPackage(D,Y).',
              'learnedRelation(X,Y) :- inPackage(C,Y),owns(C,M),calls(M,N),owns(D,N),inPackage(D,X).'],5)]:
            # Candidate pairs are restricted to entities observed in this relation,
            # not all external/library entities; save this scope rather than imply full-project coverage.
            targets={v for p in positive|near for v in p}
            universe=set(itertools.product(sorted({a for a,b in positive}),sorted(targets)))
            groups=split_pairs(positive,near,universe,seed,8,16)
            reports.append(write_cell(out,name,seed,schema,types,facts,entity,
                dict(extractor='ExtractRelations.java',raw_sha256=extracted_digest),
                groups,rule,hyps,length))
        # Existing Checkstyle policy is a separate example-only task, not an invented policy.
        public=old/'public'
        fs=read(public/'facts.json'); spec=read(public/'task.json')
        tr=read(public/'train.json'); qs=read(public/'queries.json'); labs=read(old/'private/labels.json')
        original=[(tuple(r['args']),r['positive']) for r in tr]+[(tuple(q['args']),labs[q['id']]) for q in qs]
        pos={p for p,v in original if v}; neg={p for p,v in original if not v}
        # Group negatives by their source too. Small sample size is reported, never padded.
        rng=random.Random(seed); origins=sorted({a for a,b in pos}); rng.shuffle(origins)
        neg_origins=sorted({a for a,b in neg}-{a for a,b in pos}); rng.shuffle(neg_origins)
        sources=set(origins[:3]+neg_origins[:len(neg_origins)//2])
        groups=[[(p,v,'controlled_violation' if v else 'policy_negative') for p,v in original if (p[0] in sources)==flag] for flag in (True,False)]
        reports.append(write_cell(out,'policy_exemptions',seed,spec['schema'],spec['target_types'],fs,
            read(public/'entities.json'),read(public/'fact_provenance.json'),groups,
            'learnedRelation(X,Y) :- apiClass(X),internalUtilityClass(Y),edgeFrom(E,X),edgeTo(E,Y),notExempt(E).',
            ['learnedRelation(X,Y) :- apiClass(X),internalUtilityClass(Y),edgeFrom(E,X),edgeTo(E,Y).',
             'learnedRelation(X,Y) :- edgeFrom(E,X),edgeTo(E,Y).'],5))
    save(out/'manifest.json',dict(project='Checkstyle',
        cells=reports, compressed_relations_sha256=raw_digest, seeds=seeds,
        limits=['class/package tasks are operational relation definitions, not claimed existing architecture policies',
                'policy task reuses archived, controlled mutation facts; not a newly extracted variant',
                'labels and facts share ArchUnit frontend; reference checks are not independent extractor validation',
                'source-disjoint query split, not project-disjoint; all facts are transductively available']))
    print([(r['cell'],r['counts'],r['facts']) for r in reports])


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--seeds',type=int,nargs='+',default=[0,1,2])
    a=p.parse_args(); build(a.output.resolve(),a.seeds)
