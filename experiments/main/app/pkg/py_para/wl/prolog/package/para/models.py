# Define predicates, facts, rules, examples, and evaluation metrics.
"""Shared data structures for PARF.

The classes in this file are intentionally small and serializable.  The
learning pipeline passes these objects between the parser, the LLM-guidance
layer, Popper execution, evaluation, and output generation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class PredicateSpec:
    """A predicate declaration from a Popper bias file."""

    # Predicate name, such as containsClass.
    name: str

    # Argument count, such as 2 for containsClass/2.
    arity: int

    # Argument types from Popper declarations, such as ("package", "class").
    types: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def signature(self) -> str:
        return f"{self.name}/{self.arity}"


@dataclass(frozen=True)
class Literal:
    """A Prolog literal such as containsClass(A,C)."""

    # Predicate name.
    predicate: str

    # Arguments may be variables such as A/B/C or ground constants.
    args: Tuple[str, ...]

    @property
    def arity(self) -> int:
        return len(self.args)

    def variables(self) -> List[str]:
        # Return the Prolog variables in this literal.
        return [arg for arg in self.args if is_variable(arg)]


@dataclass(frozen=True)
class Rule:
    """A Horn clause with an optional confidence weight."""

    # Rule head, such as isAllowedToUse(A,B).
    head: Literal

    # Rule body, such as containsClass(A,C), importsClass(C,D).
    body: Tuple[Literal, ...]

    # PARF rule weight; not a native Popper field.
    confidence: Optional[float] = None

    # Rule source, such as popper, heuristic_llm, llama_cpp, or json_llm.
    source: str = "unknown"


@dataclass(frozen=True)
class Example:
    """A positive or negative example for the target predicate."""

    # Ground instance of the target predicate.
    literal: Literal

    # True for pos(...), False for neg(...).
    positive: bool


@dataclass
class TaskData:
    """All information loaded from a Popper task directory."""

    # Original Popper task directory.
    task_dir: str

    # Target declared by head_pred.
    target: PredicateSpec

    # Body predicates keyed by name and arity, such as containsClass/2.
    predicates: Dict[str, PredicateSpec]

    # Ground facts from bk.pl.
    facts: List[Literal]

    # Positive and negative examples from exs.pl.
    examples: List[Example]

    # Original bias.pl lines.
    bias_lines: List[str]

    # Popper search limits, adjustable through guidance and feedback.
    max_vars: int = 6
    max_body: int = 6
    max_clauses: int = 4


@dataclass
class Guidance:
    """LLM or heuristic guidance used to prune ILP search."""

    # Full predicate ranking from the guidance provider.
    ranked_predicates: List[str]

    # Predicate subset written to the pruned bias.pl.
    selected_predicates: List[str]

    # Guidance candidates evaluated alongside rules learned by Popper.
    candidate_rules: List[Rule]

    # Record optional type constraints; write bias types from TaskData.
    type_constraints: Dict[str, Tuple[str, ...]] = field(default_factory=dict)

    # Search limits.
    max_vars: int = 6
    max_body: int = 6
    max_clauses: int = 4
    confidence: float = 0.5
    rationale: str = ""


@dataclass
class RuleMetrics:
    """Coverage metrics computed on a task's examples."""

    # Counts of true positives, false positives, true negatives, and false negatives.
    tp: int
    fp: int
    tn: int
    fn: int
    precision: float
    recall: float
    accuracy: float
    f1: float

    @property
    def feedback_label(self) -> str:
        """Classify a rule for closed-loop refinement."""

        # False positives without false negatives indicate an overly general rule.
        if self.fp > 0 and self.fn == 0:
            return "too_general"

        # False negatives without false positives indicate an overly specific rule.
        if self.fn > 0 and self.fp == 0:
            return "too_specific"

        # Record mixed errors when both false positives and false negatives occur.
        if self.fp > 0 and self.fn > 0:
            return "mixed_errors"
        return "consistent"


def is_variable(token: str) -> bool:
    """Return True for Prolog-style variables.

    Popper outputs variables as `A`, `B`, `V1`, etc. Quoted atoms and lower-case
    identifiers are constants.
    """

    if not token:
        return False
    return token[0].isupper() or token[0] == "_"


def predicate_key(name: str, arity: int) -> str:
    # Include arity in the key to distinguish predicates with the same name.
    return f"{name}/{arity}"


def ensure_sequence(value: Sequence[str] | str) -> Tuple[str, ...]:
    # Convert a string or a sequence of strings to a tuple.
    if isinstance(value, str):
        return (value,)
    return tuple(value)
