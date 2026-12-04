"""Controlled policy experiments on archived Checkstyle dependencies, not new bugs."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
SUITE = ROOT.parent
sys.path.insert(0, str(SUITE / 'rule_discovery'))
from build_data import write_cell
from common import read, save, file_hashes

PATTERNS = {
 'policy_v1': [('apiClass',('X',)),('internalUtilityClass',('Y',)),('edgeFrom',('E','X')),('edgeTo',('E','Y')),('notExempt',('E',))],
 'policy_v2': [('publicClass',('X',)),('internalUtilityClass',('Y',)),('edgeFrom',('E','X')),('edgeTo',('E','Y')),('notExempt',('E',))],
 'cross_source': [('moduleMember',('C','X')),('edgeFrom',('E','C')),('edgeTo',('E','D')),('moduleMember',('D','Y')),('restrictedModule',('X',)),('internalModule',('Y',)),('notExempt',('E',))],
}

def truth(facts, kind):
    # Independent relational evaluation, never passed to a learner.
    index = {}
    for f in facts: index.setdefault(f['predicate'],set()).add(tuple(f['args']))
    bindings = [{}]
    for pred, args in PATTERNS[kind]:
        following=[]
        for b in bindings:
            for values in index.get(pred,()):
                n=dict(b)
                for v,value in zip(args,values):
                    if v in n and n[v]!=value:break
                    n[v]=value
                else:following.append(n)
        bindings=following
    return {(b['X'],b['Y']) for b in bindings}

def build(out):
    start=time.perf_counter();out.mkdir(parents=True,exist_ok=False)
    inputs=SUITE.parent/'data/build_inputs'
    old=inputs/'public'
    entities=read(old/'entities.json'); facts=read(old/'facts.json'); provenance=read(old/'fact_provenance.json')
    with gzip.open(inputs/'relations.json.gz', 'rt', encoding='utf-8') as stream:
        raw=json.load(stream)
    byname={name:ident for ident,name in entities.items()}
    api_prefix='com.puppycrawl.tools.checkstyle.api.'
    utility_names={entities[f['args'][0]] for f in facts if f['predicate']=='internalUtilityClass'}
    # Choose by source identity only, before any learner outcome is observed.
    sources=sorted({d['from'] for d in raw['dependencies'] if d['to'] in utility_names and not d['from'].startswith(api_prefix)})[:32]
    dependencies=sorted({(d['from'],d['to']) for d in raw['dependencies'] if d['from'] in sources and d['to'].startswith('com.puppycrawl.tools.checkstyle.')})
    for a,b in dependencies:
        for name in (a,b):
            if name not in byname:
                ident=f'n{len(byname):04}';byname[name]=ident;entities[ident]=name
        e=f'r{len(provenance):05}'
        facts += [dict(predicate=p,args=a) for p,a in [('edgeFrom',[e,byname[a]]),('edgeTo',[e,byname[b]]),('notExempt',[e])]]
        provenance.append(dict(edge=e,**{'from':a,'to':b},origin='Archived original Checkstyle bytecode; dependency pairs deduplicated',exempt=False))
    public_names={c['name'] for c in raw['classes'] if c['public']}
    facts += [dict(predicate='publicClass',args=[c]) for c,n in entities.items() if n in public_names]
    schema=dict(apiClass=['class'],publicClass=['class'],internalUtilityClass=['class'],edgeFrom=['edge','class'],edgeTo=['edge','class'],notExempt=['edge'])
    edgefrom={f['args'][0]:f['args'][1] for f in facts if f['predicate']=='edgeFrom'}
    edgeto={f['args'][0]:f['args'][1] for f in facts if f['predicate']=='edgeTo'}
    pairs=sorted({(edgefrom[e],b) for e,b in edgeto.items()})
    # Fixed split, shared across policy versions; not changed to improve results.
    src=sorted({a for a,b in pairs}); train_sources=set(src[::2])
    variants={'policy_v1':facts}
    exempt_edges=sorted(set(edgefrom)-{f['args'][0] for f in facts if f['predicate']=='notExempt'})
    revoked=set(exempt_edges[::2])
    variants['policy_v2']=facts+[dict(predicate='notExempt',args=[e]) for e in sorted(revoked)]
    # Counterfactual stress: flip a source scope fact, preserve real dependency facts.
    api=sorted({f['args'][0] for f in facts if f['predicate']=='apiClass'})
    removed=set(api[::2]);added=set(sorted({a for a,b in pairs}-set(api))[::2])
    variants['scope_stress']=[f for f in facts if not(f['predicate']=='apiClass' and f['args'][0] in removed)]+[dict(predicate='apiClass',args=[c]) for c in sorted(added)]
    records=[]
    for name,fs in variants.items():
        kind='policy_v1' if name=='scope_stress' else name
        positives=truth(fs,kind)
        # Include absence controls without inventing dependency facts.
        candidates=sorted(set(pairs)|{(a,b) for a in src for b in sorted({b for _,b in pairs})[:2]})
        groups=[[(p,p in positives,'scope_or_exemption_or_absent_edge') for p in candidates if (p[0] in train_sources)==flag] for flag in (True,False)]
        if name=='scope_stress':
            basepositive=truth(facts,'policy_v1')
            groups[0]=[(p,p in basepositive,'unchanged_original_training_label') for p in candidates if p[0] in train_sources]
        rule='learnedRelation(X,Y) :- '+','.join(p+'('+','.join(a)+')' for p,a in PATTERNS[kind])+'.'
        records.append(write_cell(out,name,0,schema,['class','class'],fs,entities,provenance,groups,rule,[],5))
    # Configuration is an explicit experimental overlay, NOT an original project policy.
    config=[];module_entities={};module_facts=[]
    for c,n in sorted(entities.items()):
        package=n.rsplit('.',1)[0]
        role='api' if n.startswith(api_prefix) else 'internal' if n in utility_names else 'ordinary'
        m='u'+hashlib.sha256(package.encode()).hexdigest()[:12]
        module_entities[m]=package
        config.append(dict(class_id=c,module_id=m,package=package,role=role))
        module_facts.append(dict(predicate='moduleMember',args=[c,m]))
        if role=='api':module_facts.append(dict(predicate='restrictedModule',args=[m]))
        if role=='internal':module_facts.append(dict(predicate='internalModule',args=[m]))
    with (out/'module_overlay.csv').open('x') as f:
        w=csv.DictWriter(f,fieldnames=['class_id','module_id','package','role']);w.writeheader();w.writerows(config)
    fs=[f for f in facts if f['predicate'] in ('edgeFrom','edgeTo','notExempt')]+module_facts
    fs=[dict(predicate=p,args=list(a)) for p,a in sorted({(f['predicate'],tuple(f['args'])) for f in fs})]
    # Query class pairs so split stays source-class-disjoint. Module metadata adds joins.
    PATTERNS['cross_source']=[('edgeFrom',('E','X')),('edgeTo',('E','Y')),('moduleMember',('X','M')),('moduleMember',('Y','N')),('restrictedModule',('M',)),('internalModule',('N',)),('notExempt',('E',))]
    positives=truth(fs,'cross_source')
    groups=[[(p,p in positives,'code_and_config_join') for p in pairs if (p[0] in train_sources)==flag] for flag in (True,False)]
    cross_schema=dict(edgeFrom=['edge','class'],edgeTo=['edge','class'],notExempt=['edge'],moduleMember=['class','module'],restrictedModule=['module'],internalModule=['module'])
    rule='learnedRelation(X,Y) :- '+','.join(p+'('+','.join(a)+')' for p,a in PATTERNS['cross_source'])+'.'
    records.append(write_cell(out,'cross_source',0,cross_schema,['class','class'],fs,dict(entities,**module_entities),dict(code_dependencies=provenance,configuration='module_overlay.csv',configuration_origin='Controlled experimental overlay'),groups,rule,[],7))
    requirements={
      'policy_v1':'Discover project dependency violations from the training examples. API classes must not depend on internal utility classes unless the dependency is exempt. Learn and implement the relation; no executable rule is provided.',
      'policy_v2':'The revised policy applies to public classes, not only API classes. Some exemptions were revoked in the new fact snapshot. Infer the updated relation from the current requirements and training examples.',
      'scope_stress':'Evaluate the previously learned API policy on changed scope facts. Do not train or repair using this test snapshot.',
      'cross_source':'Discover dependency violations combining code dependencies and module configuration. A dependency from a restricted module to an internal module violates the policy unless exempt. Infer the joins from the examples and schema; no executable rule is supplied.'}
    for record in records:
        cell=out/record['cell'];task=read(cell/'public/task.json');task['policy']=requirements[record['task']]
        (cell/'public/task.json').write_text(json.dumps(task,indent=2)+'\n')
        manifest=read(cell/'manifest.json');manifest['public_hashes']=file_hashes(cell/'public')
        (cell/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        record['public_hashes']=manifest['public_hashes']
    save(out/'changes.json',dict(revoked_exemption_edges=sorted(revoked),scope_removed=sorted(removed),scope_added=sorted(added),maintenance_requirement='API source constraint replaced by public source constraint',cross_source='Real code dependencies plus controlled module overlay; not independently mined deployment configuration'))
    save(out/'patterns.json',PATTERNS)
    save(out/'manifest.json',dict(cells=records,seconds=time.perf_counter()-start,source_hashes={str(p.relative_to(inputs)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [old/'facts.json',old/'entities.json',old/'fact_provenance.json',inputs/'relations.json.gz']},limitations=['Single project; existing six controlled mutations retained; no claim of new real defects.','Configuration and version change are experimental interventions.','Labels derive from independent relational reference, not human adjudication.','Scope stress uses frozen programs/rules only; no test-driven repair.']))
    print([(r['task'],r['counts']) for r in records])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'data/v1')
    build(parser.parse_args().output.resolve())
