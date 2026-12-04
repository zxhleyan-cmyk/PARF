"""Isolatable Path A training entry point. Held-out scoring runs separately."""
import argparse
import json
from pathlib import Path
from time import monotonic
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .evaluate import build_fact_index
from .guarded_paths import named_program_schema
from .guarded_proposals import proposal_messages, search
from .models import Example, Literal, PredicateSpec
from .prolog import parse_fact_line, rule_to_text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source', choices=('typed', 'graphrag', 'agent'))
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    model = parser.add_mutually_exclusive_group()
    model.add_argument('--mock', type=Path)
    model.add_argument('--local-port', type=int)
    args = parser.parse_args()
    # Fixed input names, with no test, rule-library or history argument.
    spec = json.loads((args.input/'training.json').read_text())
    if not {'target','schema','examples'} <= set(spec) <= {'target','schema','examples','attributes'}:
        parser.error('Unexpected training fields')
    target = PredicateSpec(spec['target'][0], 2, tuple(spec['target'][1]))
    if not spec['schema'] or any(not isinstance(types, list) or not types
                                 or any(not isinstance(t, str) or not t for t in types)
           for types in spec['schema'].values()):
        parser.error('Predicate signatures require nonempty argument types')
    attributes = set(spec.get('attributes', ()))
    if any(name not in spec['schema'] or len(spec['schema'][name]) != 2 for name in attributes):
        parser.error('Attribute metadata must identify declared binary predicates')
    schema = {name:PredicateSpec(name,len(types),tuple(types),name in attributes) for name,types in spec['schema'].items()}
    examples = [Example(Literal(target.name,tuple(pair)), label) for pair,label in spec['examples']]
    load_started = monotonic()
    with (args.input/'facts.pl').open() as stream:
        facts = [f for line in stream if (f := parse_fact_line(line)) is not None]
    index_started = monotonic()
    index = build_fact_index(facts, canonical=True)
    index_finished = monotonic()
    rounds = []
    mock = json.loads(args.mock.read_text()) if args.mock else None
    if args.mock and args.source != 'agent':
        parser.error('Mock is only valid for the Agent transport conformance fixture')
    search_started = monotonic()
    deadline = search_started + 540
    timing = dict(load_s=index_started-load_started, index_s=index_finished-index_started,
                  search_started=search_started, first_admitted_s=None)

    def propose(feedback):
        request = dict(model='path-a-qwen3-8b', temperature=0, max_tokens=1536, seed=0,
                       chat_template_kwargs={'enable_thinking':False},
                       structured_outputs={'json':named_program_schema(schema, rationale=True)},
                       messages=proposal_messages(target,schema,examples,feedback))
        start = monotonic()
        if mock is not None:
            raw = json.dumps(mock)
            response = {'choices':[{'message':{'content':raw},'finish_reason':'stop'}]}
        else:
            req = Request(f'http://127.0.0.1:{args.local_port}/v1/chat/completions',
                          data=json.dumps(request).encode(), headers={'Content-Type':'application/json'})
            try:
                with urlopen(req, timeout=min(120,max(.001,deadline-monotonic()))) as reply:
                    response = json.load(reply)
            except HTTPError as err:
                body = err.read().decode("utf-8", errors="replace")
                round_number = len(rounds) + 1
                audit = dict(round=round_number, status=err.code, body=body,
                             request=request, prior_rounds=rounds)
                args.output.with_name(f"http_round_{round_number}.json").write_text(
                    json.dumps(audit, indent=2) + "\n")
                message = body.lower()
                if err.code != 400 or not any(term in message for term in
                        ('maximum context length', 'context length', 'max_model_len')):
                    raise
                response = {'choices':[{'message':{'content':None},
                            'finish_reason':'context_overflow'}], 'error_body':body}
            raw = response['choices'][0]['message']['content']
        rounds.append(dict(request=request,response=response,
                           reasoning_chars=len((response['choices'][0]['message'].get('reasoning')
                               or response['choices'][0]['message'].get('reasoning_content') or '')),
                           elapsed_s=monotonic()-start))
        try:
            return json.loads(raw)['programs']
        except (ValueError, TypeError, KeyError):
            return []

    fresh_candidates = []
    assert fresh_candidates == []
    rule, trace = search(args.source,target,schema,index,facts,examples,deadline=deadline,propose=propose,timing=timing)
    search_finished = monotonic()
    timing.pop("search_started")
    timing.update(search_s=search_finished-search_started, hit_search_budget=search_finished >= deadline)
    log = dict(source=args.source, initial_candidate_rules=fresh_candidates, mocked=mock is not None,
               rounds=rounds,timing=timing,trace=trace,rule=rule_to_text(rule) if rule else None)
    encoded = json.dumps(log,indent=2)
    if any(path in encoded for path in ('/workspace/','/workspace/','/data2/zyuhan')):
        raise ValueError('Forbidden path in audit log')
    args.output.write_text(encoded+'\n')


if __name__ == '__main__':
    main()
