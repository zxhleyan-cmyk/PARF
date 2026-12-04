"""Add typed conditions and one-hop relational branches to candidate paths."""
from itertools import combinations

from .models import Literal, Rule, is_variable
def _expand_bound_guards(task, rules, selected, max_candidates=1024):
    if max_candidates < len(rules):
        raise ValueError('Candidate cap must preserve all base candidates')
    output, seen = [], set()

    def add(rule):
        key = (rule.head, rule.body)
        if key not in seen:
            seen.add(key)
            output.append(rule)

    for rule in rules:
        add(rule)
    specifications = {spec.name: spec for spec in task.predicates.values()}
    unary = sorted((spec for spec in specifications.values()
                    if spec.name in selected and spec.arity == 1 and len(spec.types) == 1),
                   key=lambda spec: spec.name)
    bases = []
    for rule in rules:
        variable_types = {}
        compatible = True
        for literal in (rule.head,) + rule.body:
            spec = task.target if literal is rule.head else specifications.get(literal.predicate)
            if spec is None or len(spec.types) != literal.arity:
                compatible = False
                break
            for argument, kind in zip(literal.args, spec.types):
                if is_variable(argument) and variable_types.setdefault(argument, kind) != kind:
                    compatible = False
        bound = {v for literal in rule.body for v in literal.args if is_variable(v)}
        if not compatible:
            continue
        conditions = [Literal(spec.name, (variable,)) for spec in unary
                      for variable, kind in sorted(variable_types.items())
                      if variable in bound and kind == spec.types[0]
                      and Literal(spec.name, (variable,)) not in rule.body]
        bases.append((rule, conditions))
    # Consider condition count in increasing order across every base path.
    for count in range(1, task.max_body + 1):
        for rule, conditions in bases:
            if len(rule.body) + count > task.max_body:
                continue
            for guards in combinations(conditions, count):
                if len(output) >= max_candidates:
                    return output
                add(Rule(rule.head, rule.body + guards, rule.confidence,
                         source='typed_path_unary_extension'))
    return output



def _variables(task, rule, specs):
    types = {}
    for literal in (rule.head,) + rule.body:
        spec = task.target if literal is rule.head else specs.get(literal.predicate)
        if spec is None or len(spec.types) != literal.arity:
            return None
        for argument, kind in zip(literal.args, spec.types):
            if is_variable(argument) and types.setdefault(argument, kind) != kind:
                return None
    bound = {v for literal in rule.body for v in literal.variables()}
    if not set(rule.head.variables()).issubset(bound):
        return None
    return types, bound


def _options(task, rule, selected):
    specs = {spec.name: spec for spec in task.predicates.values()}
    variables = _variables(task, rule, specs)
    if variables is None:
        return None
    types, bound = variables
    unary = sorted((s for s in specs.values() if s.name in selected
                    and s.arity == 1 and len(s.types) == 1), key=lambda s: s.name)
    binary = sorted((s for s in specs.values() if s.name in selected
                     and s.arity == 2 and len(s.types) == 2), key=lambda s: s.name)
    direct = [Literal(s.name, (v,)) for v in sorted(bound) for s in unary
              if types[v] == s.types[0] and Literal(s.name, (v,)) not in rule.body]
    branches = []
    for anchor in sorted(bound):
        for relation in binary:
            for position in (0, 1):
                if relation.types[position] != types[anchor]:
                    continue
                for condition in unary:
                    if condition.types[0] == relation.types[1 - position]:
                        branches.append((anchor, relation.name, position, condition.name))
    return types, direct, branches


def _variants(task, rule, options, added_literals, max_branches):
    types, direct, branches = options
    for count in range(1, min(max_branches, len(branches), task.max_vars - len(types)) + 1):
        direct_count = added_literals - 2 * count
        if not 0 <= direct_count <= len(direct):
            continue
        for chosen in combinations(branches, count):
            for conditions in combinations(direct, direct_count):
                body = list(rule.body) + list(conditions)
                used = set(types)
                # Each branch has its own existential variable.
                for anchor, relation, position, predicate in chosen:
                    index = 1
                    while f"Branch{index}" in used:
                        index += 1
                    fresh = f"Branch{index}"
                    used.add(fresh)
                    args = (anchor, fresh) if position == 0 else (fresh, anchor)
                    body.extend((Literal(relation, args), Literal(predicate, (fresh,))))
                yield Rule(rule.head, tuple(body), rule.confidence,
                           source="typed_path_branch_conditions")


def expand_unary_guards(task, rules, selected, max_candidates=1024,
                       max_branch_candidates=1024, max_branches=2):
    """Preserve unary candidates, then add bounded relational conditions.

    Branches extend a bound variable by one typed binary relation and a unary
    condition on the new variable. The two candidate budgets are separate.
    """
    if max_branch_candidates < 0 or max_branches < 0:
        raise ValueError("Branch limits must be nonnegative")
    rules = list(rules)
    selected = set(selected)
    output = _expand_bound_guards(task, rules, selected, max_candidates)
    if not max_branch_candidates or not max_branches:
        return output
    seen = {(rule.head, rule.body) for rule in output}
    bases = [(rule, _options(task, rule, selected)) for rule in rules]
    bases = [(rule, options) for rule, options in bases
             if options is not None and options[2]]
    added = 0
    # Shorter rules first; round-robin prevents one base path taking the budget.
    for body_size in range(1, task.max_body + 1):
        streams = [iter(_variants(task, rule, options, body_size - len(rule.body), max_branches))
                   for rule, options in bases if len(rule.body) + 2 <= body_size]
        while streams:
            active = []
            for stream in streams:
                rule = next(stream, None)
                if rule is None:
                    continue
                active.append(stream)
                key = (rule.head, rule.body)
                if key in seen:
                    continue
                seen.add(key)
                output.append(rule)
                added += 1
                if added == max_branch_candidates:
                    return output
            streams = active
    return output
