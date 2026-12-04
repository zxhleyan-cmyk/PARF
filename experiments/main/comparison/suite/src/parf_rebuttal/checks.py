from __future__ import annotations

from collections import Counter
from pathlib import Path

from .common import file_hashes, import_core, read_json


PUBLIC_FILES = {"task.json", "facts.json", "fact_provenance.json", "entities.json", "train.json", "queries.json"}


def validate_public(public: Path, expected_hashes: dict | None = None):
    hashes = file_hashes(public)
    if set(hashes) != PUBLIC_FILES:
        raise ValueError("Public task must contain exactly the declared six files")
    if expected_hashes is not None and hashes != expected_hashes:
        raise ValueError("Public data changed after preparation")
    task, queries, train = (read_json(public / file) for file in ("task.json", "queries.json", "train.json"))
    if len({r["id"] for r in queries}) != len(queries):
        raise ValueError("Duplicate query ID")
    if any(set(row) != {"id", "args"} or len(row["args"]) != 2 for row in queries):
        raise ValueError("Query contains labels, proof, or unexpected fields")
    if any(set(row) != {"args", "positive"} or type(row["positive"]) is not bool for row in train):
        raise ValueError("Malformed training example")
    train_keys = [tuple(row["args"]) for row in train]
    test_keys = [tuple(row["args"]) for row in queries]
    if len(set(train_keys)) != len(train_keys) or len(set(test_keys)) != len(test_keys):
        raise ValueError("Duplicate query pair")
    if set(train_keys) & set(test_keys):
        raise ValueError("Train/test overlap")
    for row in read_json(public / "facts.json"):
        if set(row) != {"predicate", "args"} or row["predicate"] not in task["schema"]:
            raise ValueError("Unknown predicate or target answer in facts")
        if len(row["args"]) != len(task["schema"][row["predicate"]]):
            raise ValueError("Fact arity mismatch")
    return hashes


def metrics(expected: dict[str, bool], decisions: dict[str, str]):
    if set(expected) != set(decisions):
        raise ValueError("Missing or unexpected predictions; do not turn execution failures into negatives")
    if any(value not in {"SUPPORTED", "INCONCLUSIVE"} for value in decisions.values()):
        raise ValueError("Invalid decision")
    tp = sum(expected[k] and decisions[k] == "SUPPORTED" for k in expected)
    fp = sum(not expected[k] and decisions[k] == "SUPPORTED" for k in expected)
    fn = sum(expected[k] and decisions[k] == "INCONCLUSIVE" for k in expected)
    tn = sum(not expected[k] and decisions[k] == "INCONCLUSIVE" for k in expected)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "positive_abstention": fn / (tp + fn) if tp + fn else None,
            "negative_non_support": tn / (tn + fp) if tn + fp else None,
            "accuracy": (tp + tn) / len(expected) if expected else None}


def check_tree(trace: dict, expected_goal: str, allowed_rules: list[str], fact_rows: list[dict]):
    """Validate ground derivations without calling the production proof search.

    The syntax parser is shared; rule instantiation and tree checking are separate.
    Child order is immaterial, but multiplicity and shared-variable bindings matter.
    """
    import_core()
    from nshrl.models import is_variable
    from nshrl.prolog import parse_literal, parse_rule

    facts = {(row["predicate"], tuple(row["args"])) for row in fact_rows}
    rule_set = set(allowed_rules)
    checked = []

    def bind(pattern, ground, binding):
        if pattern.predicate != ground.predicate or pattern.arity != ground.arity:
            return None
        result = dict(binding)
        for variable, value in zip(pattern.args, ground.args):
            if is_variable(value):
                return None
            if is_variable(variable):
                if variable in result and result[variable] != value:
                    return None
                result[variable] = value
            elif variable != value:
                return None
        return result

    def match_body(patterns, remaining, binding):
        if not patterns:
            return not remaining
        for index, ground in enumerate(remaining):
            next_binding = bind(patterns[0], ground, binding)
            if next_binding is not None and match_body(patterns[1:], remaining[:index] + remaining[index + 1:], next_binding):
                return True
        return False

    def visit(node, depth=0):
        if depth > 20:
            raise ValueError("Excessive proof depth")
        goal = parse_literal(node["goal"])
        if any(is_variable(arg) for arg in goal.args):
            raise ValueError("Ungrounded node")
        if node.get("kind") == "edb_fact":
            fact = parse_literal(node["fact"])
            if fact != goal or (fact.predicate, fact.args) not in facts or node.get("subproofs"):
                raise ValueError("Missing or altered ground fact")
            checked.append((fact.predicate, fact.args))
        elif node.get("kind") == "derived_rule":
            if node.get("rule") not in rule_set:
                raise ValueError("Rule not in frozen admitted library")
            rule = parse_rule(node["rule"])
            children = [visit(child, depth + 1) for child in node.get("subproofs", [])]
            binding = bind(rule.head, goal, {})
            if binding is None or not match_body(list(rule.body), children, binding):
                raise ValueError("Rule substitution/body does not derive this node")
        else:
            raise ValueError("Unknown node kind")
        return goal

    if visit(trace) != parse_literal(expected_goal):
        raise ValueError("Proof belongs to another query")
    return {"valid": True, "checked_facts": len(checked), "distinct_checked_facts": len(Counter(checked))}
