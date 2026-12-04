"""Offline mechanism ablations, not a production incremental-learning feature."""
import argparse
import copy
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
SUITE=ROOT.parent
DATA=SUITE.parent/'data/policy_v1'
LIBRARIES=SUITE.parent/'records/maintenance/libraries'
sys.path.insert(0,str(SUITE/'rule_discovery'))
from common import read,save,file_hashes,core_root,digest
from prepare import workspace
sys.path.insert(0,str(SUITE/'independent_agent_20260924'))
from evaluate import score
sys.path.insert(0,str(SUITE/'src'))
from parf_rebuttal.checks import check_tree

PROTOCOL=dict(threshold=1.0,training_only=False,search=dict(max_depth=10,max_proofs=5,max_states=20000,max_paths=5,max_edges_per_node=120))

def factset(facts):return {(f['predicate'],tuple(f['args'])) for f in facts}

def changed_predicates(before,after):
    return {p for p,args in factset(before)^factset(after)}

def dependencies(library):
    # Use the rule exporter's real dependency graph, not manually supplied guards.
    if library['dependency_graph']['recursive_predicates']:
        raise ValueError('This pilot covers only flat rules; do not imply recursive invalidation')
    return {s.rsplit('/',1)[0] for s in library['dependency_graph']['edb_predicates']}

def oracle(facts,queries,source_predicate):
    """Independent policy evaluator, used after execution only."""
    index={}
    for f in facts:index.setdefault(f['predicate'],set()).add(tuple(f['args']))
    origins=dict(index['edgeFrom']);targets=dict(index['edgeTo'])
    positive={(a,targets[e]) for e,a in origins.items() if (a,) in index[source_predicate]
              and (targets[e],) in index['internalUtilityClass'] and (e,) in index['notExempt']}
    return {q['id']:tuple(q['args']) in positive for q in queries}

def logged(cmd,cwd,out):
    start=time.perf_counter()
    env={k:v for k,v in os.environ.items() if not k.startswith(('NSHRL_','ASHRL_')) and 'API_KEY' not in k}
    env['PYTHONDONTWRITEBYTECODE']='1'
    result=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=180)
    (out/'stdout.log').write_text(result.stdout);(out/'stderr.log').write_text(result.stderr)
    record=dict(command=cmd,returncode=result.returncode,seconds=time.perf_counter()-start)
    save(out/'process.json',record)
    if result.returncode:raise RuntimeError(f'Native execution failed: {out}')
    return record

def native_predict(public,library,out):
    start=time.perf_counter();workspace(public,out,PROTOCOL,core_root());shutil.copy2(library,out/'library.json')
    setup=time.perf_counter()-start
    proc=logged([sys.executable,'-B','-c',"import native_tools as n; n.predict(n.ROOT/'library.json',n.ROOT/'predictions.json')"],out,out)
    result=read(out/'predictions.json')
    return result,dict(setup_seconds=setup,native_process_seconds=proc['seconds'],engine_build_seconds=result['engine_build_seconds'],query_seconds=result['search_seconds'])

def public_snapshot(base,facts,dest,train=None):
    dest.mkdir(parents=True,exist_ok=False)
    for p in base.iterdir():
        if p.is_file() and p.name not in ('facts.json','task.json','train.json'):shutil.copy2(p,dest/p.name)
    spec=read(base/'task.json');spec['schema']['auditTag']=['class'];spec['id']='maintenance_probe'
    save(dest/'task.json',spec);save(dest/'facts.json',facts)
    save(dest/'train.json',[] if train is None else train)

def build(out):
    base=DATA/'cells/policy_v1_s0/public'
    original=read(base/'facts.json')
    irrelevant=original+[dict(predicate='auditTag',args=['c000'])]
    scope=read(DATA/'cells/scope_stress_s0/public/facts.json')+[dict(predicate='auditTag',args=['c000'])]
    revoked=read(DATA/'changes.json')['revoked_exemption_edges']
    exemption=scope+[dict(predicate='notExempt',args=[e]) for e in revoked if ('notExempt',(e,)) not in factset(scope)]
    public_classes=sorted(f['args'][0] for f in original if f['predicate']=='publicClass')
    removed=set(public_classes[::2])
    publicity=[f for f in exemption if not(f['predicate']=='publicClass' and f['args'][0] in removed)]
    versions=dict(base=original,irrelevant=irrelevant,scope=scope,exemption=exemption,publicity=publicity)
    for name,facts in versions.items():public_snapshot(base,facts,out/'inputs'/name)
    libs={}
    for name,cell in [('api','policy_v1_s0'),('public','policy_v2_s0')]:
        source=LIBRARIES/(name+'.json')
        target=out/'libraries'/(name+'.json');target.parent.mkdir(exist_ok=True);shutil.copy2(source,target);libs[name]=target
    save(out/'manifest.json',dict(versions=list(versions),libraries={k:dict(sha256=digest(p),dependencies=sorted(dependencies(read(p)))) for k,p in libs.items()},inputs_sha256=file_hashes(out/'inputs'),interventions=dict(revoked_edges=revoked,public_flags_removed=sorted(removed)),scope='Controlled fact updates with two fixed archived rules; no policy-definition change or online learning; no external-tool claim'))
    return versions,libs

def dependency_experiment(out,versions,libs):
    records=[];query_rows=[]
    for mode in ('always_recompute','dependency_invalidation','no_invalidation'):
        cache={};previous_facts=None;previous_labels={}
        for version,facts in versions.items():
            public=out/'inputs'/version;queries=read(public/'queries.json')
            changed=set() if previous_facts is None else changed_predicates(previous_facts,facts)
            for rule,library in libs.items():
                decision_start=time.perf_counter()
                refresh=previous_facts is None or mode=='always_recompute' or (mode=='dependency_invalidation' and bool(changed&dependencies(read(library))))
                decision_seconds=time.perf_counter()-decision_start
                cost={}
                if refresh:
                    pred,cost=native_predict(public,library,out/'dependency_runs'/mode/version/rule)
                    cache[rule]=pred
                pred=cache[rule]
                decisions={r['id']:r['decision'] for r in pred['rows']}
                labels=oracle(facts,queries,'apiClass' if rule=='api' else 'publicClass')
                must_change={k for k in labels if rule in previous_labels and labels[k]!=previous_labels[rule][k]}
                wrong={k for k in labels if labels[k]!=(decisions[k]=='SUPPORTED')}
                proof_errors=[];checked=0
                for row in pred['rows']:
                    for tree in row['proofs']:
                        checked+=1
                        try:check_tree(tree,row['query'],[r['rule'] for r in read(library)['rules']],facts)
                        except ValueError as exc:proof_errors.append(dict(query=row['id'],error=str(exc)))
                record=dict(mode=mode,version=version,rule=rule,changed_predicates=sorted(changed),recomputed=refresh,decision_seconds=decision_seconds,cost=cost,metrics=score(labels,decisions),answers_required_to_change=len(must_change),missed_answer_updates=len(must_change&wrong),proofs_rechecked_offline=checked,stale_proof_errors=proof_errors)
                records.append(record)
                for q in queries:
                    k=q['id'];query_rows.append(dict(mode=mode,version=version,rule=rule,id=k,positive=labels[k],decision=decisions[k],required_change=k in must_change,missed_update=k in must_change&wrong))
                previous_labels[rule]=labels
            previous_facts=facts
    save(out/'dependency_results.json',records)
    with (out/'per_query.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(query_rows[0]));writer.writeheader();writer.writerows(query_rows)
    return records

def admission_experiment(out):
    base=DATA/'cells/policy_v1_s0/public'
    old=LIBRARIES/'missing_scope.json'
    good=LIBRARIES/'api.json'
    candidates=[('archived_missing_scope',old),('archived_complete_scope',good)]
    facts=read(base/'facts.json');train=read(base/'train.json')
    api={f['args'][0] for f in facts if f['predicate']=='apiClass'}
    save(out/'candidate_protocol.json',dict(order=[n for n,_ in candidates],candidates={n:dict(path=str(p),sha256=digest(p),rule=read(p)['rules'][0]['rule']) for n,p in candidates},generation='Fixed archived candidates; not freshly learned; missing-scope proposal is a controlled bad update',selection='First candidate that passes native training-only admission; unchecked arm picks first without revalidation',test_labels_used_in_selection=False))
    results=[]
    for mode in ('no_revalidation','native_gate_full_training','native_gate_api_only_training'):
        path=out/'admission_runs'/mode
        chosen_train=[r for r in train if r['args'][0] in api] if mode.endswith('api_only_training') else train
        public_snapshot(base,facts,path/'public',chosen_train)
        trials=[];selected=None;library=None
        for name,candidate in candidates:
            if mode=='no_revalidation':selected=name;library=candidate;break
            work=path/name;workspace(path/'public',work,PROTOCOL,core_root())
            save(work/'candidate.json',dict(candidate_rules=[read(candidate)['rules'][0]['rule']],rationale='Controlled update test using archived candidate, no test feedback'))
            logged([sys.executable,'-B','-c',"import native_tools as n; print(n.admit('proof-strategy',n.ROOT/'admission',n.read(n.ROOT/'candidate.json')))"],work,work)
            status=read(work/'admission/source_record.json');trials.append(dict(candidate=name,**status))
            if status['status']=='admitted':selected=name;library=work/'admission/library.json';break
        if library is None:raise RuntimeError('No candidate admitted; do not silently substitute a rule')
        prediction,cost=native_predict(path/'public',library,path/'query')
        queries=read(base/'queries.json');labels=oracle(facts,queries,'apiClass')
        result=dict(mode=mode,training_examples=len(chosen_train),selected=selected,wrong_scope_update_accepted=selected=='archived_missing_scope',trials=trials,cost=cost,metrics=score(labels,{r['id']:r['decision'] for r in prediction['rows']}),proofs=sum(len(r['proofs']) for r in prediction['rows']),checked_facts=sum(c['checked_facts'] for r in prediction['rows'] for c in r['proof_checks']))
        results.append(result)
    save(out/'admission_results.json',results)
    return results

def main(out):
    out.mkdir(parents=True,exist_ok=False)
    before=file_hashes(core_root()/'nshrl')
    shutil.copytree(ROOT,out/'harness',ignore=shutil.ignore_patterns('runs','__pycache__','*.pyc'))
    versions,libs=build(out)
    frozen=file_hashes(out/'inputs');library_hashes=file_hashes(out/'libraries')
    d=dependency_experiment(out,versions,libs);a=admission_experiment(out)
    summary={}
    for mode in ('always_recompute','dependency_invalidation','no_invalidation'):
        rows=[r for r in d if r['mode']==mode and r['version']!='base']
        summary[mode]=dict(update_rule_batches=len(rows),recomputed_rule_batches=sum(r['recomputed'] for r in rows),query_executions=sum(r['metrics']['total'] for r in rows if r['recomputed']),total_query_checks=sum(r['metrics']['total'] for r in rows),correct=sum(r['metrics']['correct'] for r in rows),required_answer_updates=sum(r['answers_required_to_change'] for r in rows),missed_answer_updates=sum(r['missed_answer_updates'] for r in rows),stale_proof_instances=sum(len(r['stale_proof_errors']) for r in rows),native_process_seconds=sum(r['cost'].get('native_process_seconds',0) for r in rows))
    integrity=dict(core_unchanged=before==file_hashes(core_root()/'nshrl'),inputs_unchanged=frozen==file_hashes(out/'inputs'),libraries_unchanged=library_hashes==file_hashes(out/'libraries'),model_calls=0)
    if not all(v for k,v in integrity.items() if k!='model_calls'):raise ValueError('Integrity check failed')
    save(out/'summary.json',dict(dependency=summary,admission=a,integrity=integrity,limits=['New controller with exact fact deltas, not the original Java-file impact prototype.','Two flat positive rules; no recursive dependencies or negation.','No external agent, CodeQL or ArchUnit comparison.','Cached-answer invalidation is not incremental rule learning.','No-invalidation is an intentional fault ablation, not a realistic competitor.','Single small controlled sequence; repeated query/version instances are not independent samples.']))
    print(json.dumps(dict(dependency=summary,admission=[{k:r[k] for k in ('mode','selected','metrics')} for r in a],integrity=integrity),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);main(p.parse_args().output.resolve())
