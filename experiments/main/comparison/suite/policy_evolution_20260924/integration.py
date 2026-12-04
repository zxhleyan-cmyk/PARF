"""Measure common CSV-to-facts integration, separately from model execution."""
import csv
import hashlib
import json
from pathlib import Path
import statistics
import time

ROOT=Path(__file__).resolve().parent

def convert(code_facts,config,entities):
    facts={(f['predicate'],tuple(f['args'])) for f in code_facts if f['predicate'] in ('edgeFrom','edgeTo','notExempt')}
    mappings={}
    for row in config:
        cls,module,role=row['class_id'],row['module_id'],row['role']
        if cls not in entities:raise ValueError('Unknown class in module configuration')
        if cls in mappings and mappings[cls]!=module:raise ValueError('Conflicting module membership')
        if role not in ('api','internal','ordinary'):raise ValueError('Unknown configuration role')
        mappings[cls]=module
        facts.add(('moduleMember',(cls,module)))
        if role=='api':facts.add(('restrictedModule',(module,)))
        if role=='internal':facts.add(('internalModule',(module,)))
    endpoints={f['args'][1] for f in code_facts if f['predicate'] in ('edgeFrom','edgeTo')}
    if not endpoints<=mappings.keys():raise ValueError('Missing module mapping for dependency endpoints')
    return [dict(predicate=p,args=list(a)) for p,a in sorted(facts)]

def main(out):
    out.mkdir(parents=True,exist_ok=False);data=ROOT/'data/v1'
    timings=[];facts=None
    for _ in range(20):
        start=time.perf_counter()
        with (data/'module_overlay.csv').open() as f:config=list(csv.DictReader(f))
        source=json.loads((data/'cells/policy_v1_s0/public/facts.json').read_text())
        entities=json.loads((data/'cells/policy_v1_s0/public/entities.json').read_text())
        facts=convert(source,config,entities);timings.append(time.perf_counter()-start)
    expected=json.loads((data/'cells/cross_source_s0/public/facts.json').read_text())
    if facts!=expected:raise ValueError('Reconstructed cross-source facts differ')
    mutations={
      'unknown_class':config+[dict(config[0],class_id='does_not_exist')],
      'conflicting_module':config+[dict(config[0],module_id='conflicting')],
      'missing_mapping':config[1:],
      'unknown_role':[dict(config[0],role='unknown')]+config[1:]}
    checks={}
    for name,rows in mutations.items():
        try:convert(source,rows,entities);checks[name]=dict(rejected=False)
        except ValueError as exc:checks[name]=dict(rejected=True,error=str(exc))
    (out/'facts.json').write_text(json.dumps(facts,indent=2)+'\n')
    report=dict(facts=len(facts),config_rows=len(config),matches_frozen_input=True,timings=timings,median_seconds=statistics.median(timings),checks=checks,human_preparation_time=None,scope='Common experimental CSV adapter, not built-in PARF extraction; excludes Java compilation/bytecode extraction and human policy authoring',adapter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main(ROOT/'integration/v1')
