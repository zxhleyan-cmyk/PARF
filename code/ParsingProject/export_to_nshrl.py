#!/usr/bin/env python3
"""Export a richer Neo4j software graph to Agent‑Symbolic Hybrid Rule Learning (AS-HRL)/Popper tasks.

This exporter goes beyond the paper reproduction setup.  It keeps the original
package/class/import facts, and additionally exports:

- package containment
- class containment
- method containment
- class inheritance / interface implementation
- method calls
- inferred same-name/same-arity method facts

It can create several learning targets:

- `isAllowedToUse/2`: package-level dependency rule
- `canCallClass/2`: class-level method-call rule
- `overridesMethod/2`: method-level override/inheritance rule

The last two tasks are intended to demonstrate AS-HRL on relationships that
the original paper's minimal package/class setting does not cover.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from neo4j import GraphDatabase


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export AS-HRL rich Popper task from Neo4j")
    parser.add_argument("--uri", default=os.getenv("NEO4J_URI", "bolt://localhost:7687"))
    parser.add_argument("--user", default=os.getenv("NEO4J_USER", "neo4j"))
    parser.add_argument("--password", default=os.environ["NEO4J_PASSWORD"])
    parser.add_argument("--database", default=os.getenv("NEO4J_DATABASE", "neo4j"))
    parser.add_argument(
        "--packages",
        nargs="+",
        default=["teammates.logic", "teammates.storage"],
        help="Base packages. Each package matches itself and descendants.",
    )
    parser.add_argument(
        "--target",
        choices=["isAllowedToUse", "canCallClass", "overridesMethod"],
        default="canCallClass",
        help="Learning target to generate.",
    )
    parser.add_argument("--output-dir", default="", help="Output dir; default uses timestamp")
    parser.add_argument("--max-positives", type=int, default=200, help="Cap positive examples for large graphs")
    parser.add_argument("--max-negatives", type=int, default=400, help="Cap negative examples")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def atom(value: str) -> str:
    """Convert arbitrary Java names/signatures to stable Prolog atoms."""

    token = value.replace("$", "_").replace("-", "_").replace(".", "_")
    token = re.sub(r"[^0-9A-Za-z_]", "_", token).strip("_")
    token = re.sub(r"_+", "_", token)
    if not token:
        token = "x"
    if token[0].isdigit():
        token = "n_" + token
    return token


def method_arity(signature: str) -> str:
    """Extract a method arity token from `pkg.Class.method(T1,T2)`."""

    if "(" not in signature or ")" not in signature:
        return "arity_0"
    params = signature.split("(", 1)[1].rsplit(")", 1)[0].strip()
    if not params:
        return "arity_0"
    return f"arity_{len([p for p in params.split(',') if p.strip()])}"


def direct_parent(package_name: str) -> str:
    return package_name.rsplit(".", 1)[0] if "." in package_name else ""


def fetch_graph(driver, database: str, base_packages: Sequence[str]) -> Dict[str, object]:
    """Fetch selected subgraph from Neo4j.

    这里尽量只按包过滤 Class，再由 Class 扩展到 Method 和内部关系。
    外部 Java/JDK 类可能作为 import/inherits 目标存在，但默认不作为学习样例实体。
    """

    query_classes = """
    MATCH (p:Package)-[:CONTAINS_CLASS]->(c:Class)
    WHERE any(pkg IN $packages WHERE p.name = pkg OR p.name STARTS WITH pkg + '.')
    RETURN DISTINCT p.name AS package_name, c.fqn AS class_fqn, c.simpleName AS simple_name
    """
    class_to_package: Dict[str, str] = {}
    class_simple: Dict[str, str] = {}
    packages: Set[str] = set()
    with driver.session(database=database) as session:
        for rec in session.run(query_classes, packages=list(base_packages)):
            pkg = rec["package_name"]
            cls = rec["class_fqn"]
            if not pkg or not cls:
                continue
            packages.add(pkg)
            class_to_package[cls] = pkg
            class_simple[cls] = rec["simple_name"] or cls.rsplit(".", 1)[-1]

    classes = sorted(class_to_package)
    if not classes:
        raise RuntimeError("No classes found. Check --packages and Neo4j content.")

    query_methods = """
    MATCH (c:Class)-[:CONTAINS_METHOD]->(m:Method)
    WHERE c.fqn IN $classes
    RETURN DISTINCT c.fqn AS class_fqn, m.signature AS signature, m.name AS method_name
    """
    method_to_class: Dict[str, str] = {}
    method_name: Dict[str, str] = {}
    with driver.session(database=database) as session:
        for rec in session.run(query_methods, classes=classes):
            sig = rec["signature"]
            cls = rec["class_fqn"]
            if sig and cls:
                method_to_class[sig] = cls
                method_name[sig] = rec["method_name"] or sig.split("(", 1)[0].rsplit(".", 1)[-1]

    methods = sorted(method_to_class)

    def fetch_pairs(query: str, **params) -> Set[Tuple[str, str]]:
        pairs: Set[Tuple[str, str]] = set()
        with driver.session(database=database) as session:
            for rec in session.run(query, **params):
                a = rec["a"]
                b = rec["b"]
                if a and b:
                    pairs.add((a, b))
        return pairs

    imports = fetch_pairs(
        """
        MATCH (a:Class)-[:IMPORTS]->(b:Class)
        WHERE a.fqn IN $classes AND b.fqn IN $classes
        RETURN DISTINCT a.fqn AS a, b.fqn AS b
        """,
        classes=classes,
    )
    extends = fetch_pairs(
        """
        MATCH (a:Class)-[r:INHERITS]->(b:Class)
        WHERE a.fqn IN $classes AND b.fqn IN $classes AND r.type = 'extends'
        RETURN DISTINCT a.fqn AS a, b.fqn AS b
        """,
        classes=classes,
    )
    implements = fetch_pairs(
        """
        MATCH (a:Class)-[r:INHERITS]->(b:Class)
        WHERE a.fqn IN $classes AND b.fqn IN $classes AND r.type = 'implements'
        RETURN DISTINCT a.fqn AS a, b.fqn AS b
        """,
        classes=classes,
    )
    calls = fetch_pairs(
        """
        MATCH (a:Method)-[:CALLS]->(b:Method)
        WHERE a.signature IN $methods AND b.signature IN $methods
        RETURN DISTINCT a.signature AS a, b.signature AS b
        """,
        methods=methods,
    )

    package_edges = {
        (direct_parent(pkg), pkg)
        for pkg in packages
        if direct_parent(pkg) and direct_parent(pkg) in packages
    }

    return {
        "packages": packages,
        "class_to_package": class_to_package,
        "class_simple": class_simple,
        "method_to_class": method_to_class,
        "method_name": method_name,
        "imports": imports,
        "extends": extends,
        "implements": implements,
        "calls": calls,
        "package_edges": package_edges,
    }


def build_same_method_facts(method_name: Dict[str, str]) -> Tuple[Set[Tuple[str, str]], Set[Tuple[str, str]]]:
    """Build method equality helper facts without creating a huge cross product.

    不能对所有同 arity 方法两两生成 sameMethodArity/2，否则大型项目会产生
    数百万甚至数千万事实。覆写判断只需要“同名方法之间是否 arity 相同”，
    所以这里先按 methodName 分组，再在组内生成 sameName/sameArity。
    """

    same_name: Set[Tuple[str, str]] = set()
    same_arity: Set[Tuple[str, str]] = set()

    by_name: Dict[str, List[str]] = {}
    for method, name in method_name.items():
        by_name.setdefault(name, []).append(method)

    for methods in by_name.values():
        methods = sorted(methods)
        for i, left in enumerate(methods):
            for right in methods[i + 1 :]:
                # 同名事实已经大幅缩小搜索空间；同 arity 只在同名候选中判断。
                same_name.add((left, right))
                same_name.add((right, left))
                if method_arity(left) != method_arity(right):
                    continue
                same_arity.add((left, right))
                same_arity.add((right, left))
    return same_name, same_arity


def build_override_examples(graph: Dict[str, object]) -> Set[Tuple[str, str]]:
    """Infer method override examples from inheritance + equal method name/arity."""

    method_to_class: Dict[str, str] = graph["method_to_class"]  # type: ignore[assignment]
    method_name: Dict[str, str] = graph["method_name"]  # type: ignore[assignment]
    inherits = set(graph["extends"]) | set(graph["implements"])  # type: ignore[arg-type]
    methods_by_class: Dict[str, List[str]] = {}
    for method, cls in method_to_class.items():
        methods_by_class.setdefault(cls, []).append(method)

    positives: Set[Tuple[str, str]] = set()
    for sub_cls, super_cls in inherits:
        for sub_method in methods_by_class.get(sub_cls, []):
            for super_method in methods_by_class.get(super_cls, []):
                if method_name.get(sub_method) != method_name.get(super_method):
                    continue
                if method_arity(sub_method) != method_arity(super_method):
                    continue
                positives.add((sub_method, super_method))
    return positives


def build_override_hard_negatives(graph: Dict[str, object], positives: Set[Tuple[str, str]]) -> Set[Tuple[str, str]]:
    """Build hard negatives for method override learning.

    Hard negatives come from the same inheritance edge as positives: pair each
    subclass method with each superclass/interface method, but exclude real
    same-name/same-arity overrides.  This prevents Popper from learning the
    over-general rule "any subclass method overrides any superclass method".
    """

    method_to_class: Dict[str, str] = graph["method_to_class"]  # type: ignore[assignment]
    inherits = set(graph["extends"]) | set(graph["implements"])  # type: ignore[arg-type]
    methods_by_class: Dict[str, List[str]] = {}
    for method, cls in method_to_class.items():
        methods_by_class.setdefault(cls, []).append(method)

    negatives: Set[Tuple[str, str]] = set()
    for sub_cls, super_cls in inherits:
        for sub_method in methods_by_class.get(sub_cls, []):
            for super_method in methods_by_class.get(super_cls, []):
                pair = (sub_method, super_method)
                if pair not in positives and sub_method != super_method:
                    negatives.add(pair)
    return negatives


def sample_pairs(
    positives: Set[Tuple[str, str]],
    universe_left: Sequence[str],
    universe_right: Sequence[str],
    max_positives: int,
    max_negatives: int,
    seed: int,
) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    rnd = random.Random(seed)
    pos = sorted(positives)
    rnd.shuffle(pos)
    if max_positives >= 0:
        pos = pos[:max_positives]
    pos_set = set(pos)

    candidates = []
    for a in universe_left:
        for b in universe_right:
            if a == b:
                continue
            pair = (a, b)
            if pair not in positives:
                candidates.append(pair)
    rnd.shuffle(candidates)
    neg = candidates[:max_negatives] if max_negatives >= 0 else candidates
    return sorted(pos), sorted(neg)


def sample_from_candidates(
    positives: Set[Tuple[str, str]],
    negative_candidates: Set[Tuple[str, str]],
    max_positives: int,
    max_negatives: int,
    seed: int,
) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    """Sample positives and precomputed hard negatives."""

    rnd = random.Random(seed)
    pos = sorted(positives)
    rnd.shuffle(pos)
    if max_positives >= 0:
        pos = pos[:max_positives]

    neg = sorted(pair for pair in negative_candidates if pair not in positives and pair[0] != pair[1])
    rnd.shuffle(neg)
    if max_negatives >= 0:
        neg = neg[:max_negatives]
    return sorted(pos), sorted(neg)


def write_bk(path: Path, graph: Dict[str, object]) -> Dict[str, Dict[str, str]]:
    packages: Set[str] = graph["packages"]  # type: ignore[assignment]
    class_to_package: Dict[str, str] = graph["class_to_package"]  # type: ignore[assignment]
    method_to_class: Dict[str, str] = graph["method_to_class"]  # type: ignore[assignment]
    method_name: Dict[str, str] = graph["method_name"]  # type: ignore[assignment]
    imports: Set[Tuple[str, str]] = graph["imports"]  # type: ignore[assignment]
    extends: Set[Tuple[str, str]] = graph["extends"]  # type: ignore[assignment]
    implements: Set[Tuple[str, str]] = graph["implements"]  # type: ignore[assignment]
    calls: Set[Tuple[str, str]] = graph["calls"]  # type: ignore[assignment]
    package_edges: Set[Tuple[str, str]] = graph["package_edges"]  # type: ignore[assignment]

    pkg_atom = {p: atom(p) for p in sorted(packages)}
    cls_atom = {c: atom(c) for c in sorted(class_to_package)}
    meth_atom = {m: atom(m) for m in sorted(method_to_class)}
    name_atom = {n: atom(f"name_{n}") for n in sorted(set(method_name.values()))}
    arity_atom = {m: method_arity(m) for m in sorted(method_to_class)}
    same_name, same_arity = build_same_method_facts(method_name)

    lines: List[str] = [
        "% Auto-generated AS-HRL rich background knowledge",
        "% Placeholder rules keep predicates defined when a slice has zero facts.",
        "containsPackage(_,_) :- fail.",
        "containsClass(_,_) :- fail.",
        "containsMethod(_,_) :- fail.",
        "importsClass(_,_) :- fail.",
        "extendsClass(_,_) :- fail.",
        "implementsInterface(_,_) :- fail.",
        "inheritsClass(_,_) :- fail.",
        "callsMethod(_,_) :- fail.",
        "methodName(_,_) :- fail.",
        "methodArity(_,_) :- fail.",
        "sameMethodName(_,_) :- fail.",
        "sameMethodArity(_,_) :- fail.",
        "",
    ]

    for p in sorted(packages):
        lines.append(f"package({pkg_atom[p]}).")
    lines.append("")
    for c in sorted(class_to_package):
        lines.append(f"class({cls_atom[c]}).")
    lines.append("")
    for m in sorted(method_to_class):
        lines.append(f"method({meth_atom[m]}).")
    lines.append("")
    for parent, child in sorted(package_edges):
        lines.append(f"containsPackage({pkg_atom[parent]}, {pkg_atom[child]}).")
    lines.append("")
    for c, p in sorted(class_to_package.items()):
        lines.append(f"containsClass({pkg_atom[p]}, {cls_atom[c]}).")
    lines.append("")
    for m, c in sorted(method_to_class.items()):
        lines.append(f"containsMethod({cls_atom[c]}, {meth_atom[m]}).")
    lines.append("")
    for c1, c2 in sorted(imports):
        lines.append(f"importsClass({cls_atom[c1]}, {cls_atom[c2]}).")
    lines.append("")
    for c1, c2 in sorted(extends):
        lines.append(f"extendsClass({cls_atom[c1]}, {cls_atom[c2]}).")
        lines.append(f"inheritsClass({cls_atom[c1]}, {cls_atom[c2]}).")
    for c1, c2 in sorted(implements):
        lines.append(f"implementsInterface({cls_atom[c1]}, {cls_atom[c2]}).")
        lines.append(f"inheritsClass({cls_atom[c1]}, {cls_atom[c2]}).")
    lines.append("")
    for m1, m2 in sorted(calls):
        lines.append(f"callsMethod({meth_atom[m1]}, {meth_atom[m2]}).")
    lines.append("")
    for m, name in sorted(method_name.items()):
        lines.append(f"methodName({meth_atom[m]}, {name_atom[name]}).")
        lines.append(f"methodArity({meth_atom[m]}, {arity_atom[m]}).")
    lines.append("")
    for m1, m2 in sorted(same_name):
        if m1 in meth_atom and m2 in meth_atom:
            lines.append(f"sameMethodName({meth_atom[m1]}, {meth_atom[m2]}).")
    lines.append("")
    for m1, m2 in sorted(same_arity):
        if m1 in meth_atom and m2 in meth_atom:
            lines.append(f"sameMethodArity({meth_atom[m1]}, {meth_atom[m2]}).")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"package": pkg_atom, "class": cls_atom, "method": meth_atom, "name": name_atom, "arity": arity_atom}


def target_examples(
    target: str,
    graph: Dict[str, object],
    mapping: Dict[str, Dict[str, str]],
    max_positives: int,
    max_negatives: int,
    seed: int,
) -> Tuple[str, Tuple[str, str], List[Tuple[str, str]], List[Tuple[str, str]]]:
    class_to_package: Dict[str, str] = graph["class_to_package"]  # type: ignore[assignment]
    method_to_class: Dict[str, str] = graph["method_to_class"]  # type: ignore[assignment]

    if target == "isAllowedToUse":
        imports: Set[Tuple[str, str]] = graph["imports"]  # type: ignore[assignment]
        calls: Set[Tuple[str, str]] = graph["calls"]  # type: ignore[assignment]
        positives = {
            (class_to_package[a], class_to_package[b])
            for a, b in imports
            if a in class_to_package and b in class_to_package and class_to_package[a] != class_to_package[b]
        }
        positives |= {
            (class_to_package[method_to_class[a]], class_to_package[method_to_class[b]])
            for a, b in calls
            if a in method_to_class
            and b in method_to_class
            and method_to_class[a] in class_to_package
            and method_to_class[b] in class_to_package
            and class_to_package[method_to_class[a]] != class_to_package[method_to_class[b]]
        }
        pos, neg = sample_pairs(positives, sorted(graph["packages"]), sorted(graph["packages"]), max_positives, max_negatives, seed)  # type: ignore[arg-type]
        return "isAllowedToUse", ("package", "package"), [(mapping["package"][a], mapping["package"][b]) for a, b in pos], [(mapping["package"][a], mapping["package"][b]) for a, b in neg]

    if target == "canCallClass":
        calls: Set[Tuple[str, str]] = graph["calls"]  # type: ignore[assignment]
        positives = {
            (method_to_class[a], method_to_class[b])
            for a, b in calls
            if a in method_to_class and b in method_to_class and method_to_class[a] != method_to_class[b]
        }
        classes = sorted(class_to_package)
        pos, neg = sample_pairs(positives, classes, classes, max_positives, max_negatives, seed)
        return "canCallClass", ("class", "class"), [(mapping["class"][a], mapping["class"][b]) for a, b in pos], [(mapping["class"][a], mapping["class"][b]) for a, b in neg]

    positives = build_override_examples(graph)
    same_name, same_arity = build_same_method_facts(graph["method_name"])  # type: ignore[arg-type]

    # Hard negatives 由两部分组成：
    # 1. 同继承边上的非覆写方法对，迫使规则使用 sameMethodName/sameMethodArity；
    # 2. 同名同参数但无继承关系的方法对，迫使规则使用 inheritsClass。
    hard_negatives = build_override_hard_negatives(graph, positives)
    hard_negatives |= same_name.intersection(same_arity) - positives
    if len(hard_negatives) < max_negatives:
        methods = sorted(method_to_class)
        _, easy_negatives = sample_pairs(positives, methods, methods, 0, max_negatives - len(hard_negatives), seed)
        hard_negatives |= set(easy_negatives)

    pos, neg = sample_from_candidates(positives, hard_negatives, max_positives, max_negatives, seed)
    return "overridesMethod", ("method", "method"), [(mapping["method"][a], mapping["method"][b]) for a, b in pos], [(mapping["method"][a], mapping["method"][b]) for a, b in neg]


def write_exs(path: Path, target_name: str, positives: Sequence[Tuple[str, str]], negatives: Sequence[Tuple[str, str]]) -> None:
    lines: List[str] = ["% Auto-generated AS-HRL examples", ""]
    for a, b in positives:
        lines.append(f"pos({target_name}({a}, {b})).")
    lines.append("")
    for a, b in negatives:
        lines.append(f"neg({target_name}({a}, {b})).")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_bias(path: Path, target_name: str, target_types: Tuple[str, str]) -> None:
    lines = [
        "% Auto-generated AS-HRL rich bias for Popper",
        f"head_pred({target_name},2).",
        "body_pred(package,1).",
        "body_pred(class,1).",
        "body_pred(method,1).",
        "body_pred(containsPackage,2).",
        "body_pred(containsClass,2).",
        "body_pred(containsMethod,2).",
        "body_pred(importsClass,2).",
        "body_pred(extendsClass,2).",
        "body_pred(implementsInterface,2).",
        "body_pred(inheritsClass,2).",
        "body_pred(callsMethod,2).",
        "body_pred(methodName,2).",
        "body_pred(methodArity,2).",
        "body_pred(sameMethodName,2).",
        "body_pred(sameMethodArity,2).",
        "",
        f"type({target_name},({target_types[0]},{target_types[1]})).",
        "type(package,(package,)).",
        "type(class,(class,)).",
        "type(method,(method,)).",
        "type(containsPackage,(package,package)).",
        "type(containsClass,(package,class)).",
        "type(containsMethod,(class,method)).",
        "type(importsClass,(class,class)).",
        "type(extendsClass,(class,class)).",
        "type(implementsInterface,(class,class)).",
        "type(inheritsClass,(class,class)).",
        "type(callsMethod,(method,method)).",
        "type(methodName,(method,name)).",
        "type(methodArity,(method,arity)).",
        "type(sameMethodName,(method,method)).",
        "type(sameMethodArity,(method,method)).",
        "",
        "max_vars(8).",
        "max_body(8).",
        "max_clauses(4).",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_metadata(path: Path, graph: Dict[str, object], mapping: Dict[str, Dict[str, str]], target: str, positives: int, negatives: int) -> None:
    payload = {
        "target": target,
        "counts": {
            "packages": len(graph["packages"]),
            "classes": len(graph["class_to_package"]),
            "methods": len(graph["method_to_class"]),
            "containsPackage": len(graph["package_edges"]),
            "importsClass": len(graph["imports"]),
            "extendsClass": len(graph["extends"]),
            "implementsInterface": len(graph["implements"]),
            "callsMethod": len(graph["calls"]),
            "positive_examples": positives,
            "negative_examples": negatives,
        },
        "generated_at": dt.datetime.now().isoformat(),
        "mapping": mapping,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(args.output_dir) if args.output_dir else Path(
        f"/workspace/ILPandLLM/ParsingProject/nshrl_export_{args.target}_{timestamp}"
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    driver = GraphDatabase.driver(args.uri, auth=(args.user, args.password))
    try:
        graph = fetch_graph(driver, args.database, args.packages)
    finally:
        driver.close()

    mapping = write_bk(out_dir / "bk.pl", graph)
    target_name, target_types, positives, negatives = target_examples(
        args.target,
        graph,
        mapping,
        args.max_positives,
        args.max_negatives,
        args.seed,
    )
    write_exs(out_dir / "exs.pl", target_name, positives, negatives)
    write_bias(out_dir / "bias.pl", target_name, target_types)
    write_metadata(out_dir / "metadata.json", graph, mapping, target_name, len(positives), len(negatives))

    print("AS-HRL export completed.")
    print(f"Output directory: {out_dir}")
    print(f"Target: {target_name}")
    print(f"Positive examples: {len(positives)}")
    print(f"Negative examples: {len(negatives)}")


if __name__ == "__main__":
    main()
