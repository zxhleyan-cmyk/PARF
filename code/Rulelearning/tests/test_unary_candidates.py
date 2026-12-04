"""Tests for typed branch generation and its native callers."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from nshrl.models import Literal, PredicateSpec, TaskData
from nshrl.prolog import parse_rule, rule_to_text
from nshrl.unary_candidates import expand_unary_guards
from nshrl.unary_candidates import _expand_bound_guards as original
from nshrl.evaluate import covers
from nshrl.models import Example


def fixture(reverse=False):
    signatures = {"link": ("item", "item"),
                  "member": ("group", "item") if reverse else ("item", "group"),
                  "red": ("group",), "blue": ("group",), "active": ("item",)}
    specs = [PredicateSpec(n, len(t), t) for n, t in signatures.items()]
    task = TaskData("", PredicateSpec("answer", 2, ("item", "item")),
                    {s.signature: s for s in specs}, [], [], [], max_body=6, max_vars=5)
    return task, parse_rule("answer(A,B) :- link(A,B)."), list(signatures)


def has_branch(rule, anchor, relation, condition, position=0):
    return any(l.predicate == relation and l.args[position] == anchor
               and Literal(condition, (l.args[1 - position],)) in rule.body for l in rule.body)


class CandidateTests(unittest.TestCase):
    def test_two_branches_and_direct_condition(self):
        task, base, selected = fixture()
        candidates = expand_unary_guards(task, [base], selected)
        self.assertTrue(any(has_branch(r, "A", "member", "red")
                            and has_branch(r, "B", "member", "blue")
                            and Literal("active", ("A",)) in r.body for r in candidates))

    def test_reverse_relation(self):
        task, base, selected = fixture(reverse=True)
        self.assertTrue(any(has_branch(r, "B", "member", "blue", 1)
                            for r in expand_unary_guards(task, [base], selected)))

    def test_limits_and_preserved_candidates(self):
        task, base, selected = fixture()
        old = original(task, [base], selected)
        new = expand_unary_guards(task, [base], selected, max_branch_candidates=7)
        self.assertEqual(new[:len(old)], old)
        self.assertLessEqual(len(new), len(old) + 7)
        self.assertEqual(len({(r.head, r.body) for r in new}), len(new))
        self.assertTrue(all(len(r.body) <= task.max_body for r in new))
        self.assertTrue(all(len({v for l in (r.head,) + r.body for v in l.variables()})
                            <= task.max_vars for r in new))

    def test_disabling_branches_is_identical(self):
        task, base, selected = fixture()
        self.assertEqual(expand_unary_guards(task, [base], selected, max_branches=0),
                         original(task, [base], selected))
        self.assertEqual(expand_unary_guards(task, [base], selected, max_branch_candidates=0),
                         original(task, [base], selected))

    def test_no_room_no_branch(self):
        task, base, selected = fixture()
        task.max_vars = 2
        self.assertEqual(expand_unary_guards(task, [base], selected), original(task, [base], selected))
        task.max_vars, task.max_body = 5, 2
        self.assertEqual(expand_unary_guards(task, [base], selected), original(task, [base], selected))

    def test_unselected_relation_not_used(self):
        task, base, selected = fixture()
        selected.remove("member")
        self.assertTrue(all(l.predicate != "member"
                            for r in expand_unary_guards(task, [base], selected) for l in r.body))

    def test_fresh_variable_collision(self):
        task, _, selected = fixture()
        base = parse_rule("answer(Branch1,B) :- link(Branch1,B).")
        for r in expand_unary_guards(task, [base], selected):
            for l in r.body:
                if l.predicate == "member":
                    self.assertNotIn(l.args[1], ("Branch1", "B"))

    def test_order_and_input_immutability(self):
        task, base, selected = fixture()
        first = expand_unary_guards(task, [base], selected)
        task.predicates = dict(reversed(list(task.predicates.items())))
        second = expand_unary_guards(task, [base], list(reversed(selected)))
        self.assertEqual(first, second)
        self.assertEqual(rule_to_text(base), "answer(A,B) :- link(A,B).")

    def test_no_examples_or_facts_read(self):
        class Unreadable:
            def __iter__(self):
                raise AssertionError("Candidate generation accessed examples or facts")
        task, base, selected = fixture()
        task.facts = task.examples = Unreadable()
        self.assertTrue(expand_unary_guards(task, [base], selected))

    def test_renamed_schema(self):
        task, base, selected = fixture()
        renames = {name: f"p{i}" for i, name in enumerate(selected)}
        task.predicates = {renames[s.name]: PredicateSpec(renames[s.name], s.arity, s.types)
                           for s in task.predicates.values()}
        base = parse_rule("answer(A,B) :- p0(A,B).")
        candidates = expand_unary_guards(task, [base], list(renames.values()))
        self.assertTrue(any(has_branch(r, "A", "p1", "p2")
                            and has_branch(r, "B", "p1", "p3") for r in candidates))

    def test_native_strategy_hook(self):
        from nshrl.agentic_graph_rag import build_constraint_augmented_rules
        task, base, selected = fixture()
        candidates = build_constraint_augmented_rules(task, [base], selected)
        self.assertTrue(any(has_branch(r, "A", "member", "red") for r in candidates))

    def test_independent_witnesses_and_counterexamples(self):
        task, base, selected = fixture()
        rule = next(r for r in expand_unary_guards(task, [base], selected)
                    if len(r.body) == 5 and has_branch(r, "A", "member", "red")
                    and has_branch(r, "B", "member", "blue"))
        facts = [Literal("link", ("a", "b")), Literal("member", ("a", "g1")),
                 Literal("member", ("b", "g2")), Literal("red", ("g1",)), Literal("blue", ("g2",))]
        ex = Example(Literal("answer", ("a", "b")), True)
        self.assertTrue(covers(rule, facts, ex))
        for index in range(len(facts)):
            changed = facts[:index] + facts[index + 1:]
            self.assertFalse(covers(rule, changed, ex), index)
        reversed_roles = facts[:3] + [Literal("blue", ("g1",)), Literal("red", ("g2",))]
        self.assertFalse(covers(rule, reversed_roles, ex))
        alternate = facts + [Literal("member", ("a", "g3")), Literal("red", ("g3",))]
        self.assertTrue(covers(rule, [f for f in alternate if f != Literal("red", ("g1",))], ex))

    def test_invalid_bounds(self):
        task, base, selected = fixture()
        with self.assertRaises(ValueError):
            expand_unary_guards(task, [base], selected, max_branch_candidates=-1)


if __name__ == "__main__":
    unittest.main()
