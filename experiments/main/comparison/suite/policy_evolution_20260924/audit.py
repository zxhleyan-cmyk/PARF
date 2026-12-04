"""Offline scoring/replay; never supplies held-out labels to a method."""
import argparse
import csv
import difflib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent;SUITE=ROOT.parent
sys.path.insert(0,str(SUITE/'independent_agent_20260924'))
from evaluate import delivered, decisions, score, parse_fact, hashes
sys.path.insert(0,str(SUITE/'rule_discovery'))
from common import read,save,core_root
from prepare import workspace

def pattern_witness(pattern,args,facts):
    def walk(i,b):
        if i==len(pattern):return True
        p,variables=pattern[i]
        for pred,values in facts:
            if pred!=p:continue
            n=dict(b)
            for v,x in zip(variables,values):
                if v in n and n[v]!=x:break
                n[v]=x
            else:
                if walk(i+1,n):return True
        return False
    return walk(0,dict(X=args[0],Y=args[1]))

def audit_rows(cell,rows,agent=False):
    labels=read(cell/'private/labels.json');queries={q['id']:q for q in read(cell/'public/queries.json')}
    pred=decisions(rows,queries) if agent else {r['id']:r['decision'] for r in rows}
    result={'metrics':score(labels,pred)}
    result['queries']=[dict(id=k,args=queries[k]['args'],positive=labels[k],decision=pred[k],correct=labels[k]==(pred[k]=='SUPPORTED')) for k in labels]
    if agent:
        facts={(f['predicate'],tuple(f['args'])) for f in read(cell/'public/facts.json')}
        kind=cell.name[:-3];kind='policy_v1' if kind=='scope_stress' else kind
        pattern=read(ROOT/'data/v1/patterns.json')[kind];checks=[]
        for r in rows:
            cited=set();malformed=0
            for text in r['evidence']:
                try:cited.add(parse_fact(text))
                except ValueError:malformed+=1
            checks.append(dict(id=r['id'],missing=len(cited-facts),malformed=malformed,valid_witness=(not malformed and not(cited-facts) and pattern_witness(pattern,queries[r['id']]['args'],cited)) if r['decision']=='SUPPORTED' else None))
        result['evidence_checks']=checks
    facts=read(cell/'public/facts.json');api={f['args'][0] for f in facts if f['predicate']=='apiClass'}
    if api:
        result['by_source_scope']={}
        for name,flag in [('api',True),('non_api',False)]:
            ids={k for k,q in queries.items() if (q['args'][0] in api)==flag}
            if ids:result['by_source_scope'][name]=score({k:labels[k] for k in ids},{k:pred[k] for k in ids})
    return result

def replay_agent(source,cell,out):
    out.mkdir(parents=True,exist_ok=False);work=out/'work';work.mkdir()
    for p in source.glob('*.py'):shutil.copy2(p,work/p.name)
    if not (work/'solve.py').exists():return dict(status='no_reusable_solve_py')
    shutil.copytree(cell/'public',work/'public')
    cmd=['bwrap','--unshare-user','--unshare-pid','--unshare-net','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--symlink','usr/bin','/bin','--proc','/proc','--dev','/dev','--tmpfs','/tmp','--bind',str(work),'/work','--ro-bind',str(work/'public'),'/work/public','--chdir','/work','--clearenv','--setenv','PATH','/usr/bin:/bin','python3','solve.py','--public','public','--output','answers.json']
    start=time.perf_counter()
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=120);code=r.returncode;stdout=r.stdout;stderr=r.stderr
    except subprocess.TimeoutExpired:code=None;stdout='';stderr='Replay timeout'
    (out/'stdout.log').write_text(stdout);(out/'stderr.log').write_text(stderr)
    record=dict(command=cmd,returncode=code,seconds=time.perf_counter()-start,network=False,model=False,parf=False)
    if code==0 and (work/'answers.json').exists():
        try:record.update(audit_rows(cell,read(work/'answers.json')['predictions'],True))
        except (ValueError,KeyError,TypeError) as exc:record['invalid_delivery']=str(exc)
    save(out/'status.json',record);return record

def replay_parf(library,cell,out):
    protocol=dict(threshold=1.0,training_only=False,search=dict(max_depth=10,max_proofs=5,max_states=20000,max_paths=5,max_edges_per_node=120))
    workspace(cell/'public',out,protocol,core_root())
    shutil.copy2(library,out/'library.json')
    cmd=[sys.executable,'-B','-c',"import native_tools; native_tools.predict(native_tools.ROOT/'library.json',native_tools.ROOT/'predictions.json')"]
    start=time.perf_counter();r=subprocess.run(cmd,cwd=out,capture_output=True,text=True,timeout=120)
    (out/'stdout.log').write_text(r.stdout);(out/'stderr.log').write_text(r.stderr)
    record=dict(returncode=r.returncode,seconds=time.perf_counter()-start,learning=False)
    if r.returncode==0:record.update(audit_rows(cell,read(out/'predictions.json')['rows']))
    save(out/'status.json',record);return record

def audit(run,out):
    out.mkdir(parents=True,exist_ok=False);records=[]
    frozen=read(run/'protocol.json')['data_hashes']
    if hashes(ROOT/'data/v1')!=frozen:raise ValueError('Frozen dataset changed')
    for name in ('policy_v1_s0','policy_v2_s0','cross_source_s0'):
        cell=ROOT/'data/v1/cells'/name;record=dict(cell=name)
        parf=run/'parf'/name
        if (parf/'summary.json').exists():record['parf']=read(parf/'summary.json')
        if (parf/'predictions.json').exists():record['parf_scored']=audit_rows(cell,read(parf/'predictions.json')['rows'])
        agent=run/'agent/runs'/name;record['agent']={}
        if (agent/'status.json').exists():
            status=read(agent/'status.json');record['agent']['process']=status
            if status['returncode']==0 and not status['timed_out'] and not status['transport_errors']:
                try:
                    rows=delivered(agent/'work');record['agent'].update(audit_rows(cell,rows,True))
                    record['agent']['replay']=replay_agent(agent/'work',cell,out/(name+'_agent_replay'))
                except (ValueError,KeyError,TypeError,FileNotFoundError) as exc:record['agent']['invalid_delivery']=str(exc)
        else:record['agent']['not_executed']='See protocol smoke status'
        calls=list((run/'parf_calls'/name).glob('*_backend.json'))
        record['parf_model_usage']={k:sum(read(p).get('usage',{}).get(k,0) for p in calls) for k in ('prompt_tokens','completion_tokens')}
        record['parf_model_calls']=len(calls)
        records.append(record)
    for name in ('policy_v2_s0','scope_stress_s0'):
        cell=ROOT/'data/v1/cells'/name;r=dict(cell=name,mode='frozen_policy_v1')
        lib=run/'parf/policy_v1_s0/work/selected_library.json'
        if lib.exists():r['parf']=replay_parf(lib,cell,out/(name+'_frozen_parf'))
        source=run/'agent/runs/policy_v1_s0/work'
        if (source/'solve.py').exists():r['agent']=replay_agent(source,cell,out/(name+'_frozen_agent'))
        else:r['agent']=dict(status='No v1 reusable program')
        records.append(r)
    delta={}
    for method in ('parf','agent'):
        if method=='parf':paths=[run/'parf'/n/'work/selected_library.json' for n in ('policy_v1_s0','policy_v2_s0')]
        else:paths=[run/'agent/runs'/n/'work/solve.py' for n in ('policy_v1_s0','policy_v2_s0')]
        if all(p.exists() for p in paths):
            lines=list(difflib.unified_diff(paths[0].read_text().splitlines(),paths[1].read_text().splitlines(),fromfile='v1',tofile='v2'))
            (out/(method+'_change.diff')).write_text('\n'.join(lines)+'\n')
            delta[method]=dict(added=sum(l.startswith('+') and not l.startswith('+++') for l in lines),removed=sum(l.startswith('-') and not l.startswith('---') for l in lines))
    rows=[]
    for r in records:
        for method,value in [('parf',r.get('parf_scored',r.get('parf',{}))),('agent',r.get('agent',{}))]:
            for row in value.get('queries',[]):rows.append(dict(cell=r['cell'],mode=r.get('mode','new_discovery'),method=method,**row))
    if rows:
        with (out/'per_query.csv').open('x',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    save(out/'summary.json',dict(records=records,changes=delta,inputs_unchanged=True))
    print(json.dumps([dict(cell=r['cell'],mode=r.get('mode'),parf=r.get('parf_scored',r.get('parf',{})).get('metrics'),agent=r.get('agent',{}).get('metrics'),agent_error=r.get('agent',{}).get('invalid_delivery')) for r in records],indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.run.resolve(),a.output.resolve())
