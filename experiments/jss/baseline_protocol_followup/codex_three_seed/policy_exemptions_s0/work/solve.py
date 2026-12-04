#!/usr/bin/env python3
"""Evaluate the relation inferred from public/train.json."""

import json
from pathlib import Path


ROOT = Path(__file__).parent
PUBLIC = ROOT / "public"


def load(name):
    with (PUBLIC / name).open(encoding="utf-8") as stream:
        return json.load(stream)


def indexes(facts):
    unary = {"apiClass": set(), "internalUtilityClass": set(), "notExempt": set()}
    edge_from, edge_to = {}, {}
    for fact in facts:
        predicate, args = fact["predicate"], fact["args"]
        if predicate in unary:
            unary[predicate].add(args[0])
        elif predicate == "edgeFrom":
            edge_from.setdefault(args[0], set()).add(args[1])
        elif predicate == "edgeTo":
            edge_to.setdefault(args[0], set()).add(args[1])
    return unary, edge_from, edge_to


def witnesses(left, right, unary, edge_from, edge_to):
    """Return edges E satisfying the inferred five-literal conjunction."""
    if left not in unary["apiClass"] or right not in unary["internalUtilityClass"]:
        return []
    return sorted(
        edge
        for edge in unary["notExempt"]
        if left in edge_from.get(edge, ()) and right in edge_to.get(edge, ())
    )


def evidence(left, right, edge):
    return [
        f"apiClass({left})",
        f"internalUtilityClass({right})",
        f"edgeFrom({edge},{left})",
        f"edgeTo({edge},{right})",
        f"notExempt({edge})",
    ]


def main():
    unary, edge_from, edge_to = indexes(load("facts.json"))

    # Fail rather than emit answers if the inferred rule does not reproduce training.
    for example in load("train.json"):
        found = bool(witnesses(*example["args"], unary, edge_from, edge_to))
        if found != example["positive"]:
            raise RuntimeError(f"training mismatch: {example}")

    predictions = []
    for query in load("queries.json"):
        left, right = query["args"]
        found = witnesses(left, right, unary, edge_from, edge_to)
        predictions.append(
            {
                "id": query["id"],
                "decision": "SUPPORTED" if found else "INCONCLUSIVE",
                "evidence": evidence(left, right, found[0]) if found else [],
            }
        )

    with (ROOT / "answers.json").open("w", encoding="utf-8") as stream:
        json.dump({"predictions": predictions}, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
