#!/usr/bin/env python3
"""Export Neo4j graph to Popper files using paper-aligned package-level setup.

Goal: reproduce Aleph-style target
  isAllowedToUse(+package, -package)
with background predicates
  package/1, class/1, containsPackage/2, containsClass/2, importsClass/2

This avoids direct target leakage from imports(package,package) -> isAllowedToUse.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from neo4j import GraphDatabase


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export paper-aligned Popper data")
    parser.add_argument("--uri", default=os.getenv("NEO4J_URI", "bolt://localhost:7687"))
    parser.add_argument("--user", default=os.getenv("NEO4J_USER", "neo4j"))
    parser.add_argument("--password", default=os.environ["NEO4J_PASSWORD"])
    parser.add_argument("--database", default=os.getenv("NEO4J_DATABASE", "neo4j"))
    parser.add_argument(
        "--packages",
        nargs="+",
        default=["teammates.logic.api", "teammates.logic.core", "teammates.logic.backdoor"],
        help="Base packages for package-level target isAllowedToUse/2",
    )
    parser.add_argument(
        "--positive-edges",
        nargs="*",
        default=["teammates.logic.api:teammates.logic.core", "teammates.logic.backdoor:teammates.logic.api"],
        help="Positive package edges for exs.pl, format src:dst",
    )
    parser.add_argument(
        "--output-dir",
        default="",
        help="Output dir (default: ParsingProject/popper_export_paper_<timestamp>)",
    )
    return parser.parse_args()


def to_atom_token(name: str) -> str:
    # Aleph-style atoms like teammates_logic_core_ClassName
    token = name.replace("$", "_").replace("-", "_").replace(".", "_")
    cleaned = []
    for ch in token:
        if ch.isalnum() or ch == "_":
            cleaned.append(ch)
        else:
            cleaned.append("_")
    token = "".join(cleaned).strip("_")
    if not token:
        token = "x"
    if token[0].isdigit():
        token = "n_" + token
    return token


def parse_positive_edges(edges: Sequence[str]) -> List[Tuple[str, str]]:
    parsed: List[Tuple[str, str]] = []
    for item in edges:
        if ":" not in item:
            raise ValueError(f"Invalid edge '{item}', expected src:dst")
        src, dst = item.split(":", 1)
        src = src.strip()
        dst = dst.strip()
        if not src or not dst:
            raise ValueError(f"Invalid edge '{item}', empty src or dst")
        parsed.append((src, dst))
    return parsed


def fetch_packages_and_classes(
    driver, database: str, base_packages: Sequence[str]
) -> Tuple[Set[str], Dict[str, str]]:
    query = """
    MATCH (p:Package)-[:CONTAINS_CLASS]->(c:Class)
    WHERE any(pkg IN $packages WHERE p.name = pkg OR p.name STARTS WITH pkg + '.')
    RETURN DISTINCT p.name AS package_name, c.fqn AS class_fqn
    """
    packages: Set[str] = set()
    class_to_package: Dict[str, str] = {}
    with driver.session(database=database) as session:
        for rec in session.run(query, packages=list(base_packages)):
            pkg = rec["package_name"]
            cls = rec["class_fqn"]
            if not pkg or not cls:
                continue
            packages.add(pkg)
            class_to_package[cls] = pkg
    return packages, class_to_package


def fetch_imports_class(
    driver, database: str, selected_classes: Iterable[str]
) -> Set[Tuple[str, str]]:
    classes = sorted(set(selected_classes))
    if not classes:
        return set()
    query = """
    MATCH (src:Class)-[:IMPORTS]->(dst:Class)
    WHERE src.fqn IN $classes AND dst.fqn IN $classes
    RETURN DISTINCT src.fqn AS src_fqn, dst.fqn AS dst_fqn
    """
    imports: Set[Tuple[str, str]] = set()
    with driver.session(database=database) as session:
        for rec in session.run(query, classes=classes):
            src = rec["src_fqn"]
            dst = rec["dst_fqn"]
            if src and dst:
                imports.add((src, dst))
    return imports


def contains_package_edges(packages: Iterable[str]) -> Set[Tuple[str, str]]:
    s = set(packages)
    edges: Set[Tuple[str, str]] = set()
    for pkg in s:
        if "." not in pkg:
            continue
        parent = pkg.rsplit(".", 1)[0]
        if parent in s:
            edges.add((parent, pkg))
    return edges


def write_bk(
    out_path: Path,
    packages: Set[str],
    class_to_package: Dict[str, str],
    imports_class: Set[Tuple[str, str]],
) -> None:
    pkg_atom = {p: to_atom_token(p) for p in sorted(packages)}
    cls_atom = {c: to_atom_token(c) for c in sorted(class_to_package.keys())}

    lines: List[str] = []
    lines.append("% Auto-generated paper-aligned background knowledge")
    lines.append("% Ensure predicates exist even if this slice has zero facts.")
    lines.append("containsPackage(_,_) :- fail.")
    lines.append("containsClass(_,_) :- fail.")
    lines.append("importsClass(_,_) :- fail.")
    lines.append("")

    for p in sorted(packages):
        lines.append(f"package({pkg_atom[p]}).")
    lines.append("")

    for c in sorted(class_to_package.keys()):
        lines.append(f"class({cls_atom[c]}).")
    lines.append("")

    for parent, child in sorted(contains_package_edges(packages)):
        lines.append(f"containsPackage({pkg_atom[parent]}, {pkg_atom[child]}).")
    lines.append("")

    for cls, pkg in sorted(class_to_package.items()):
        lines.append(f"containsClass({pkg_atom[pkg]}, {cls_atom[cls]}).")
    lines.append("")

    for src, dst in sorted(imports_class):
        if src in cls_atom and dst in cls_atom:
            lines.append(f"importsClass({cls_atom[src]}, {cls_atom[dst]}).")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_exs(
    out_path: Path,
    base_packages: Sequence[str],
    positives: Sequence[Tuple[str, str]],
) -> None:
    base = list(dict.fromkeys(base_packages))
    pkg_atom = {p: to_atom_token(p) for p in base}
    pos_set = set(positives)

    negatives: List[Tuple[str, str]] = []
    for a in base:
        for b in base:
            if a == b:
                continue
            if (a, b) not in pos_set:
                negatives.append((a, b))

    lines: List[str] = []
    lines.append("% Auto-generated paper-aligned examples")
    lines.append("")

    for a, b in sorted(pos_set):
        lines.append(f"pos(isAllowedToUse({pkg_atom[a]}, {pkg_atom[b]})).")
    lines.append("")

    for a, b in sorted(negatives):
        lines.append(f"neg(isAllowedToUse({pkg_atom[a]}, {pkg_atom[b]})).")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_bias(out_path: Path) -> None:
    lines = [
        "% Auto-generated paper-aligned bias for Popper 2.1.0",
        "head_pred(isAllowedToUse,2).",
        "body_pred(package,1).",
        "body_pred(class,1).",
        "body_pred(containsPackage,2).",
        "body_pred(containsClass,2).",
        "body_pred(importsClass,2).",
        "",
        "type(isAllowedToUse,(package,package)).",
        "type(package,(package,)).",
        "type(class,(class,)).",
        "type(containsPackage,(package,package)).",
        "type(containsClass,(package,class)).",
        "type(importsClass,(class,class)).",
        "",
        "max_vars(6).",
        "max_body(6).",
        "max_clauses(4).",
    ]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    positives = parse_positive_edges(args.positive_edges)
    pos_nodes = {x for edge in positives for x in edge}
    for p in pos_nodes:
        if p not in args.packages:
            raise ValueError(f"Positive edge package not in --packages: {p}")

    out_dir = Path(args.output_dir) if args.output_dir else Path(
        f"/workspace/ILPandLLM/ParsingProject/popper_export_paper_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    driver = GraphDatabase.driver(args.uri, auth=(args.user, args.password))
    try:
        packages, class_to_package = fetch_packages_and_classes(driver, args.database, args.packages)
        imports_class = fetch_imports_class(driver, args.database, class_to_package.keys())

        write_bk(out_dir / "bk.pl", packages, class_to_package, imports_class)
        write_exs(out_dir / "exs.pl", args.packages, positives)
        write_bias(out_dir / "bias.pl")

        stats = {
            "base_packages": args.packages,
            "positive_edges": positives,
            "package_count_in_bk": len(packages),
            "class_count_in_bk": len(class_to_package),
            "importsClass_count_in_bk": len(imports_class),
            "generated_at": dt.datetime.now().isoformat(),
        }
        (out_dir / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")

        print("Export completed (paper-aligned).")
        print(f"Output directory: {out_dir}")
        print(f"Popper run: python3 \"/workspace/ILPandLLM/ML-Based-Software-Architecture-Rule-Learning/experiments/experiment 1/Popper/Popper-2.1.0/popper.py\" {out_dir} --timeout 300")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
