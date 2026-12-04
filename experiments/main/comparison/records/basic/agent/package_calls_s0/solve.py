#!/usr/bin/env python3
"""Infer and apply the package-to-package method-call relation."""

import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def load_json(name):
    with (ROOT / "public" / name).open(encoding="utf-8") as handle:
        return json.load(handle)


def derive(facts):
    """Return one deterministic base-fact witness for each derived pair."""
    by_predicate = defaultdict(list)
    for fact in facts:
        by_predicate[fact["predicate"]].append(tuple(fact["args"]))

    # Keep all owners/packages so the implementation remains relational even if
    # an extracted entity happens to have more than one matching base fact.
    owners = defaultdict(list)
    packages = defaultdict(list)
    for cls, method in by_predicate["owns"]:
        owners[method].append(cls)
    for cls, package in by_predicate["inPackage"]:
        packages[cls].append(package)

    witnesses = {}
    for caller, callee in sorted(by_predicate["calls"]):
        for source_class in sorted(owners[caller]):
            for target_class in sorted(owners[callee]):
                for source_package in sorted(packages[source_class]):
                    for target_package in sorted(packages[target_class]):
                        pair = (source_package, target_package)
                        witnesses.setdefault(pair, [
                            literal("inPackage", source_class, source_package),
                            literal("owns", source_class, caller),
                            literal("calls", caller, callee),
                            literal("owns", target_class, callee),
                            literal("inPackage", target_class, target_package),
                        ])
    return witnesses


def main():
    witnesses = derive(load_json("facts.json"))

    # Check the inferred interpretation against every supplied label.
    for example in load_json("train.json"):
        predicted = tuple(example["args"]) in witnesses
        if predicted != example["positive"]:
            raise RuntimeError(f"training mismatch: {example}")

    predictions = []
    for query in load_json("queries.json"):
        evidence = witnesses.get(tuple(query["args"]), [])
        predictions.append({
            "id": query["id"],
            "decision": "SUPPORTED" if evidence else "INCONCLUSIVE",
            "evidence": evidence,
        })

    with (ROOT / "answers.json").open("w", encoding="utf-8") as handle:
        json.dump({"predictions": predictions}, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
