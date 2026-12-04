#!/usr/bin/env python3
"""Evaluate the relation inferred from the labeled examples."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load(name):
    with (ROOT / "public" / name).open() as f:
        return json.load(f)


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def main():
    facts = load("facts.json")
    queries = load("queries.json")
    indexed = {}
    for fact in facts:
        indexed.setdefault(fact["predicate"], set()).add(tuple(fact["args"]))

    predictions = []
    for query in queries:
        source, target = query["args"]
        evidence = []
        if (source,) in indexed.get("apiClass", set()) and (target,) in indexed.get(
            "internalUtilityClass", set()
        ):
            for edge, edge_source in sorted(indexed.get("edgeFrom", set())):
                if (
                    edge_source == source
                    and (edge, target) in indexed.get("edgeTo", set())
                    and (edge,) in indexed.get("notExempt", set())
                ):
                    evidence = [
                        literal("apiClass", source),
                        literal("internalUtilityClass", target),
                        literal("edgeFrom", edge, source),
                        literal("edgeTo", edge, target),
                        literal("notExempt", edge),
                    ]
                    break
        predictions.append(
            {
                "id": query["id"],
                "decision": "SUPPORTED" if evidence else "INCONCLUSIVE",
                "evidence": evidence,
            }
        )

    with (ROOT / "answers.json").open("w") as f:
        json.dump({"predictions": predictions}, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
