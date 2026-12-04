#!/usr/bin/env python3
"""Infer/apply the learned class-to-class method-call relation.

Usage:
    python3 solve.py --facts public/facts.json --queries public/queries.json \
        --output answers.json

The learned relation is true for (X, Y) when:
    owns(X, M1) AND calls(M1, M2) AND owns(Y, M2)
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def build_witnesses(facts):
    """Return one deterministic three-fact witness per supported class pair."""
    owners = defaultdict(list)
    calls = []

    for fact in facts:
        predicate = fact["predicate"]
        args = fact["args"]
        if predicate == "owns":
            class_id, method_id = args
            owners[method_id].append(class_id)
        elif predicate == "calls":
            calls.append(tuple(args))

    witnesses = {}
    for caller_method, callee_method in calls:
        for caller_class in owners.get(caller_method, ()):
            for callee_class in owners.get(callee_method, ()):
                pair = (caller_class, callee_class)
                witnesses.setdefault(
                    pair,
                    [
                        literal("owns", caller_class, caller_method),
                        literal("calls", caller_method, callee_method),
                        literal("owns", callee_class, callee_method),
                    ],
                )
    return witnesses


def predict(facts, queries):
    witnesses = build_witnesses(facts)
    predictions = []
    for query in queries:
        witness = witnesses.get(tuple(query["args"]), [])
        predictions.append(
            {
                "id": query["id"],
                "decision": "SUPPORTED" if witness else "INCONCLUSIVE",
                "evidence": witness,
            }
        )
    return {"predictions": predictions}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--facts", default="public/facts.json")
    parser.add_argument("--queries", default="public/queries.json")
    parser.add_argument("--output", default="answers.json")
    args = parser.parse_args()

    facts = json.loads(Path(args.facts).read_text())
    queries = json.loads(Path(args.queries).read_text())
    result = predict(facts, queries)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
