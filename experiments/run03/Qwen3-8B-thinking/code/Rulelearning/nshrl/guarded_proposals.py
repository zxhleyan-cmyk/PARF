"""Training-only proposal sources for named guarded programs."""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from time import monotonic

from .graph_rag import build_fact_graph
from .guarded_paths import PathProgramError, RuleTimeoutError, compile_guarded_path, score_guarded_rule
from .guidance import enumerate_typed_paths


SYSTEM_PROMPT = (
    "Propose five distinct typed path programs per round for the supplied target. "
    "Aim for five distinct programs in the first round so different candidates can be evaluated. "
    "Use only the supplied predicate schema, labeled training pairs, and verifier feedback. "
    "The start_var and next_var fields contain variable identifiers. Each step starts at the "
    "preceding variable and its next_var must be a fresh identifier within that program. "
    'For a binary predicate, dir "+" traverses from types[0] to types[1], and dir "-" '
    "traverses from types[1] to types[0]. Consecutive steps must agree on the shared variable type. "
    "The ordered head_vars are the start and final identifiers, and their types must match "
    "target.types[0] and target.types[1], respectively. Guards reference declared "
    "identifiers. Here is a format-only example in an unrelated abstract graph. "
    "Use its structure with the predicates supplied for your task. "
    '{"programs":[{"start_var":"n0","head_vars":["n0","n2"],"steps":'
    '[{"pred":"rel_a","dir":"+","next_var":"n1"},'
    '{"pred":"rel_b","dir":"-","next_var":"n2"}],"guards":'
    '[{"kind":"chord","pred":"rel_c","dir":"+","vars":["n0","n2"]}]}]}. '
    "Unary guards apply a unary predicate, and chord guards link two distinct declared nodes. "
    "For attr_eq, use only predicates marked is_attribute to match a shared attribute value. "
    "Return a JSON object with rationale first, then programs. In rationale, briefly state the "
    "endpoint types and type checks for your proposed paths, at most 240 characters."
)


def proposal_messages(target, schema, examples, feedback):
    """Serialize exactly the input schema, labeled pairs and raw verifier feedback."""
    payload = {
        'target': {'name': target.name, 'types': list(target.types)},
        'predicates': [
            {'name': spec.name, 'types': list(spec.types), 'is_attribute': spec.is_attribute}
            for spec in sorted(schema.values(), key=lambda item: item.name)
        ],
        'training': [{'pair': list(e.literal.args), 'positive': e.positive} for e in examples],
        'feedback': feedback,
    }
    return [
        {'role': 'system', 'content': SYSTEM_PROMPT},
        {'role': 'user', 'content': json.dumps(payload, sort_keys=True)},
    ]


def named_spine(steps):
    spine = [dict(pred=pred, dir='-' if rev else '+', next_var=f'x{i+1}')
             for i, (pred, rev) in enumerate(steps)]
    return dict(head_vars=['x0', f'x{len(spine)}'], start_var='x0', steps=spine, guards=[])


def program_guards(program, schema):
    steps = program['steps']
    names = [program['start_var'], *(step['next_var'] for step in steps)]
    types = []
    for step in steps:
        left, right = schema[step['pred']].types
        if step['dir'] == '-':
            left, right = right, left
        if not types:
            types.append(left)
        types.append(right)
    for spec in sorted(schema.values(), key=lambda item: item.name):
        if spec.arity == 1 and len(spec.types) == 1:
            for name, kind in zip(names, types):
                if spec.types == (kind,):
                    yield dict(kind='unary', pred=spec.name, var=name)
        if spec.arity == 2 and len(spec.types) == 2:
            for i, j in product(range(len(names)), repeat=2):
                if i != j and spec.types == (types[i], types[j]):
                    yield dict(kind='chord', pred=spec.name, vars=[names[i], names[j]], dir='+')
            for i, j in combinations(range(len(names)), 2):
                if spec.is_attribute and types[i] == types[j] == spec.types[0]:
                    yield dict(kind='attr_eq', attr=spec.name, vars=[names[i], names[j]])


def typed_programs(target, schema):
    specs = [spec for _, spec in sorted(schema.items()) if spec.arity == len(spec.types) == 2]
    for path in enumerate_typed_paths(specs, *target.types, max_len=5):
        steps = [(spec.name, reverse) for spec, reverse, _, _ in path]
        if any(a == b and left != right for (a, left), (b, right) in zip(steps, steps[1:])):
            continue
        yield named_spine(steps)


def bounded_witness_paths(graph, start, end, deadline, reverse=None):
    """Yield the same first 12 simple paths as depth-5 BFS without its frontier."""
    # Full reverse neighborhoods are an upper bound for forward traversal,
    # which considers only the first 80 edges at each node.
    reachable = [{end}]
    for _ in range(2):
        reachable.append(set(reachable[-1]))
        for node in reachable[-2]:
            if monotonic() >= deadline:
                return
            if reverse is None:
                reachable[-1].update(edge.dst for edge in graph.get(node, ()))
            else:
                reachable[-1].update(reverse.get(node, ()))

    def at_depth(node, left, visited, path):
        if monotonic() >= deadline:
            return
        if node == end and path:
            if left == 0:
                yield tuple(path)
            return
        if left == 0 or (left < len(reachable) and node not in reachable[left]):
            return
        for edge in graph.get(node, ())[:80]:
            if edge.dst in visited and edge.dst != end:
                continue
            path.append(edge)
            yield from at_depth(edge.dst, left - 1, visited | {edge.dst}, path)
            path.pop()

    found = 0
    for depth in range(1, 6):
        for path in at_depth(start, depth, {start}, []):
            yield path
            found += 1
            if found == 12:
                return
        if monotonic() >= deadline:
            return


def witness_programs(schema, facts, examples, deadline, phases):
    specs = {k: v for k, v in schema.items() if v.arity == len(v.types) == 2}
    started = monotonic()
    graph = build_fact_graph(facts, specs)
    reverse = defaultdict(set)
    # Transpose the actual clipped graph. Clipping incoming edges would
    # unsoundly reject some paths that survive the forward fan-out cap.
    for node, edges in graph.items():
        for edge in edges[:80]:
            reverse[edge.dst].add(node)
    phases["graph_build_s"] = monotonic()-started
    started = monotonic()
    counts = Counter()
    witnesses = {}
    for example in examples:
        if monotonic() >= deadline:
            break
        a, b = example.literal.args
        paths = bounded_witness_paths(graph, a, b, deadline, reverse)
        seen = set()
        for edges in paths:
            signature = tuple((e.predicate, e.reversed_edge) for e in edges)
            if not signature:
                continue
            witnesses.setdefault(signature, []).append((example.positive, (a, b), (a, *(e.dst for e in edges))))
            seen.add(signature)
        if example.positive:
            counts.update(seen)
    phases["retrieval_s"] = monotonic()-started
    phases["retrieved_spines"] = len(counts)
    return [(named_spine(sig), witnesses[sig]) for sig, _ in sorted(counts.items(), key=lambda p: (-p[1],p[0]))]


def witness_guards(program, schema, witnesses, index):
    names = [program['start_var'], *(e['next_var'] for e in program['steps'])]
    ranked = []
    for guard in program_guards(program, schema):
        name = guard.get('pred', guard.get('attr'))
        arity = 1 if guard['kind'] == 'unary' else 2
        positions = [names.index(v) for v in guard.get('vars', [guard.get('var')])]
        hits = [set(), set()]
        totals = [set(), set()]
        for positive, query, values in witnesses:
            totals[int(positive)].add(query)
            matches = [index.by_argument.get((name, arity, 0, values[i]), ()) for i in positions]
            if guard['kind'] == 'unary':
                found = bool(matches[0])
            elif guard['kind'] == 'chord':
                found = any(f.args[1] == values[positions[1]] for f in matches[0])
            else:
                found = bool({f.args[1] for f in matches[0]}.intersection(f.args[1] for f in matches[1]))
            if found:
                hits[int(positive)].add(query)
        if hits[1]:
            delta = len(hits[1])/max(1,len(totals[1])) - len(hits[0])/max(1,len(totals[0]))
            ranked.append((-delta, -len(hits[1]), repr(guard), guard))
    return [row[-1] for row in sorted(ranked)]


def search(source, target, schema, index, facts, examples, *, deadline, propose=None, timing=None):
    """Score fresh proposals, retaining a trace without test inputs."""
    trace, seen = [], {}
    selected = None
    score_key = None
    phases = dict(graph_build_s=0., retrieval_s=0., candidate_generation_s=0., scoring_s=0.)

    def check(program):
        nonlocal selected, score_key
        event = {'program':program}
        trace.append(event)
        try:
            rule = compile_guarded_path(program, target, schema, require_chain=True)
            if rule in seen:
                event.update(status='duplicate', feedback=seen[rule])
                return None
            feedback = {}
            started = monotonic()
            try:
                score = score_guarded_rule(rule, index, examples, deadline=deadline, feedback=feedback,
                                           zero_coverage_facts=source == "agent")
            finally:
                phases["scoring_s"] += monotonic()-started
        except PathProgramError as exc:
            event.update(status='invalid', feedback=exc.diagnostic)
            return None
        except RuleTimeoutError:
            event['status'] = 'timeout'
            return None
        event.update(status='scored', feedback=feedback)
        seen[rule] = feedback
        rank = (score.f1, score.accuracy, score.precision, -len(rule.body))
        if score.f1 >= .8 and (score_key is None or rank > score_key):
            if selected is None and timing is not None:
                timing['first_admitted_s'] = monotonic() - timing['search_started']
            selected, score_key = rule, rank
        return score

    if source == 'agent':
        feedback = []
        for _ in range(3):
            if monotonic() >= deadline:
                break
            start = len(trace)
            for program in propose(feedback)[:5]:
                check(program)
            feedback = [{'program': e['program'], 'status': e['status'],
                         'diagnostic': e.get('feedback')} for e in trace[start:]]
            if selected is not None:
                break
        if timing is not None:
            timing.update(phases)
        return selected, trace

    if source == 'typed':
        candidates = ((program, None) for program in typed_programs(target, schema))
    elif source == 'graphrag':
        candidates = witness_programs(schema, facts, examples, min(deadline, monotonic()+180), phases)
    else:
        raise ValueError('Unknown proposal source')
    spines = []
    candidates = iter(candidates)
    # Reserve half of the remaining search clock for guard refinement.
    spine_started = monotonic()
    spine_deadline = spine_started + max(0, deadline-spine_started)/2
    while monotonic() < spine_deadline:
        started = monotonic()
        candidate = next(candidates, None)
        phases["candidate_generation_s"] += monotonic()-started
        if candidate is None:
            break
        program, witnesses = candidate
        score = check(program)
        if score is not None and score.recall >= .5:
            spines.append((program, witnesses, score))
    spines.sort(key=lambda row: (-row[2].recall, -row[2].f1, len(row[0]["steps"]), repr(row[0])))
    for program, witnesses, _ in spines:
        if monotonic() >= deadline:
            break
        started = monotonic()
        guards = list(program_guards(program, schema) if witnesses is None else
                      witness_guards(program, schema, witnesses, index))
        phases["candidate_generation_s"] += monotonic()-started
        retained = []
        for guard in guards:
            if monotonic() >= deadline:
                break
            score = check({**program, 'guards':[guard]})
            if score is not None and score.recall >= .8:
                retained.append((score.f1, score.recall, repr(guard), guard))
        # Stable ordering and fixed width keep pair refinement bounded.
        pool = sorted(retained, key=lambda x: (-x[0],-x[1],x[2]))[:8]
        for left, right in combinations(pool, 2):
            if monotonic() >= deadline:
                break
            check({**program, 'guards':[left[3], right[3]]})
    if timing is not None:
        timing.update(phases)
    return selected, trace
