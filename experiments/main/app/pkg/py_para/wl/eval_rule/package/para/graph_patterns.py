# Convert rule literals to Cypher query fragments.
"""Translate learned rules to Neo4j Cypher graph patterns."""

from __future__ import annotations

from typing import Dict, List, Tuple

from .models import Literal, Rule


RELATION_MAP: Dict[str, Tuple[str, str, str]] = {
    # Map Prolog predicates to Neo4j node labels and relationship types.
    "containsPackage": ("Package", "CONTAINS_PACKAGE", "Package"),
    "containsClass": ("Package", "CONTAINS_CLASS", "Class"),
    "containsMethod": ("Class", "CONTAINS_METHOD", "Method"),
    "methodInClass": ("Method", "METHOD_IN_CLASS", "Class"),
    "importsClass": ("Class", "IMPORTS", "Class"),
    "inheritsClass": ("Class", "INHERITS", "Class"),
    "implementsInterface": ("Class", "INHERITS", "Class"),
    "callsMethod": ("Method", "CALLS", "Method"),
}

METHOD_PROPERTY_MAP: Dict[str, str] = {
    # Map shared methodName and methodArity values to equality checks on node properties.
    "methodName": "name",
    "methodArity": "arity",
}


def rule_to_cypher(rule: Rule) -> str:
    """Convert a rule body to a Cypher MATCH query where possible."""

    patterns: List[str] = []
    comments: List[str] = []
    standalone_nodes: List[str] = []
    property_bindings: Dict[Tuple[str, str], List[str]] = {}
    for lit in rule.body:
        # Convert binary relations to edges; skip unary type predicates.
        pattern = literal_to_pattern(lit)
        if pattern:
            patterns.append(pattern)
        elif lit.arity == 2 and lit.predicate in METHOD_PROPERTY_MAP:
            method_var, value_var = lit.args
            prop = METHOD_PROPERTY_MAP[lit.predicate]
            standalone_nodes.append(f"({method_var}:Method)")
            property_bindings.setdefault((prop, value_var), []).append(method_var)
        else:
            comments.append(f"// Predicate not mapped to a graph relation: {lit.predicate}/{lit.arity}")

    where_clauses: List[str] = []
    for (prop, _value_var), method_vars in sorted(property_bindings.items()):
        unique_vars = sorted(set(method_vars))
        if len(unique_vars) < 2:
            continue
        first = unique_vars[0]
        for other in unique_vars[1:]:
            where_clauses.append(f"{first}.{prop} = {other}.{prop}")

    for node in sorted(set(standalone_nodes)):
        if not any(node in pattern for pattern in patterns):
            patterns.append(node)

    if not patterns:
        # Add a comment when no body predicate has a mapping in RELATION_MAP.
        return "\n".join(comments + ["// No Cypher pattern could be generated."])

    head_args = ", ".join(rule.head.args)
    lines = comments
    lines.append("MATCH")
    lines.append("  " + ",\n  ".join(patterns))
    if where_clauses:
        lines.append("WHERE " + " AND ".join(where_clauses))

    # Return the head variables to show the inferred relation in Neo4j.
    lines.append(f"RETURN DISTINCT {head_args};")
    return "\n".join(lines)


def literal_to_pattern(lit: Literal) -> str | None:
    if lit.arity != 2 or lit.predicate not in RELATION_MAP:
        return None
    left_label, rel, right_label = RELATION_MAP[lit.predicate]
    left, right = lit.args
    return f"({left}:{left_label})-[:{rel}]->({right}:{right_label})"
