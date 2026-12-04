"""Read frozen seed-0 outputs and facts; do not rerun learning or alter labels."""
import csv
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
ART = Path('/workspace/ILPandLLM/SUPPLEMENTARY_final/artifact')
sys.path.insert(0, str(ART / 'source'))
from Rulelearning.nshrl.prolog import parse_fact_line

case = ART / 'data/cases/spring_isAllowedToUse_s0'
facts = ART / 'data/facts/8860e2eb192d1b0c.pl.gz'
cross = ROOT / 'external_oracle/spring_comparison.json'
data = json.loads(cross.read_text())
rows = [r for r in data['rows'] if r['target'] == 'isAllowedToUse']
expected = {r['query'].rstrip('.'):r for r in json.loads((case/'expected.json').read_text())['rows']}
classes = defaultdict(set)
methods = defaultdict(set)
imports, calls = [], []
with gzip.open(facts, 'rt') as f:
    for line in f:
        if not line.startswith(('containsClass(', 'containsMethod(', 'importsClass(', 'callsMethod(')):
            continue
        x = parse_fact_line(line)
        if x is None:
            continue
        a,b = x.args
        if x.predicate == 'containsClass': classes[a].add(b)
        elif x.predicate == 'containsMethod': methods[a].add(b)
        elif x.predicate == 'importsClass': imports.append((a,b))
        else: calls.append((a,b))
package_of_class = defaultdict(set)
package_of_method = defaultdict(set)
for p,cs in classes.items():
    for c in cs:
        package_of_class[c].add(p)
        for m in methods[c]: package_of_method[m].add(p)
import_paths, call_paths = {}, {}
for a,b in imports:
    for pa in package_of_class[a]:
        for pb in package_of_class[b]: import_paths.setdefault((pa,pb),(a,b))
for a,b in calls:
    for pa in package_of_method[a]:
        for pb in package_of_method[b]: call_paths.setdefault((pa,pb),(a,b))
oracle_calls = json.loads((ROOT/'external_oracle/spring_calls.json').read_text())['#select']['tuples']
oracle_imports = json.loads((ROOT/'external_oracle/spring_imports.json').read_text())['#select']['tuples']
cq_calls = {(r[3],r[4]) for r in oracle_calls}
cq_imports = {tuple(r) for r in oracle_imports}
results = []
for row in rows:
    q = row['query']
    assert (expected[q]['decision'] == 'SUPPORTED') == row['parf']
    a,b = q[q.index('(')+1:-1].split(',')
    pair = (a,b)
    mapped = tuple(row['mapped_pair'])
    assert row['oracle'] == (mapped in cq_calls or mapped in cq_imports)
    results.append(dict(query=q, eligible=row['eligible'], reference=row['gold'],
        parf_decision=expected[q]['decision'], codeql=row['oracle'],
        archived_import_path=pair in import_paths,
        archived_call_path=pair in call_paths,
        call_witness=json.dumps(call_paths.get(pair)),
        codeql_call=mapped in cq_calls, codeql_import=mapped in cq_imports))
flips = [r for r in results if r['eligible'] and r['reference'] and r['parf_decision']=='INCONCLUSIVE' and not r['codeql']]
abstentions = [r for r in results if r['reference'] and r['parf_decision']=='INCONCLUSIVE']
assert len(flips)==25
assert all(not r['archived_import_path'] and r['archived_call_path'] for r in flips)
assert len(abstentions)==27
assert all(not r['archived_import_path'] and r['archived_call_path'] for r in abstentions)
for name,rr in [('all_450_queries.csv',results),('flipped_25_queries.csv',flips)]:
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(rr)
summary = dict(target='isAllowedToUse',seed=0,test_queries=len(rows),mapped=sum(r['eligible'] for r in rows),
    reference_positive=sum(r['gold'] for r in rows),reference_positive_abstentions=len(abstentions),
    ref1_parf_inconclusive_codeql0=len(flips),
    ref1_parf_inconclusive_codeql1=sum(r['eligible'] and r['reference'] and r['parf_decision']=='INCONCLUSIVE' and r['codeql'] for r in results),
    flips_without_archived_import_path=sum(not r['archived_import_path'] for r in flips),
    flips_with_archived_call_path=sum(r['archived_call_path'] for r in flips),
    mapped_joint_counts=[dict(reference=ref,parf_supported=parf,codeql=cq,count=n) for (ref,parf,cq),n in sorted(Counter((r['gold'],r['parf'],r['oracle']) for r in rows if r['eligible']).items())],
    selected_rule=json.loads((case/'rules.json').read_text())['rules'][0]['rule'],
    source_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [cross,facts,case/'expected.json',case/'test.pl',case/'rules.json',ROOT/'external_oracle/spring_calls.json',ROOT/'external_oracle/spring_imports.json']},
    caveats=data['limitations'])
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ('source_sha256','caveats')},indent=2))
print('25-query list:',OUT/'flipped_25_queries.csv')
