#!/usr/bin/env python3
"""Infer and apply the learned class-to-class call relation."""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def solve(data_dir: Path):
    facts = json.loads((data_dir / "facts.json").read_text())
    queries = json.loads((data_dir / "queries.json").read_text())

    owned = defaultdict(list)
    owners = defaultdict(list)
    calls = defaultdict(list)
    for fact in facts:
        predicate, args = fact["predicate"], fact["args"]
        if predicate == "owns":
            class_id, method_id = args
            owned[class_id].append(method_id)
            owners[method_id].append(class_id)
        elif predicate == "calls":
            caller, callee = args
            calls[caller].append(callee)

    # Index proofs by their class endpoints. Sorting makes evidence reproducible.
    proofs = {}
    for source in sorted(owned):
        for caller in sorted(owned[source]):
            for callee in sorted(calls[caller]):
                for target in sorted(owners[callee]):
                    proofs.setdefault(
                        (source, target),
                        [
                            literal("owns", source, caller),
                            literal("calls", caller, callee),
                            literal("owns", target, callee),
                        ],
                    )

    predictions = []
    for query in queries:
        key = tuple(query["args"])
        evidence = proofs.get(key, [])
        predictions.append(
            {
                "id": query["id"],
                "decision": "SUPPORTED" if evidence else "INCONCLUSIVE",
                "evidence": evidence,
            }
        )
    return {"predictions": predictions}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("public"))
    parser.add_argument("--output", type=Path, default=Path("answers.json"))
    args = parser.parse_args()
    args.output.write_text(json.dumps(solve(args.data_dir), indent=2) + "\n")


if __name__ == "__main__":
    main()
