"""Prepare a 12-case reviewer pilot and keep scoring keys out of participant packets."""
import itertools
import random

from run_codex_matrix import ARTIFACT, ROOT, read, save


def policy_cases(version, predicate, expected, count, used):
    src = ARTIFACT / f'data/policy_v1/cells/{version}_s0'
    facts = {(r['predicate'], tuple(r['args'])) for r in read(src / 'public/facts.json')}
    labels = read(src / 'private/labels.json')
    entities = read(src / 'public/entities.json')
    tails = {args[0]: args[1] for p, args in facts if p == 'edgeFrom'}
    heads = {args[0]: args[1] for p, args in facts if p == 'edgeTo'}
    edges = {}
    for edge, origin in tails.items():
        if edge in heads and ('notExempt', (edge,)) in facts:
            edges.setdefault((origin, heads[edge]), []).append(edge)
    chosen = []
    for q in read(src / 'public/queries.json'):
        a, b = q['args']
        pair = (entities[a], entities[b])
        if labels[q['id']] != expected or pair in used or not edges.get((a, b)):
            continue
        edge = sorted(edges[(a, b)])[0]
        core = [('edgeFrom', (edge, a)), ('edgeTo', (edge, b)),
                ('internalUtilityClass', (b,)), ('notExempt', (edge,))]
        if not all(fact in facts for fact in core):
            continue
        source_ok = (predicate, (a,)) in facts
        assert source_ok == expected, (version, q['id'])
        if source_ok:
            core.append((predicate, (a,)))
        names = {edge: 'E', a: 'A', b: 'B'}
        leaves = [f"{p}({', '.join(names[x] for x in args)})" for p, args in core]
        source_kind = 'an API class' if predicate == 'apiClass' else 'a public class'
        # Both displays include the same source metadata and potential supporting facts.
        metadata = f"Source class A qualifies as {source_kind}: {'yes' if source_ok else 'no'}."
        material = [*leaves[:4], metadata]
        if source_ok:
            material.append(leaves[4])
        visible_rule = ['edgeFrom(E, A)', 'edgeTo(E, B)', 'internalUtilityClass(B)', 'notExempt(E)']
        if source_ok:
            visible_rule.append(f'{predicate}(A)')
        chosen.append(dict(family='Checkstyle policy', source=version, query_id=q['id'],
                           policy=f'A dependency from {source_kind} to an internal utility class violates the policy unless exempt.',
                           query='violation(A, B)', facts=material,
                           rule='violation(A, B) :- ' + ', '.join(visible_rule) + '.',
                           leaves=leaves, correct=expected,
                           explanation='All policy conditions are met.' if expected else
                           f'The rule omits {predicate}(A), and A is outside the policy scope.',
                           provenance=dict(entities=pair, edge=edge,
                                           case='full rule' if expected else 'controlled omitted source condition')))
        used.add(pair)
        if len(chosen) == count:
            return chosen
    raise ValueError(f'Insufficient distinct {version} cases for expected decision {expected}')


def spring_case():
    proof = ['containsMethod(ChildClass, ChildMethod)', 'inheritsClass(ChildClass, ParentClass)',
             'containsMethod(ParentClass, ParentMethod)', 'methodName(ChildMethod, mergeSort)',
             'methodName(ParentMethod, mergeSort)', 'methodArity(ChildMethod, 2)',
             'methodArity(ParentMethod, 2)']
    audit = read(ROOT.parent / 'external_oracle/concrete_override_case.json')
    assert audit['parf_supported'] and not audit['codeql_override']
    return dict(family='Spring override', source='overridesMethod_s0', query_id='mergeSort',
                policy='Check whether the child declaration overrides the parent method under Java semantics.',
                query='overridesMethod(ChildMethod, ParentMethod)',
                facts=proof + ['Child declaration: ' + audit['source_methods'][0]['declaration'],
                               'Parent declaration: ' + audit['source_methods'][1]['declaration']],
                rule='overridesMethod(A, B) :- containsMethod(C, A), inheritsClass(C, D), '
                     'containsMethod(D, B), methodName(A, N), methodName(B, N), '
                     'methodArity(A, K), methodArity(B, K).',
                leaves=proof, correct=False, explanation=audit['verified_difference'],
                provenance=dict(methods=audit['source_methods'], case='archived decision with derivation reconstructed from its rule'))


def render(path, ordered, switch):
    tick = chr(96)
    fence = tick * 3
    paragraphs = ['# Architecture relation review', '',
                  'Review each query against its stated relation or policy. For each case, '
                  'record whether you accept the shown answer, your reason, your confidence '
                  'from 0 to 100, and elapsed seconds. Treat separate cases independently.', '']
    for index, case in enumerate(ordered):
        paragraphs += [f"## {case['id']} · {case['family']}", '', case['policy'], '',
                       f"Query: {tick}{case['query']}{tick}", '', 'System answer: SUPPORTED', '',
                       'Rule:', '', fence + 'prolog', case['rule'], fence, '', 'Available facts and declarations:', '']
        paragraphs += [f"- {fact}" for fact in case['facts']]
        if (index % 2) == switch:
            paragraphs += ['', 'Displayed derivation:', '', fence + 'text', case['query']]
            paragraphs += [('└── ' if i == len(case['leaves'])-1 else '├── ') + leaf
                           for i, leaf in enumerate(case['leaves'])]
            paragraphs += [fence]
        paragraphs += ['', 'Accept or reject: ___   Confidence: ___   Seconds: ___', '', 'Reason: ___', '']
    path.write_text('\n'.join(paragraphs))


def main():
    out = ROOT / 'reviewer_pilot'
    out.mkdir(exist_ok=True)
    (out / 'participant_materials').mkdir(exist_ok=True)
    (out / 'scoring_only').mkdir(exist_ok=True)
    used = set()
    pos = policy_cases('policy_v1', 'apiClass', True, 3, used)
    pos += policy_cases('policy_v2', 'publicClass', True, 3, used)
    neg = policy_cases('policy_v1', 'apiClass', False, 5, used)
    neg.append(spring_case())
    rng = random.Random(20261129)
    rng.shuffle(pos)
    rng.shuffle(neg)
    # Swap the two displays for each item. Balance correctness within both displays.
    pairs = list(zip(pos, neg))
    rng.shuffle(pairs)
    for i in range(3):
        pairs[i] = tuple(reversed(pairs[i]))
    ordered = list(itertools.chain.from_iterable(pairs))
    for i, row in enumerate(ordered):
        row['id'] = f'R{i+1:02}'
    for i, label in enumerate('AB'):
        render(out / 'participant_materials' / f'packet_{label}.md', ordered, i)
    save(out / 'scoring_only/scoring_key.json', ordered)
    for i in range(2):
        assert sum(row['correct'] for row in ordered[i::2]) == 3
    print(f'Prepared {len(ordered)} cases, with six correct and six incorrect outputs.')


if __name__ == '__main__':
    main()
