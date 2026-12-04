"""Check syntactic preservation of the guarded call pattern in selected rules."""
from itertools import permutations

from Rulelearning.nshrl.prolog import parse_rule

REFERENCE_SPINE = (
    ("containsClass", ("A", "C1")), ("containsMethod", ("C1", "M1")),
    ("callsMethod", ("M1", "M2")), ("containsMethod", ("C2", "M2")),
    ("containsClass", ("B", "C2")),
)

def condition_fidelity(rule_text, guard):
    if not rule_text:
        return {"classification": "not_admitted"}
    rule = parse_rule(rule_text)
    left, right = rule.head.args
    atoms = {(p.predicate, p.args) for p in rule.body}
    variables = sorted({arg for _,args in atoms for arg in args
                        if arg not in (left,right) and arg[0].isupper()})
    spine = False
    both = False
    for inner in permutations(variables, 4):
        binding = dict(zip(("A","B","C1","M1","M2","C2"), (left,right,*inner)))
        mapped = {(p, tuple(binding[n] for n in args)) for p,args in REFERENCE_SPINE}
        if mapped <= atoms:
            spine = True
            if (guard,(binding["C1"],binding["C2"])) in atoms:
                both = True
                break
    return dict(classification="reference_conditions_present" if both else "proxy_rule",
                reference_spine_present=spine, chord_on_reference_spine=both,
                call_predicate_present=any(p=="callsMethod" for p,_ in atoms),
                guard_predicate_present=any(p==guard for p,_ in atoms))
