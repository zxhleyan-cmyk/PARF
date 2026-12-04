# Match rules against facts and count coverage of positive and negative examples.
"""Evaluate learned rules against Popper examples."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

from .models import Example, Literal, Rule, RuleMetrics, is_variable

@dataclass
class FactIndex:
    """Indexes ground facts by predicate and by bound argument positions."""

    by_predicate: Dict[Tuple[str, int], List[Literal]]
    by_argument: Dict[Tuple[str, int, int, str], List[Literal]]


Binding = Dict[str, str]


# Index facts by predicate and argument position.
def build_fact_index(facts: Iterable[Literal]) -> FactIndex:
    # Use predicate, arity, and argument indexes to avoid scanning all facts.
    by_predicate: Dict[Tuple[str, int], List[Literal]] = defaultdict(list)
    by_argument: Dict[Tuple[str, int, int, str], List[Literal]] = defaultdict(list)
    for fact in facts:
        key = (fact.predicate, fact.arity)
        by_predicate[key].append(fact)
        for idx, arg in enumerate(fact.args):
            by_argument[(fact.predicate, fact.arity, idx, arg)].append(fact)
    return FactIndex(by_predicate=dict(by_predicate), by_argument=dict(by_argument))


# Bind the query to the head, then match each body literal.
def covers(rule: Rule, facts: Iterable[Literal], example: Example, fact_index: Optional[FactIndex] = None) -> bool:
    """Return True if a rule covers an example.

    The evaluator performs conjunctive query matching over ground background
    facts. This is sufficient for the architecture rules used in this project.
    """

    if rule.head.predicate != example.literal.predicate:
        return False
    if rule.head.arity != example.literal.arity:
        return False

    binding: Binding = {}
    if not unify_literal(rule.head, example.literal, binding):
        return False

    # Extend the current bindings as each body literal is matched.
    bindings = [binding]
    if fact_index is None:
        fact_index = build_fact_index(facts)
    for lit in rule.body:
        next_bindings: List[Binding] = []
        for current in bindings:
            candidates = indexed_candidates(lit, fact_index, current)
            for fact in matching_candidates(lit, candidates, current):
                new_binding = dict(current)
                # Add a binding when the literal unifies with a fact.
                if unify_literal(lit, fact, new_binding):
                    next_bindings.append(new_binding)
        bindings = next_bindings
        if not bindings:
            # Stop when a body literal has no matching facts.
            return False
    return bool(bindings)


# Use bound arguments to select a smaller set of candidate facts.
def indexed_candidates(lit: Literal, fact_index: FactIndex, binding: Binding) -> List[Literal]:
    """Return candidate facts from the smallest index for a bound argument."""

    all_candidates = fact_index.by_predicate.get((lit.predicate, lit.arity), [])
    candidate_lists: List[List[Literal]] = []
    for idx, arg in enumerate(lit.args):
        value = binding.get(arg) if is_variable(arg) else arg
        if value is None:
            continue
        candidate_lists.append(fact_index.by_argument.get((lit.predicate, lit.arity, idx, value), []))
    if not candidate_lists:
        return all_candidates
    return min(candidate_lists, key=len)


def matching_candidates(lit: Literal, candidates: List[Literal], binding: Binding) -> Iterable[Literal]:
    """Yield facts consistent with bound variables.
    
    For containsMethod(A,M) with A=Class1, inspect only facts whose first
    argument is Class1."""

    for fact in candidates:
        ok = True
        for pattern_arg, fact_arg in zip(lit.args, fact.args):
            if is_variable(pattern_arg):
                bound = binding.get(pattern_arg)
                if bound is not None and bound != fact_arg:
                    ok = False
                    break
            elif pattern_arg != fact_arg:
                ok = False
                break
        if ok:
            yield fact


# Check the predicate and arguments, then update variable bindings.
def unify_literal(pattern: Literal, ground: Literal, binding: Binding) -> bool:
    # Unify a variable pattern with a ground fact or example. For example:
    # A -> pkg, C -> cls。
    if pattern.predicate != ground.predicate or pattern.arity != ground.arity:
        return False
    for left, right in zip(pattern.args, ground.args):
        if is_variable(left):
            existing = binding.get(left)
            if existing is None:
                binding[left] = right
            elif existing != right:
                # Repeated variables must bind to the same constant.
                return False
        elif left != right:
            return False
    return True


# Count positive hits and false hits on negative examples.
def evaluate_rule(
    rule: Rule,
    facts: Iterable[Literal],
    examples: Iterable[Example],
    fact_index: Optional[FactIndex] = None,
) -> RuleMetrics:
    # Count TP and FN on positives, and FP and TN on negatives.
    tp = fp = tn = fn = 0
    facts_list = list(facts)
    if fact_index is None:
        fact_index = build_fact_index(facts_list)
    for ex in examples:
        predicted = covers(rule, facts_list, ex, fact_index=fact_index)
        if ex.positive and predicted:
            tp += 1
        elif ex.positive and not predicted:
            fn += 1
        elif not ex.positive and predicted:
            fp += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    accuracy = (tp + tn) / (tp + fp + tn + fn) if tp + fp + tn + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return RuleMetrics(tp=tp, fp=fp, tn=tn, fn=fn, precision=precision, recall=recall, accuracy=accuracy, f1=f1)


# Count an example as covered if any rule covers it.
def evaluate_rule_set(rules: Iterable[Rule], facts: Iterable[Literal], examples: Iterable[Example]) -> RuleMetrics:
    """Count an example as covered when any clause in the rule set covers it."""

    rules_list = list(rules)
    facts_list = list(facts)
    fact_index = build_fact_index(facts_list)
    tp = fp = tn = fn = 0
    for ex in examples:
        predicted = any(covers(rule, facts_list, ex, fact_index=fact_index) for rule in rules_list)
        if ex.positive and predicted:
            tp += 1
        elif ex.positive and not predicted:
            fn += 1
        elif not ex.positive and predicted:
            fp += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    accuracy = (tp + tn) / (tp + fp + tn + fn) if tp + fp + tn + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return RuleMetrics(tp=tp, fp=fp, tn=tn, fn=fn, precision=precision, recall=recall, accuracy=accuracy, f1=f1)


# Score each rule and choose the highest-ranked candidate.
def choose_best_rule(
    rules: Iterable[Rule],
    facts: Iterable[Literal],
    examples: Iterable[Example],
) -> Optional[Tuple[Rule, RuleMetrics]]:
    scored = []
    facts_list = list(facts)
    examples_list = list(examples)
    fact_index = build_fact_index(facts_list)
    for rule in rules:
        metrics = evaluate_rule(rule, facts_list, examples_list, fact_index=fact_index)
        # Rank by F1, accuracy, precision, then shorter rule bodies.
        scored.append((metrics.f1, metrics.accuracy, metrics.precision, -len(rule.body), rule, metrics))
    if not scored:
        return None
    scored.sort(key=lambda item: item[:4], reverse=True)
    return scored[0][4], scored[0][5]

def weighted_rule(rule: Rule, metrics: RuleMetrics, llm_confidence: float = 0.5) -> Rule:
    """Attach a probability-like confidence weight to a rule."""

    # The symbolic score dominates. LLM confidence only breaks ties and reflects
    # how strongly the guidance layer supported the candidate.
    weight = 0.8 * metrics.f1 + 0.2 * llm_confidence
    return Rule(rule.head, rule.body, confidence=max(0.0, min(1.0, weight)), source=rule.source)
