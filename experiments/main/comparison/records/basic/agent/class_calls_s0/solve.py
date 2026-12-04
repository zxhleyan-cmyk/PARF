#!/usr/bin/env python3
"""Infer/apply the learned class-to-class method-call relation.

Usage: python3 solve.py [FACTS_JSON QUERIES_JSON OUTPUT_JSON]
Defaults are public/facts.json, public/queries.json, and answers.json.
"""

import json
import sys
from collections import defaultdict


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def solve(facts_path, queries_path):
    with open(facts_path, encoding="utf-8") as stream:
        facts = json.load(stream)
    with open(queries_path, encoding="utf-8") as stream:
        queries = json.load(stream)

    methods_by_class = defaultdict(list)
    owners_by_method = defaultdict(list)
    calls_by_method = defaultdict(list)
    for fact in facts:
        predicate = fact["predicate"]
        args = fact["args"]
        if predicate == "owns":
            owner, method = args
            methods_by_class[owner].append(method)
            owners_by_method[method].append(owner)
        elif predicate == "calls":
            caller, callee = args
            calls_by_method[caller].append(callee)

    predictions = []
    for query in queries:
        source, target = query["args"]
        witness = None
        for caller in methods_by_class.get(source, ()):
            for callee in calls_by_method.get(caller, ()):
                if target in owners_by_method.get(callee, ()):
                    witness = [
                        literal("owns", source, caller),
                        literal("calls", caller, callee),
                        literal("owns", target, callee),
                    ]
                    break
            if witness is not None:
                break
        predictions.append(
            {
                "id": query["id"],
                "decision": "SUPPORTED" if witness else "INCONCLUSIVE",
                "evidence": witness or [],
            }
        )
    return {"predictions": predictions}


def main():
    facts = sys.argv[1] if len(sys.argv) > 1 else "public/facts.json"
    queries = sys.argv[2] if len(sys.argv) > 2 else "public/queries.json"
    output = sys.argv[3] if len(sys.argv) > 3 else "answers.json"
    result = solve(facts, queries)
    with open(output, "w", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
