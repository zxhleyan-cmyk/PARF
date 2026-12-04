"""Compile typed path programs into ordinary Horn rules."""
from collections.abc import Mapping
import re
from time import monotonic

from .evaluate import indexed_candidates, unify_literal
from .models import Literal, PredicateSpec, Rule, RuleMetrics


class PathProgramError(ValueError):
    """An invalid spine or guard with its position in the program."""

    def __init__(self, message, **details):
        super().__init__(message)
        self.diagnostic = {"message": message, **details}


class RuleTimeoutError(TimeoutError):
    """A candidate exhausted its scoring deadline."""


def named_program_schema(schema=None, *, rationale=False):
    """Target-independent JSON schema for a batch of named path programs."""
    def obj(**fields):
        return dict(type="object", properties=fields, required=list(fields), additionalProperties=False)

    def arr(items, minimum, maximum):
        return dict(type="array", items=items, minItems=minimum, maxItems=maximum)

    def kind(value):
        return dict(type="string", enum=[value])

    variable = dict(type="string", pattern=r"^[A-Za-z_][A-Za-z_0-9]*$")
    predicate = dict(type="string")
    direction = dict(type="string", enum=["+", "-"])
    pair = arr(variable, 2, 2)
    step = obj(pred=predicate, dir=direction, next_var=variable)
    guard = {"anyOf": [
        obj(kind=kind("unary"), pred=predicate, var=variable),
        obj(kind=kind("chord"), pred=predicate, vars=pair, dir=direction),
    ]}
    attributes = sorted(name for name, spec in (schema or {}).items() if spec.is_attribute)
    if schema is None or attributes:
        attribute = dict(type="string", enum=attributes) if attributes else predicate
        guard["anyOf"].append(obj(kind=kind("attr_eq"), attr=attribute, vars=pair))
    program = obj(head_vars=pair, start_var=variable, steps=arr(step, 1, 5), guards=arr(guard, 0, 3))
    fields = {}
    if rationale:
        fields["rationale"] = dict(type="string", maxLength=240)
    fields["programs"] = arr(program, 0, 5)
    return obj(**fields)


def score_guarded_rule(rule, index, examples, *, timeout_seconds=8, deadline=None, feedback=None, zero_coverage_facts=False):
    """Score one conjunction using the shared graph index and a local deadline."""
    own_deadline = monotonic() + timeout_seconds
    deadline = own_deadline if deadline is None else min(deadline, own_deadline)
    steps = 0

    def check_deadline():
        if monotonic() >= deadline:
            raise RuleTimeoutError("candidate scoring deadline exceeded")

    def witness(remaining, binding):
        nonlocal steps
        check_deadline()
        if not remaining:
            return binding
        choices = [indexed_candidates(literal, index, binding) for literal in remaining]
        i = min(range(len(remaining)), key=lambda j: (
            len(choices[j]), remaining[j].predicate, remaining[j].args, j
        ))
        literal = remaining[i]
        rest = remaining[:i] + remaining[i + 1:]
        for fact in choices[i]:
            steps += 1
            if steps % 2048 == 0:
                check_deadline()
            matched = binding.copy()
            if unify_literal(literal, fact, matched):
                result = witness(rest, matched)
                if result is not None:
                    return result
        return None

    tp = fp = fn = tn = 0
    false_positives, false_negatives = [], []
    matched_examples = {True: [], False: []}
    check_deadline()
    for example in examples:
        binding = {}
        matched = witness(rule.body, binding) if unify_literal(rule.head, example.literal, binding) else None
        covered = matched is not None
        if feedback is not None and covered and len(matched_examples[example.positive]) < 2:
            matched_examples[example.positive].append((list(example.literal.args), matched))
        if example.positive:
            tp += covered
            fn += not covered
            if feedback is not None and not covered and len(false_negatives) < 3:
                false_negatives.append(list(example.literal.args))
        else:
            fp += covered
            tn += not covered
            if feedback is not None and covered and len(false_positives) < 3:
                false_positives.append(list(example.literal.args))
    check_deadline()
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    accuracy = (tp + tn) / (tp + tn + fp + fn) if tp + tn + fp + fn else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0
    if feedback is not None:
        feedback.update(tp=tp, fp=fp, fn=fn, tn=tn, f1=f1,
                        false_positive_pairs=false_positives,
                        false_negative_pairs=false_negatives)
        if fp:
            witnesses = []
            for label, matches in matched_examples.items():
                for pair, matched in matches:
                    nodes = list(dict.fromkeys(matched.values()))
                    node_set = set(nodes)
                    facts = []
                    for (pred, arity) in sorted(index.by_predicate):
                        if arity not in (1, 2):
                            continue
                        for node in nodes:
                            for fact in index.by_argument.get((pred, arity, 0, node), ()):
                                steps += 1
                                if steps % 2048 == 0:
                                    check_deadline()
                                if all(arg in node_set for arg in fact.args):
                                    facts.append([pred, *fact.args])
                                    if len(facts) == 20:
                                        break
                            if len(facts) == 20:
                                break
                        if len(facts) == 20:
                            break
                    witnesses.append(dict(positive=label, pair=pair, nodes=nodes, facts=facts))
            feedback['raw_witnesses'] = witnesses
        if zero_coverage_facts and tp == 0:
            raw = []
            for pair in false_negatives[:2]:
                adjacent = []
                for pred, arity in index.by_predicate:
                    if arity not in (1, 2):
                        continue
                    for node in pair:
                        for pos in range(arity):
                            for fact in index.by_argument.get((pred, arity, pos, node), ()):
                                row = [pred, *fact.args]
                                if row not in adjacent:
                                    adjacent.append(row)
                                if len(adjacent) >= 20:
                                    break
                            if len(adjacent) >= 20:
                                break
                        if len(adjacent) >= 20:
                            break
                    if len(adjacent) >= 20:
                        break
                raw.append(dict(pair=pair, facts=adjacent))
            feedback["raw_false_negative_adjacency"] = raw
        check_deadline()
    return RuleMetrics(tp=tp, fp=fp, fn=fn, tn=tn, precision=precision, recall=recall,
                       accuracy=accuracy, f1=f1)


def compile_guarded_path(
    program: Mapping,
    target: PredicateSpec,
    schema: Mapping[str, PredicateSpec],
    *,
    max_hops: int = 5,
    max_body: int = 7,
    source: str = "guarded_path",
    require_named: bool = False,
    require_chain: bool = False,
    max_guards: int = 3,
) -> Rule:
    """Compile named spines, with positional input available for archived callers."""
    spine = program.get("spine")
    chained = require_chain or "steps" in program or "start_var" in program
    if chained:
        steps = program.get("steps")
        previous = program.get("start_var")
        if spine is not None or not isinstance(steps, list):
            raise PathProgramError("Expected a single start_var and steps chain")
        spine = []
        for i, step in enumerate(steps):
            if not isinstance(step, Mapping) or set(step) != {"pred", "dir", "next_var"}:
                raise PathProgramError(f"steps[{i}]: expected pred, dir and next_var")
            spine.append(dict(pred=step["pred"], dir=step["dir"], src=previous, dst=step["next_var"]))
            previous = step["next_var"]
        require_named = True
    guards = program.get("guards", [])
    if not isinstance(spine, list) or not 1 <= len(spine) <= max_hops:
        raise PathProgramError(f"spine must contain between 1 and {max_hops} steps")
    if not isinstance(guards, list) or len(guards) > max_guards:
        raise PathProgramError(f"guards must be a list of at most {max_guards} entries")
    if target.arity != 2 or len(target.types) != 2:
        raise PathProgramError("target must have two typed arguments")

    def predicate(entry, field, arity, where):
        name = entry.get(field)
        spec = schema.get(name) if isinstance(name, str) else None
        if spec is None or spec.arity != arity or len(spec.types) != arity:
            raise PathProgramError(f"{where}: expected typed {arity}-ary {field}")
        return spec

    def ordered(values, direction, where):
        if direction == "+":
            return values
        if direction == "-":
            return values[::-1]
        raise PathProgramError(f"{where}: dir must be '+' or '-'")

    types = [target.types[0]]
    nodes = ["A", *(f"V{i}" for i in range(1, len(spine))), "B"]
    named = require_named or any(
        isinstance(step, Mapping) and ("src" in step or "dst" in step) for step in spine
    )
    names = [] if named else [f"x{i}" for i in range(len(nodes))]
    body = []
    for i, step in enumerate(spine):
        where = f"steps[{i}]" if chained else f"spine[{i}]"
        if not isinstance(step, Mapping):
            raise PathProgramError(f"{where}: expected an object")
        if named:
            src, dst = step.get("src"), step.get("dst")
            if not all(isinstance(v, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", v) for v in (src, dst)):
                raise PathProgramError(f"{where}: src and dst must be variable names")
            if not names:
                names.append(src)
            if chained and dst in names:
                field = f"{where}.next_var"
                raise PathProgramError(
                    f"{field}: variable {dst!r} already exists. Introduce a fresh identifier.",
                    location=field, duplicate_variable=dst, declared_variables=names.copy(),
                )
            if src != names[-1] or dst in names:
                raise PathProgramError(f"{where}: spine must link the preceding variable to a new one",
                                       location=where, expected_source=names[-1])
            names.append(dst)
        if chained and i and step["pred"] == spine[i-1]["pred"] and step["dir"] != spine[i-1]["dir"]:
            raise PathProgramError(f"{where}: an immediate reversal of the same predicate is not allowed",
                                   location=where)
        spec = predicate(step, "pred", 2, where)
        direction = step.get("dir", "+")
        left, right = ordered(spec.types, direction, where)
        if not left or not right or types[-1] != left:
            raise PathProgramError(f"{where}: incompatible source type", location=where,
                                   variable_types=dict(zip(names, types)),
                                   expected_signature={"predicate": spec.name, "types": list(spec.types)},
                                   actual_source_type=types[-1])
        types.append(right)
        body.append(Literal(spec.name, ordered(tuple(nodes[i:i + 2]), direction, where)))
    if types[-1] != target.types[1]:
        raise PathProgramError("spine endpoint type differs from target")
    head_vars = program.get("head_vars")
    if named and (require_named or head_vars is not None) and head_vars != [names[0], names[-1]]:
        raise PathProgramError("head_vars must match the ordered spine endpoints", location="head_vars",
                               expected_head_vars=[names[0], names[-1]],
                               variable_types=dict(zip(names, types)))

    def indices(value, size, where):
        if named:
            if not isinstance(value, list) or len(value) != size or any(
                not isinstance(v, str) or v not in names for v in value
            ):
                raise PathProgramError(f"{where}: invalid spine variable reference",
                                       location=where, variable_types=dict(zip(names, types)))
            return tuple(names.index(v) for v in value)
        if not isinstance(value, list) or len(value) != size or any(
            type(i) is not int or not 0 <= i < len(nodes) for i in value
        ):
            raise PathProgramError(f"{where}: invalid spine node indices")
        return tuple(value)

    def mismatch(kind, spec, positions, actual, where):
        return PathProgramError(
            f"{where}: incompatible {kind} types", location=where, kind=kind,
            variable_types=dict(zip(names, types)),
            variables=[names[position] for position in positions],
            expected_signature={"predicate": spec.name, "types": list(spec.types)},
            actual_types=list(actual),
        )

    for i, guard in enumerate(guards):
        where = f"guards[{i}]"
        if not isinstance(guard, Mapping):
            raise PathProgramError(f"{where}: expected an object")
        kind = guard.get("kind")
        if kind == "unary":
            (a,) = indices([guard.get("var")], 1, where)
            spec = predicate(guard, "pred", 1, where)
            if spec.types != (types[a],):
                raise mismatch("unary guard", spec, (a,), (types[a],), where)
            body.append(Literal(spec.name, (nodes[a],)))
        elif kind == "chord":
            a, b = indices(guard.get("vars"), 2, where)
            if chained and a == b:
                raise PathProgramError(f"{where}.vars: a chord must connect distinct spine variables",
                                       location=f"{where}.vars")
            spec = predicate(guard, "pred", 2, where)
            direction = guard.get("dir", "+")
            actual = ordered((types[a], types[b]), direction, where)
            if spec.types != actual:
                raise mismatch("chord endpoint", spec, (a, b), actual, where)
            body.append(Literal(spec.name, ordered((nodes[a], nodes[b]), direction, where)))
        elif kind == "attr_eq":
            a, b = indices(guard.get("vars"), 2, where)
            spec = predicate(guard, "attr", 2, where)
            if chained and not spec.is_attribute:
                raise PathProgramError(f"{where}.attr: predicate is not marked as an attribute",
                                       location=f"{where}.attr")
            if not (spec.types[0] == types[a] == types[b] and spec.types[1]):
                raise mismatch("attribute subject", spec, (a, b), (types[a], types[b]), where)
            value = f"G{i}"
            body.extend((Literal(spec.name, (nodes[a], value)), Literal(spec.name, (nodes[b], value))))
        else:
            raise PathProgramError(f"{where}: unknown guard kind")
    literals = tuple(dict.fromkeys(body))
    if len(literals) > max_body:
        raise PathProgramError(f"compiled rule exceeds the {max_body}-literal body budget")
    return Rule(Literal(target.name, ("A", "B")), literals, source=source)
