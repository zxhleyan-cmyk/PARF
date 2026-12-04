#!/usr/bin/env python3
"""Infer and apply the learned class-to-class relation for this task."""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def load(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def build_proofs(facts):
    """Return one factual proof for each class pair related by a method call."""
    owners = defaultdict(list)
    calls = []
    for fact in facts:
        predicate = fact["predicate"]
        args = fact["args"]
        if predicate == "owns":
            owners[args[1]].append(args[0])
        elif predicate == "calls":
            calls.append((args[0], args[1]))

    proofs = {}
    for caller_method, callee_method in calls:
        for source_class in owners.get(caller_method, ()):
            for target_class in owners.get(callee_method, ()):
                key = (source_class, target_class)
                proofs.setdefault(
                    key,
                    [
                        literal("owns", source_class, caller_method),
                        literal("calls", caller_method, callee_method),
                        literal("owns", target_class, callee_method),
                    ],
                )
    return proofs


def validate_training(proofs, examples):
    mismatches = []
    for example in examples:
        predicted = tuple(example["args"]) in proofs
        if predicted != example["positive"]:
            mismatches.append((example, predicted))
    if mismatches:
        raise RuntimeError(f"inferred rule mismatches training examples: {mismatches}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("public"))
    parser.add_argument("--output", type=Path, default=Path("answers.json"))
    args = parser.parse_args()

    proofs = build_proofs(load(args.data_dir / "facts.json"))
    validate_training(proofs, load(args.data_dir / "train.json"))
    predictions = []
    for query in load(args.data_dir / "queries.json"):
        evidence = proofs.get(tuple(query["args"]), [])
        predictions.append(
            {
                "id": query["id"],
                "decision": "SUPPORTED" if evidence else "INCONCLUSIVE",
                "evidence": evidence,
            }
        )

    with args.output.open("w", encoding="utf-8") as stream:
        json.dump({"predictions": predictions}, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
