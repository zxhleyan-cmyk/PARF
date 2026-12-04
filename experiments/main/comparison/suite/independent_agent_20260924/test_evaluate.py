import unittest
from evaluate import decisions, has_witness, parse_fact, score


class EvaluationTests(unittest.TestCase):
    def test_duplicates(self):
        row = dict(id="a", decision="SUPPORTED", evidence=[])
        with self.assertRaises(ValueError):
            decisions([row, row], {"a": None, "b": None})

    def test_missing(self):
        with self.assertRaises(ValueError):
            decisions([], {"a": None})

    def test_invalid_status(self):
        with self.assertRaises(ValueError):
            decisions([dict(id="a", decision="TRUE", evidence=[])], {"a": None})

    def test_score_abstention(self):
        value = score({"a": True, "b": False}, {"a": "INCONCLUSIVE", "b": "SUPPORTED"})
        self.assertEqual((value["fp"], value["fn"], value["accuracy"]), (1, 1, 0))

    def test_parser(self):
        self.assertEqual(parse_fact("owns(c1,m1)."), ("owns", ("c1", "m1")))
        with self.assertRaises(ValueError):
            parse_fact("not a fact")

    def test_endpoint_and_shared_variable(self):
        facts = {parse_fact(t) for t in ("owns(c1,m1)", "calls(m1,m2)", "owns(c2,m2)")}
        self.assertTrue(has_witness("class_calls_s0", ["c1", "c2"], facts))
        self.assertFalse(has_witness("class_calls_s0", ["c2", "c1"], facts))
        facts.remove(parse_fact("owns(c2,m2)"))
        facts.add(parse_fact("owns(c2,m3)"))
        self.assertFalse(has_witness("class_calls_s0", ["c1", "c2"], facts))

    def test_policy_requires_scope_and_same_edge(self):
        facts = {parse_fact(t) for t in ("apiClass(c1)", "internalUtilityClass(c2)",
                 "edgeFrom(e1,c1)", "edgeTo(e1,c2)", "notExempt(e1)")}
        self.assertTrue(has_witness("policy_exemptions_s0", ["c1", "c2"], facts))
        facts.remove(parse_fact("apiClass(c1)"))
        self.assertFalse(has_witness("policy_exemptions_s0", ["c1", "c2"], facts))


if __name__ == "__main__":
    unittest.main()
