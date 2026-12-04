import json
from pathlib import Path
import tempfile
import unittest

from analyze import ROOT, DISCOVERY, CELLS, parse_final, rows_to_decisions
from prepare_exemptions import normalized, translate
from parf_rebuttal.checks import metrics


class ScoringTests(unittest.TestCase):
    def test_missing_output_not_abstention(self):
        with self.assertRaises(ValueError):
            metrics({"q": False}, {})

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            rows_to_decisions([{"id": "q", "decision": "SUPPORTED"}] * 2)

    def test_positive_abstention_is_miss(self):
        result = metrics({"q": True}, {"q": "INCONCLUSIVE"})
        self.assertEqual(result["fn"], 1)
        self.assertEqual(result["accuracy"], 0)

    def test_invalid_decision_rejected(self):
        with self.assertRaises(ValueError):
            metrics({"q": False}, {"q": "ERROR"})

    def test_output_cannot_escape_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / "final.txt").write_text('{"predictions_file":"../secret.json"}')
            with self.assertRaises(ValueError):
                parse_final(work)

    def test_array_signature_translation(self):
        self.assertEqual(normalized("m([Ljava.lang.Object;, int)"), "m(java.lang.Object[],int)")

    def test_exemption_rejects_unknown_syntax(self):
        with self.assertRaises(ValueError):
            translate(["Unknown policy record"])


class CompletedPilotTests(unittest.TestCase):
    def test_real_smoke_file_and_command(self):
        run = ROOT / "runs/smoke_tools_fixed"
        self.assertEqual(json.loads((run / "work/smoke.json").read_text()), {"ok": True})
        self.assertEqual(json.loads((run / "status.json").read_text())["tool_calls"], 1)

    def test_no_private_task_inputs_mounted(self):
        for name in CELLS:
            run = ROOT / "runs" / name
            names = json.loads((run / "input_hashes.json").read_text())
            self.assertFalse(any(Path(n).name in ("labels.json", "reference.json", "auth.json") for n in names))
            self.assertFalse((run / "work/private").exists())

    def test_splits_are_source_disjoint(self):
        for name in CELLS:
            public = DISCOVERY / "data/v1/cells" / name / "public"
            train = json.loads((public / "train.json").read_text())
            test = json.loads((public / "queries.json").read_text())
            self.assertFalse({r["args"][0] for r in train} & {r["args"][0] for r in test})

    def test_three_complete_valid_agent_outputs(self):
        for name in CELLS:
            labels = json.loads((DISCOVERY / "data/v1/cells" / name / "private/labels.json").read_text())
            rows = parse_final(ROOT / "runs" / name / "work")
            metrics(labels, rows_to_decisions(rows))

    def test_codeql_builds_unchanged_source(self):
        for variant in ("base", "mutated"):
            v = json.loads((ROOT / "codeql" / variant / "manifest.json").read_text())
            self.assertTrue(v["source_unchanged"])
            self.assertEqual(v["build"]["returncode"], 0)
            self.assertFalse(v["labels_loaded"])

    def test_all_policy_exemptions_parsed(self):
        v = json.loads((ROOT / "codeql/exemptions/translation.json").read_text())
        self.assertEqual(len(v["rows"]), 13)
        self.assertFalse(v["labels_loaded"])


if __name__ == "__main__":
    unittest.main()
