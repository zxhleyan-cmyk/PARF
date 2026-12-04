import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'src'))
from parf_rebuttal.checks import validate_public
from build import truth, PATTERNS

def read(p):return json.loads(p.read_text())

def imperative(facts,kind):
    """Non-join implementation used to check the generated reference labels."""
    rows={}
    for f in facts:rows.setdefault(f['predicate'],set()).add(tuple(f['args']))
    ef=dict(rows['edgeFrom']);et=dict(rows['edgeTo']);allowed={a[0] for a in rows['notExempt']}
    if kind=='cross_source':
        modules=dict(rows['moduleMember'])
        source={a for a,m in modules.items() if (m,) in rows['restrictedModule']}
        target={a for a,m in modules.items() if (m,) in rows['internalModule']}
    else:
        source={a[0] for a in rows['publicClass' if kind=='policy_v2' else 'apiClass']}
        target={a[0] for a in rows['internalUtilityClass']}
    return {(a,et[e]) for e,a in ef.items() if e in allowed and a in source and et[e] in target}

class DataTests(unittest.TestCase):
    def setUp(self):
        self.data=ROOT.parents[1]/'data/policy_v1'
        PATTERNS.update({k:[(p,tuple(a)) for p,a in v] for k,v in read(self.data/'patterns.json').items()})
    def test_public_schema_no_labels_and_hashes(self):
        for cell in (self.data/'cells').iterdir():validate_public(cell/'public',read(cell/'manifest.json')['public_hashes'])
    def test_independent_labels(self):
        for cell in (self.data/'cells').iterdir():
            kind=cell.name[:-3];kind='policy_v1' if kind=='scope_stress' else kind
            facts=read(cell/'public/facts.json');expected=imperative(facts,kind)
            self.assertEqual(expected,truth(facts,kind))
            queries=read(cell/'public/queries.json');labels=read(cell/'private/labels.json')
            self.assertEqual(labels,{q['id']:tuple(q['args']) in expected for q in queries})
    def test_source_disjoint(self):
        for cell in (self.data/'cells').iterdir():
            train=read(cell/'public/train.json');test=read(cell/'public/queries.json')
            self.assertFalse({r['args'][0] for r in train}&{r['args'][0] for r in test})
    def test_both_classes_present(self):
        for cell in (self.data/'cells').iterdir():self.assertEqual(set(read(cell/'private/labels.json').values()),{True,False})
    def test_non_api_dependency_counterexamples_present(self):
        cell=self.data/'cells/policy_v1_s0';facts=read(cell/'public/facts.json')
        api={f['args'][0] for f in facts if f['predicate']=='apiClass'}
        self.assertTrue(any(f['predicate']=='edgeFrom' and f['args'][1] not in api for f in facts))
    def test_changed_policy_changes_labels(self):
        a=read(self.data/'cells/policy_v1_s0/private/labels.json');b=read(self.data/'cells/policy_v2_s0/private/labels.json')
        self.assertEqual(set(a),set(b));self.assertTrue(any(a[k]!=b[k] for k in a))
    def test_stress_changes_only_api_facts(self):
        a=read(self.data/'cells/policy_v1_s0/public/facts.json');b=read(self.data/'cells/scope_stress_s0/public/facts.json')
        self.assertEqual([f for f in a if f['predicate']!='apiClass'],[f for f in b if f['predicate']!='apiClass'])

if __name__=='__main__':unittest.main()
