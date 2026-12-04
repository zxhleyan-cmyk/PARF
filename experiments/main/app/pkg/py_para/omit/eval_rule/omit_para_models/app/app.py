# Check positive and negative coverage for a simple edge rule.
from para.evaluate import evaluate_rule
from para.models import Example, Literal, Rule

facts = [Literal("edge", ("a", "b"))]
examples = [
    Example(Literal("path", ("a", "b")), True),
    Example(Literal("path", ("b", "a")), False),
]
rule = Rule(Literal("path", ("A", "B")), (Literal("edge", ("A", "B")),))
metrics = evaluate_rule(rule, facts, examples)
assert metrics.tp == 1 and metrics.tn == 1 and metrics.f1 == 1.0
print("OK evaluate_rule", metrics.f1)
