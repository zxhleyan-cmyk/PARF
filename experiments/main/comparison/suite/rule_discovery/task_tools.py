"""Small discovery-tool entry point; complete facts remain queryable on disk."""
import json
import sys
from native_tools import ROOT, main, read

if sys.argv[1:] == ['show']:
    for name in ('task', 'train', 'queries'):
        print(name + ': ' + json.dumps(read(ROOT/'public'/f'{name}.json')))
    facts=read(ROOT/'public/facts.json')
    print('fact_count:',len(facts))
    print('sample_facts:',json.dumps(facts[:12]))
    print('Read/filter all facts with Python from public/facts.json; names are in public/entities.json.')
    print('No target rule, intended conjunction, or test label is available. Infer the rule from TRAIN examples.')
else:
    main()
