#!/usr/bin/env python3
"""Evaluate the relation learned from the labeled examples.

Usage: python3 solve.py [DATA_DIR] [OUTPUT_FILE]
Defaults: DATA_DIR=public and OUTPUT_FILE=answers.json.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path


def load(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def fact_index(facts):
    index = defaultdict(set)
    for fact in facts:
        index[fact["predicate"]].add(tuple(fact["args"]))
    return index


def witnesses(index, source, target):
    """Return edge witnesses for the inferred five-literal rule."""
    if (source,) not in index["apiClass"]:
        return []
    if (target,) not in index["internalUtilityClass"]:
        return []

    result = []
    for edge, edge_source in sorted(index["edgeFrom"]):
        if edge_source != source:
            continue
        if (edge, target) not in index["edgeTo"]:
            continue
        if (edge,) not in index["notExempt"]:
            continue
        result.append(edge)
    return result


def evidence(source, target, edge):
    return [
        f"apiClass({source})",
        f"edgeFrom({edge},{source})",
        f"edgeTo({edge},{target})",
        f"internalUtilityClass({target})",
        f"notExempt({edge})",
    ]


def main():
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("public")
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("answers.json")
    index = fact_index(load(data_dir / "facts.json"))

    # Refuse to emit predictions if the inferred rule does not reproduce all labels.
    for example in load(data_dir / "train.json"):
        actual = bool(witnesses(index, *example["args"]))
        if actual != example["positive"]:
            raise RuntimeError(f"rule disagrees with training example: {example}")

    predictions = []
    for query in load(data_dir / "queries.json"):
        source, target = query["args"]
        matches = witnesses(index, source, target)
        predictions.append({
            "id": query["id"],
            "decision": "SUPPORTED" if matches else "INCONCLUSIVE",
            "evidence": evidence(source, target, matches[0]) if matches else [],
        })

    with output.open("w", encoding="utf-8") as stream:
        json.dump({"predictions": predictions}, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
