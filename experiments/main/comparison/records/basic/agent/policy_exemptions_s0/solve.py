#!/usr/bin/env python3
"""Evaluate the learned API-to-internal-utility relation.

Usage: python3 solve.py [DATA_DIR] [OUTPUT_FILE]
Defaults are public and answers.json.
"""

import json
import sys
from pathlib import Path


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def load(path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def indexes(facts):
    unary = {"apiClass": set(), "internalUtilityClass": set(), "notExempt": set()}
    edge_from = {}
    edge_to = {}
    for fact in facts:
        predicate, args = fact["predicate"], fact["args"]
        if predicate in unary:
            unary[predicate].add(args[0])
        elif predicate == "edgeFrom":
            edge_from.setdefault(args[1], []).append(args[0])
        elif predicate == "edgeTo":
            edge_to[args[0]] = args[1]
    return unary, edge_from, edge_to


def support(source, target, unary, edge_from, edge_to):
    """Return one proof for learnedRelation(source, target), or []."""
    if source not in unary["apiClass"] or target not in unary["internalUtilityClass"]:
        return []
    for edge in edge_from.get(source, []):
        if edge_to.get(edge) == target and edge in unary["notExempt"]:
            return [
                literal("apiClass", source),
                literal("edgeFrom", edge, source),
                literal("edgeTo", edge, target),
                literal("internalUtilityClass", target),
                literal("notExempt", edge),
            ]
    return []


def main():
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("public")
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("answers.json")
    unary, edge_from, edge_to = indexes(load(data_dir / "facts.json"))

    # Refuse to answer if the inferred rule does not reproduce all labels.
    for example in load(data_dir / "train.json"):
        predicted = bool(support(*example["args"], unary, edge_from, edge_to))
        if predicted != example["positive"]:
            raise RuntimeError(f"rule disagrees with training example {example}")

    predictions = []
    for query in load(data_dir / "queries.json"):
        evidence = support(*query["args"], unary, edge_from, edge_to)
        predictions.append({
            "id": query["id"],
            "decision": "SUPPORTED" if evidence else "INCONCLUSIVE",
            "evidence": evidence,
        })
    output.write_text(json.dumps({"predictions": predictions}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
