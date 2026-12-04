#!/usr/bin/env python3
"""Export a Neo4j subgraph to Popper 2.1.0 compatible bk.pl/exs.pl files.

This script targets the graph schema produced by ParsingProject/ParsingJavaProjects.py:
- (:Package {name})-[:CONTAINS_CLASS]->(:Class {fqn, simpleName})
- (:Class)-[:IMPORTS]->(:Class)

It exports:
- bk.pl: package/class facts and relations (package containment, class membership, imports)
- exs.pl: positive and negative examples for isAllowedToUse/2
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from neo4j import GraphDatabase


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export Neo4j subgraph facts for Popper 2.1.0"
    )
    parser.add_argument(
        "--uri",
        default=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        help="Neo4j URI (default: env NEO4J_URI or bolt://localhost:7687)",
    )
    parser.add_argument(
        "--user",
        default=os.getenv("NEO4J_USER", "neo4j"),
        help="Neo4j username (default: env NEO4J_USER or neo4j)",
    )
    parser.add_argument(
        "--password",
        default=os.environ["NEO4J_PASSWORD"],
        help="Neo4j password (default: env NEO4J_PASSWORD or neo4j)",
    )
    parser.add_argument(
        "--database",
        default=os.getenv("NEO4J_DATABASE", "neo4j"),
        help="Neo4j database name (default: env NEO4J_DATABASE or neo4j)",
    )
    parser.add_argument(
        "--packages",
        nargs="+",
        default=["teammates.logic.api", "teammates.logic.core", "teammates.logic.backdoor"],
        help=(
            "Base package(s) used to select the subgraph. "
            "Each package matches itself and all descendants."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="",
        help="Output directory. Default: ParsingProject/popper_export_<timestamp>",
    )
    parser.add_argument(
        "--max-negatives",
        type=int,
        default=10000,
        help="Maximum number of negative examples (default: 10000)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for negative sampling (default: 42)",
    )
    parser.add_argument(
        "--include-external-import-targets",
        action="store_true",
        help=(
            "If set, keep IMPORTS targets outside selected packages in bk.pl. "
            "Examples still use only selected classes."
        ),
    )
    return parser.parse_args()


def prolog_atom(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def direct_parent(package_name: str) -> str:
    if "." not in package_name:
        return ""
    return package_name.rsplit(".", 1)[0]


def fetch_classes_and_packages(
    driver, database: str, base_packages: Sequence[str]
) -> Tuple[Set[str], Dict[str, str]]:
    query = """
    MATCH (p:Package)-[:CONTAINS_CLASS]->(c:Class)
    WHERE any(pkg IN $packages WHERE p.name = pkg OR p.name STARTS WITH pkg + '.')
    RETURN DISTINCT p.name AS package_name, c.fqn AS class_fqn
    """
    class_to_package: Dict[str, str] = {}
    package_names: Set[str] = set()

    with driver.session(database=database) as session:
        for rec in session.run(query, packages=list(base_packages)):
            pkg = rec["package_name"]
            cls = rec["class_fqn"]
            if not pkg or not cls:
                continue
            class_to_package[cls] = pkg
            package_names.add(pkg)

    return package_names, class_to_package


def fetch_imports(
    driver,
    database: str,
    selected_classes: Set[str],
    include_external_targets: bool,
) -> List[Tuple[str, str]]:
    if not selected_classes:
        return []

    query_internal = """
    MATCH (src:Class)-[:IMPORTS]->(dst:Class)
    WHERE src.fqn IN $classes AND dst.fqn IN $classes
    RETURN DISTINCT src.fqn AS src_fqn, dst.fqn AS dst_fqn
    """

    query_with_external = """
    MATCH (src:Class)-[:IMPORTS]->(dst:Class)
    WHERE src.fqn IN $classes
    RETURN DISTINCT src.fqn AS src_fqn, dst.fqn AS dst_fqn
    """

    query = query_with_external if include_external_targets else query_internal
    imports: Set[Tuple[str, str]] = set()

    with driver.session(database=database) as session:
        for rec in session.run(query, classes=list(selected_classes)):
            src = rec["src_fqn"]
            dst = rec["dst_fqn"]
            if not src or not dst:
                continue
            imports.add((src, dst))

    return sorted(imports)


def fetch_package_for_classes(
    driver,
    database: str,
    class_fqns: Iterable[str],
) -> Dict[str, str]:
    class_list = list(set(class_fqns))
    if not class_list:
        return {}

    query = """
    MATCH (p:Package)-[:CONTAINS_CLASS]->(c:Class)
    WHERE c.fqn IN $classes
    RETURN DISTINCT c.fqn AS class_fqn, p.name AS package_name
    """

    mapping: Dict[str, str] = {}
    with driver.session(database=database) as session:
        for rec in session.run(query, classes=class_list):
            cls = rec["class_fqn"]
            pkg = rec["package_name"]
            if cls and pkg:
                mapping[cls] = pkg
    return mapping


def build_negatives(
    selected_classes: Sequence[str],
    positives: Set[Tuple[str, str]],
    max_negatives: int,
    seed: int,
) -> List[Tuple[str, str]]:
    candidates: List[Tuple[str, str]] = []
    for src in selected_classes:
        for dst in selected_classes:
            if src == dst:
                continue
            pair = (src, dst)
            if pair not in positives:
                candidates.append(pair)

    rnd = random.Random(seed)
    rnd.shuffle(candidates)

    if max_negatives < 0:
        return candidates
    return candidates[:max_negatives]


def write_bk(
    output_file: Path,
    package_names: Set[str],
    class_to_package: Dict[str, str],
    imports: Sequence[Tuple[str, str]],
) -> None:
    classes = sorted(class_to_package.keys())
    package_facts = sorted(package_names)

    contains_package: Set[Tuple[str, str]] = set()
    for pkg in package_facts:
        parent = direct_parent(pkg)
        if parent and parent in package_names:
            contains_package.add((parent, pkg))

    lines: List[str] = []
    lines.append("% Auto-generated for Popper 2.1.0")
    lines.append("% Background knowledge")
    lines.append("")

    for pkg in package_facts:
        lines.append(f"package({prolog_atom(pkg)}).")
    lines.append("")

    for cls in classes:
        lines.append(f"class({prolog_atom(cls)}).")
    lines.append("")

    for cls in classes:
        pkg = class_to_package[cls]
        lines.append(f"in_package({prolog_atom(cls)},{prolog_atom(pkg)}).")
    lines.append("")

    for parent, child in sorted(contains_package):
        lines.append(f"contains_package({prolog_atom(parent)},{prolog_atom(child)}).")
    lines.append("")

    for src, dst in sorted(set(imports)):
        lines.append(f"imports({prolog_atom(src)},{prolog_atom(dst)}).")

    output_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_exs(
    output_file: Path,
    positives: Sequence[Tuple[str, str]],
    negatives: Sequence[Tuple[str, str]],
) -> None:
    lines: List[str] = []
    lines.append("% Auto-generated for Popper 2.1.0")
    lines.append("% Examples for isAllowedToUse/2")
    lines.append("")

    for src, dst in positives:
        lines.append(
            f"pos(isAllowedToUse({prolog_atom(src)},{prolog_atom(dst)}))."
        )
    lines.append("")

    for src, dst in negatives:
        lines.append(
            f"neg(isAllowedToUse({prolog_atom(src)},{prolog_atom(dst)}))."
        )

    output_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_bias(output_file: Path) -> None:
    lines = [
        "% Auto-generated helper file for Popper 2.1.0",
        "head_pred(isAllowedToUse,2).",
        "body_pred(imports,2).",
        "body_pred(in_package,2).",
        "body_pred(contains_package,2).",
        "body_pred(class,1).",
        "body_pred(package,1).",
        "",
        "type(isAllowedToUse,(class,class)).",
        "type(imports,(class,class)).",
        "type(in_package,(class,package)).",
        "type(contains_package,(package,package)).",
        "type(class,(class,)).",
        "type(package,(package,)).",
        "",
        "% Keep the hypothesis compact at first; tune if needed.",
        "max_vars(6).",
        "max_body(6).",
        "max_clauses(4).",
    ]
    output_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()

    timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(args.output_dir) if args.output_dir else Path(
        f"/workspace/ILPandLLM/ParsingProject/popper_export_{timestamp}"
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    driver = GraphDatabase.driver(args.uri, auth=(args.user, args.password))

    try:
        package_names, class_to_package = fetch_classes_and_packages(
            driver, args.database, args.packages
        )
        if not class_to_package:
            raise RuntimeError(
                "No classes found for selected packages. "
                "Please verify package names and graph content."
            )

        selected_classes = set(class_to_package.keys())
        imports = fetch_imports(
            driver,
            args.database,
            selected_classes,
            args.include_external_import_targets,
        )

        if args.include_external_import_targets:
            external_targets = {
                dst for _, dst in imports if dst not in selected_classes
            }
            external_map = fetch_package_for_classes(driver, args.database, external_targets)
            for cls, pkg in external_map.items():
                if cls not in class_to_package:
                    class_to_package[cls] = pkg
                package_names.add(pkg)

        positives = sorted(
            {(src, dst) for src, dst in imports if src in selected_classes and dst in selected_classes}
        )
        negatives = build_negatives(
            sorted(selected_classes),
            set(positives),
            args.max_negatives,
            args.seed,
        )

        bk_file = out_dir / "bk.pl"
        exs_file = out_dir / "exs.pl"
        bias_file = out_dir / "bias.pl"

        write_bk(bk_file, package_names, class_to_package, imports)
        write_exs(exs_file, positives, negatives)
        write_bias(bias_file)

        stats = {
            "packages": len(package_names),
            "classes": len(class_to_package),
            "imports": len(imports),
            "positive_examples": len(positives),
            "negative_examples": len(negatives),
            "selected_base_packages": args.packages,
            "include_external_import_targets": args.include_external_import_targets,
            "neo4j": {
                "uri": args.uri,
                "database": args.database,
                "user": args.user,
            },
            "generated_at": dt.datetime.now().isoformat(),
        }
        (out_dir / "stats.json").write_text(
            json.dumps(stats, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        print("Export completed.")
        print(f"Output directory: {out_dir}")
        print(f"bk.pl: {bk_file}")
        print(f"exs.pl: {exs_file}")
        print(f"bias.pl: {bias_file}")
        print(f"stats.json: {out_dir / 'stats.json'}")
        print("\nPopper command example:")
        print(
            "python3 /workspace/ILPandLLM/ML-Based-Software-Architecture-Rule-Learning/"
            "experiments/experiment\\ 1/Popper/Popper-2.1.0/popper.py "
            f"{out_dir} --timeout 600"
        )
    finally:
        driver.close()


if __name__ == "__main__":
    main()
