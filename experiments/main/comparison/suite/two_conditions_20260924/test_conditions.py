import ast
import unittest
from analyze import ROOT, SUITE, CELLS, no_rule_tool_record, simple_predictions, read
from run_native import rule_text


class ConditionTests(unittest.TestCase):
    def test_not_applicable_is_not_zero(self):
        for name in ("codeql", "archunit"):
            record=no_rule_tool_record(name)
            self.assertIsNone(record["metrics"])
            self.assertEqual(record["status"],"not_applicable")

    def test_duplicate_predictions_rejected(self):
        row=dict(id="q",decision="SUPPORTED")
        with self.assertRaises(ValueError):simple_predictions([row,row],{"q":True})

    def test_invalid_status_rejected(self):
        with self.assertRaises(ValueError):simple_predictions([dict(id="q",decision="TRUE")],{"q":True})

    def test_given_rules_and_policy_scope(self):
        for cell in CELLS:self.assertTrue(rule_text(cell).endswith("."))
        self.assertIn("apiClass(X)",rule_text("policy_exemptions_s0"))

    def test_agent_mount_contains_no_helpers(self):
        for cell in CELLS:
            run=ROOT / "given/agent" / cell
            frozen=read(run / "input_hashes.json")
            self.assertIn("given_rule.txt",frozen)
            self.assertEqual(len(frozen),7)
            self.assertFalse(any(p.startswith("code/") or p.endswith("task_tools.py") for p in frozen))
            protocol=read(run / "protocol.json")
            self.assertFalse(protocol["parf_tools_available"])
            self.assertEqual(protocol["condition"],"given_target_rule")

    def test_given_parf_uses_no_model(self):
        for cell in CELLS:
            mode=read(ROOT / "given/parf" / cell / "mode.json")
            self.assertEqual(mode["model_calls"],0)
            self.assertTrue(mode["no_discovery"])
            self.assertTrue(mode["source_core_unchanged"])

    def test_evaluator_has_no_parf_import(self):
        tree=ast.parse((ROOT / "analyze.py").read_text())
        modules=[n.module or "" for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        self.assertFalse(any(m.startswith(("nshrl","parf_rebuttal")) for m in modules))


if __name__=="__main__":unittest.main()
