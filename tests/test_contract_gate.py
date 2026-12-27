# Copyright © 2026 Devin B. Royal. All Rights Reserved.
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import contract_gate  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class ContractGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copy(FIXTURES / "good.json", self.tmp / "good.json")
        shutil.copy(FIXTURES / "bad.json", self.tmp / "bad.json")
        self.good = json.loads((FIXTURES / "good.json").read_text(encoding="utf-8"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_gate(self, spec="good.json", *extra):
        return contract_gate.main(
            ["--workspace", str(self.tmp), "--spec-path", spec, *extra]
        )

    def report(self):
        return json.loads((self.tmp / "api-contract-report.json").read_text(encoding="utf-8"))

    def write_spec(self, spec, name="spec.json"):
        (self.tmp / name).write_text(json.dumps(spec), encoding="utf-8")
        return name

    def test_good_spec_scores_100_and_passes(self):
        self.assertEqual(self.run_gate("good.json", "--min-score", "80", "--fail-on-error"), 0)
        report = self.report()
        self.assertEqual(report["score"], 100)
        self.assertEqual(report["result"], "pass")
        self.assertEqual(report["error_count"], 0)
        self.assertEqual(report["warning_count"], 0)

    def test_bad_spec_fails_with_low_score(self):
        self.assertEqual(self.run_gate("bad.json", "--min-score", "80"), 1)
        report = self.report()
        self.assertLess(report["score"], 50)
        self.assertGreater(report["error_count"], 0)

    def test_missing_file_is_fatal_but_reported(self):
        self.assertEqual(self.run_gate("nope.json"), 2)
        self.assertEqual(self.report()["score"], 0)
        self.assertEqual(self.report()["result"], "fail")

    def test_invalid_json_is_fatal(self):
        (self.tmp / "broken.json").write_text("openapi: 3.1.0\n", encoding="utf-8")
        self.assertEqual(self.run_gate("broken.json"), 2)

    def test_threshold_boundary(self):
        spec = copy.deepcopy(self.good)
        del spec["components"]["schemas"]["Problem"]
        for path in spec["paths"].values():
            for operation in path.values():
                for response in operation["responses"].values():
                    response.pop("content", None)
        name = self.write_spec(spec)
        self.assertEqual(self.run_gate(name, "--min-score", "92"), 0)
        self.assertEqual(self.report()["score"], 92)
        self.assertEqual(self.run_gate(name, "--min-score", "93"), 1)

    def test_duplicate_operation_id_is_error(self):
        spec = copy.deepcopy(self.good)
        spec["paths"]["/v1/widgets"]["post"]["operationId"] = "listWidgets"
        name = self.write_spec(spec)
        self.assertEqual(self.run_gate(name, "--min-score", "0", "--fail-on-error"), 1)
        checks = [f["check"] for f in self.report()["findings"] if f["severity"] == "error"]
        self.assertIn("operation-id", checks)

    def test_fail_on_error_can_be_disabled(self):
        spec = copy.deepcopy(self.good)
        spec["paths"]["/v1/widgets"]["post"]["operationId"] = "listWidgets"
        name = self.write_spec(spec)
        self.assertEqual(self.run_gate(name, "--min-score", "0"), 0)

    def test_unsecured_mutating_operation_is_error(self):
        spec = copy.deepcopy(self.good)
        del spec["security"]
        name = self.write_spec(spec)
        self.run_gate(name, "--min-score", "0")
        security_errors = [
            f for f in self.report()["findings"]
            if f["check"] == "security" and f["severity"] == "error"
        ]
        self.assertEqual(len(security_errors), 2)  # POST + DELETE

    def test_missing_responses_is_error(self):
        spec = copy.deepcopy(self.good)
        del spec["paths"]["/v1/widgets"]["get"]["responses"]
        name = self.write_spec(spec)
        self.run_gate(name, "--min-score", "0")
        self.assertTrue(
            any(f["check"] == "responses" and f["severity"] == "error"
                for f in self.report()["findings"])
        )

    def test_idempotency_and_rate_limit_warnings(self):
        spec = copy.deepcopy(self.good)
        del spec["paths"]["/v1/widgets"]["post"]["parameters"]
        del spec["paths"]["/v1/widgets"]["get"]["responses"]["429"]
        del spec["paths"]["/v1/widgets"]["get"]["responses"]["200"]["headers"]
        name = self.write_spec(spec)
        self.run_gate(name, "--min-score", "0")
        checks = {f["check"] for f in self.report()["findings"]}
        self.assertIn("idempotency-key", checks)
        self.assertIn("rate-limit", checks)

    def test_unversioned_and_non_kebab_paths_warn(self):
        spec = copy.deepcopy(self.good)
        spec["paths"]["/WidgetList"] = spec["paths"].pop("/v1/widgets")
        name = self.write_spec(spec)
        self.run_gate(name, "--min-score", "0")
        checks = {f["check"] for f in self.report()["findings"]}
        self.assertIn("versioned-paths", checks)
        self.assertIn("kebab-case-paths", checks)

    def test_score_is_deterministic(self):
        self.run_gate("bad.json", "--min-score", "0")
        first = self.report()
        self.run_gate("bad.json", "--min-score", "0")
        self.assertEqual(first, self.report())

    def test_github_outputs_written(self):
        output = self.tmp / "github-output.txt"
        summary = self.tmp / "github-summary.md"
        os.environ["GITHUB_OUTPUT"] = str(output)
        os.environ["GITHUB_STEP_SUMMARY"] = str(summary)
        try:
            self.assertEqual(self.run_gate("good.json"), 0)
        finally:
            del os.environ["GITHUB_OUTPUT"], os.environ["GITHUB_STEP_SUMMARY"]
        text = output.read_text(encoding="utf-8")
        self.assertIn("result=pass", text)
        self.assertIn("score=100", text)
        self.assertIn("API Contract Gate", summary.read_text(encoding="utf-8"))

    def test_invalid_min_score_rejected(self):
        self.assertEqual(self.run_gate("good.json", "--min-score", "101"), 2)

    def test_action_yml_structure(self):
        action = (Path(__file__).resolve().parents[1] / "action.yml").read_text(encoding="utf-8")
        for needle in ("name: JAVA1KIND API Contract Gate", "using: composite",
                       "icon: git-pull-request", "color: yellow", "src/contract_gate.py"):
            self.assertIn(needle, action)


if __name__ == "__main__":
    unittest.main()

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
