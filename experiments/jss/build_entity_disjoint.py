from __future__ import annotations
import gzip, hashlib, json, random, re, shutil
from pathlib import Path

ROOT = Path('/workspace/ILPandLLM/SUPPLEMENTARY_final/artifact')
OUT = Path('/workspace/IRL/PARF_JSS_supplementary_20261126')
CASES = {
    'canCallClass': ROOT/'data/cases/spring_canCallClass_s0',
    'isAllowedToUse': ROOT/'data/cases/spring_isAllowedToUse_s0',
    'overridesMethod': ROOT/'data/cases/spring_overridesMethod_s0',
}
FACT = ROOT/'data/facts/8860e2eb192d1b0c.pl.gz'

def parse_examples(path):
    rows=[]
    pat=re.compile(r'^(pos|neg)\(([^()]+)\(([^()]*)\)\)\.\s*$')
    for line in path.read_text().splitlines():
        m=pat.match(line.strip())
        if not m: continue
        rawargs=m.group(3)
        rows.append({'label':m.group(1)=='pos','line':line.strip(),'args':tuple(x.strip() for x in rawargs.split(','))})
    return rows

def group_key(row): return row['args'][0]

def choose(rows, seed):
    by={}
    for r in rows: by.setdefault(group_key(r),[]).append(r)
    groups=list(by.values())
    # Exact counts are required because every source entity must occur in only
    # one split and the original protocol uses 50/100 training examples.
    # Dynamic programming finds a subset of whole entities with exactly those
    # counts, avoiding the greedy choice that can strand the test split.
    rng=random.Random(seed); rng.shuffle(groups)
    dp={(0,0): []}
    for g in groups:
        gp=sum(r['label'] for r in g); gn=sum(not r['label'] for r in g)
        if gp>50 or gn>100: continue
        snapshot=list(dp.items())
        for (p,n), chosen in snapshot:
            key=(p+gp,n+gn)
            if key[0]<=50 and key[1]<=100 and key not in dp:
                dp[key]=chosen+[g]
        if (50,100) in dp: break
    if (50,100) not in dp: return None
    train_groups=dp[(50,100)]
    train_keys={group_key(r) for g in train_groups for r in g}
    test_groups=[g for g in groups if group_key(g[0]) not in train_keys]
    train_pool=[r for g in train_groups for r in g]
    test_pool=[r for g in test_groups for r in g]
    if len([r for r in test_pool if r['label']])<150 or len([r for r in test_pool if not r['label']])<300: return None
    rr=random.Random(seed+10000)
    pos=[r for r in train_pool if r['label']]; neg=[r for r in train_pool if not r['label']]
    rr.shuffle(pos); rr.shuffle(neg); train=pos[:50]+neg[:100]
    pos=[r for r in test_pool if r['label']]; neg=[r for r in test_pool if not r['label']]
    rr.shuffle(pos); rr.shuffle(neg); test=pos[:150]+neg[:300]
    rr.shuffle(train); rr.shuffle(test)
    return train,test,sorted({group_key(r) for r in train}),sorted({group_key(r) for r in test})

def main():
    outmeta={'fact_file':str(FACT),'fact_sha256':hashlib.sha256(FACT.read_bytes()).hexdigest(),'targets':{}}
    for target,case in CASES.items():
        rows=parse_examples(case/'train.pl')+parse_examples(case/'test.pl')
        for seed in range(1000):
            result=choose(rows,seed)
            if result: break
        else: raise RuntimeError(f'could not construct split for {target}')
        train,test,train_entities,test_entities=result
        td=OUT/'tasks'/target
        if td.exists(): shutil.rmtree(td)
        (td/'train').mkdir(parents=True); (td/'test').mkdir(parents=True)
        for split,data in [('train',train),('test',test)]:
            d=td/split; shutil.copy2(case/'bias.pl',d/'bias.pl')
            with (d/'exs.pl').open('w') as f:
                f.write('% Entity-disjoint source split, generated 2026-11-26\n')
                for row in data: f.write(row['line']+'\n')
            with gzip.open(FACT,'rt',encoding='utf-8') as src, (d/'bk.pl').open('w') as dst: shutil.copyfileobj(src,dst)
        outmeta['targets'][target]={'case':str(case),'seed':seed,'train_positive':sum(r['label'] for r in train),'train_negative':sum(not r['label'] for r in train),'test_positive':sum(r['label'] for r in test),'test_negative':sum(not r['label'] for r in test),'train_entities':train_entities,'test_entities':test_entities,'train_sha256':hashlib.sha256((td/'train/exs.pl').read_bytes()).hexdigest(),'test_sha256':hashlib.sha256((td/'test/exs.pl').read_bytes()).hexdigest()}
    (OUT/'split_manifest.json').write_text(json.dumps(outmeta,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:{x:y for x,y in v.items() if x not in ('train_entities','test_entities')} for k,v in outmeta['targets'].items()},indent=2))
if __name__=='__main__': main()
