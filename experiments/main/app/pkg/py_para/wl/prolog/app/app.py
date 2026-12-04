# Parse facts and rules, then check predicates and endpoint arguments.
from para.prolog import parse_literal, parse_rule

literal = parse_literal("edge(a,b).")
rule = parse_rule("path(A,B) :- edge(A,B).")
assert literal.predicate == "edge"
assert rule.head.predicate == "path"
print("OK prolog_parse", literal.args[0], literal.args[1])
