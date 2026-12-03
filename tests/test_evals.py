import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from paid_media_evals.scoring import grade, score_percent, validate_answers
from paid_media_evals.suite import Suite, load_suite

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
REFERENCE = EXAMPLES / "reference-answers.json"
MIXED = EXAMPLES / "mixed-answers.json"


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = load_suite()
        cls.reference = json.loads(REFERENCE.read_text(encoding="utf-8"))

    def grade_document(self, document, suite=None):
        suite = self.suite if suite is None else suite
        return grade(suite, validate_answers(document, suite), suite.tasks)

    def test_reference_covers_all_categories_and_checks(self):
        result = self.grade_document(self.reference)
        self.assertEqual({case["category"] for case in result["cases"]}, {"budget", "creative", "tracking"})
        self.assertEqual(result["summary"], {
            "score_percent": 100.0,
            "passed_cases": 9,
            "matched_decisions": 9,
            "total_cases": 9,
        })

    def test_mixed_submission_includes_a_missing_case(self):
        result = self.grade_document(json.loads(MIXED.read_text(encoding="utf-8")))
        self.assertEqual(result["summary"], {
            "score_percent": 74.44,
            "passed_cases": 4,
            "matched_decisions": 5,
            "total_cases": 9,
        })
        missing = result["cases"][-1]
        self.assertEqual(missing["status"], "missing")
        self.assertTrue(all(check["status"] == "missing" for check in missing["checks"]))

    def test_numeric_tolerance_is_inclusive_and_evidence_order_is_irrelevant(self):
        answer = copy.deepcopy(self.reference)
        fatigue = answer["answers"][3]["facts"]
        fatigue["recent_link_ctr_pct"]["value"] = 1.21
        fatigue["relative_ctr_drop_pct"]["evidence"].reverse()
        self.assertEqual(self.grade_document(answer)["cases"][3]["status"], "pass")
        fatigue["recent_link_ctr_pct"]["value"] = 1.211
        self.assertEqual(self.grade_document(answer)["cases"][3]["earned"], 9)

    def test_incorrect_type_and_extraneous_evidence_lose_separate_points(self):
        answer = copy.deepcopy(self.reference)
        facts = answer["answers"][1]["facts"]
        facts["cap_breached"]["value"] = 0
        facts["portfolio_spend_usd"]["value"] = "7124"
        facts["headroom_usd"]["evidence"].append("invented-row")
        checks = self.grade_document(answer)["cases"][1]["checks"]
        self.assertEqual({check["id"] for check in checks if check["status"] != "pass"}, {
            "cap_breached.value", "portfolio_spend_usd.value", "headroom_usd.evidence",
        })

    def test_omitted_fact_differs_from_null_denominator(self):
        answer = copy.deepcopy(self.reference)
        fact = answer["answers"][4]["facts"].pop("cpa_usd")
        self.assertIsNone(fact["value"])
        checks = self.grade_document(answer)["cases"][4]["checks"]
        cpa_checks = [check for check in checks if check["id"].startswith("cpa_usd.")]
        self.assertEqual([check["status"] for check in cpa_checks], ["missing", "missing"])
        self.assertNotIn("actual", cpa_checks[0])

    def test_duplicate_evidence_and_unknown_fact_are_invalid(self):
        answer = copy.deepcopy(self.reference)
        facts = answer["answers"][0]["facts"]
        facts["spend_to_date_usd"]["evidence"].append("apr-01-10")
        with self.assertRaisesRegex(ValueError, "duplicate IDs"):
            self.grade_document(answer)
        facts["spend_to_date_usd"]["evidence"].pop()
        facts["spend_to_date"] = facts["spend_to_date_usd"]
        with self.assertRaisesRegex(ValueError, "unknown fields"):
            self.grade_document(answer)

    def test_duplicate_cases_and_suite_mismatch_are_invalid(self):
        answer = copy.deepcopy(self.reference)
        answer["answers"].append(answer["answers"][0])
        with self.assertRaisesRegex(ValueError, "duplicate case"):
            self.grade_document(answer)
        answer["suite_id"] = "another-suite"
        with self.assertRaisesRegex(ValueError, "expected suite_id"):
            self.grade_document(answer)

    def test_cases_have_equal_weight_with_unequal_rubrics(self):
        first, second = list(self.suite.tasks)[:2]
        tasks = {case_id: copy.deepcopy(self.suite.tasks[case_id]) for case_id in (first, second)}
        rubrics = {case_id: copy.deepcopy(self.suite.rubrics[case_id]) for case_id in tasks}
        for key in list(tasks[second]["fact_specs"])[1:]:
            del tasks[second]["fact_specs"][key]
            del rubrics[second]["facts"][key]
        suite = Suite(self.suite.suite_id, tasks, rubrics)
        answer = {**self.reference, "answers": self.reference["answers"][:1]}
        result = self.grade_document(answer, suite)
        self.assertEqual([case["possible"] for case in result["cases"]], [10, 4])
        self.assertEqual(score_percent(result["cases"]), 50)

    def test_expected_values_tie_back_to_input_rows(self):
        def case(case_id):
            rows = {row["id"]: row["data"] for row in self.suite.tasks[case_id]["rows"]}
            facts = {key: fact["value"] for key, fact in self.suite.rubrics[case_id]["facts"].items()}
            return rows, facts

        rows, facts = case("budget-midmonth-pacing")
        spend = rows["apr-01-10"]["spend_usd"] + rows["apr-11-20"]["spend_usd"]
        cap = rows["apr-cap"]
        self.assertEqual(facts["projected_spend_usd"], spend * cap["calendar_days"] / cap["completed_days"])
        self.assertEqual(facts["max_remaining_daily_spend_usd"],
                         (cap["cap_usd"] - spend) / (cap["calendar_days"] - cap["completed_days"]))

        rows, facts = case("creative-fatigue")
        prior, recent = rows["story-prior"], rows["story-recent"]
        prior_ctr = prior["link_clicks"] / prior["impressions"]
        recent_ctr = recent["link_clicks"] / recent["impressions"]
        self.assertAlmostEqual(facts["relative_ctr_drop_pct"], (1 - recent_ctr / prior_ctr) * 100)

        rows, facts = case("tracking-duplicate-purchases")
        events = rows["browser-purchases"]["purchases"] + rows["server-purchases"]["purchases"]
        orders = set(rows["store-orders"]["paid_order_ids"])
        self.assertEqual({event["order_id"] for event in events}, orders)
        self.assertEqual(facts["extra_purchase_events"], len(events) - len(orders))


class CLITests(unittest.TestCase):
    def run_cli(self, *args, input_text=None):
        return subprocess.run(
            [sys.executable, "-m", "paid_media_evals", *map(str, args)],
            cwd=ROOT, input=input_text, capture_output=True, text=True, encoding="utf-8",
            check=False,
        )

    def test_prompt_exports_only_agent_facing_data(self):
        chosen = "budget-midmonth-pacing"
        result = self.run_cli("prompt", chosen)
        self.assertEqual(result.returncode, 0, result.stderr)
        prompt = json.loads(result.stdout)
        self.assertEqual(prompt["suite_id"], "paid-media-v1")
        self.assertEqual([task["case_id"] for task in prompt["tasks"]], [chosen])
        self.assertEqual(set(prompt["tasks"][0]), {
            "case_id", "category", "title", "question", "decision_options", "targets", "fact_specs", "rows",
        })
        self.assertNotIn("max_remaining_daily_spend_usd", json.dumps(prompt["tasks"][0]["rows"]))
        self.assertEqual(len(json.loads(self.run_cli("prompt").stdout)["tasks"]), 9)

    def test_reports_match_the_checked_in_examples(self):
        examples = (
            (REFERENCE, "text", "reference-report.txt"),
            (MIXED, "markdown", "mixed-report.md"),
            (MIXED, "json", "mixed-report.json"),
        )
        for answers, output_format, report in examples:
            with self.subTest(output_format=output_format):
                result = self.run_cli("score", answers, "--format", output_format)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, (EXAMPLES / report).read_text(encoding="utf-8"))

    def test_gate_compares_unrounded_score_and_can_check_decisions(self):
        self.assertEqual(self.run_cli("score", MIXED, "--fail-under", "74.44").returncode, 0)
        self.assertEqual(self.run_cli("score", MIXED, "--fail-under", "74.4445").returncode, 1)
        failed = self.run_cli("score", MIXED, "--require-decisions")
        self.assertEqual(failed.returncode, 1)
        self.assertIn("5/9 decisions and targets matched", failed.stdout)
        self.assertEqual(self.run_cli("score", REFERENCE, "--fail-under", "100", "--require-decisions").returncode, 0)

    def test_case_filter_and_streamed_input(self):
        result = self.run_cli(
            "score", "-", "--case", "creative-fatigue", "--format", "json",
            input_text=REFERENCE.read_text(encoding="utf-8"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"]["total_cases"], 1)
        self.assertEqual(report["cases"][0]["case_id"], "creative-fatigue")
        self.assertEqual(self.run_cli("prompt", "unknown").returncode, 2)

    def test_invalid_json_and_nonfinite_numbers_stop_with_input_error(self):
        for payload, reason in [
            ("{", "Expecting"),
            ('{"answers":[],"answers":[]}', "duplicate JSON key"),
            ('{"answers":[NaN]}', "invalid JSON constant"),
            ('{"answers":[1e999]}', "non-finite JSON number"),
        ]:
            with self.subTest(payload=payload):
                result = self.run_cli("score", "-", input_text=payload)
                self.assertEqual(result.returncode, 2)
                self.assertIn(reason, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_custom_suite_and_file_output(self):
        case_id = "budget-midmonth-pacing"
        suite = load_suite()
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            for name, entries in (("tasks", suite.tasks), ("rubrics", suite.rubrics)):
                (directory / f"{name}.json").write_text(json.dumps({
                    "schema_version": 1, "suite_id": "private-suite", name: {case_id: entries[case_id]},
                }), encoding="utf-8")
            output = directory / "task.json"
            result = self.run_cli("--suite", directory, "prompt", "--output", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["suite_id"], "private-suite")
            answer = json.loads(REFERENCE.read_text(encoding="utf-8"))
            answer["suite_id"] = "private-suite"
            answer["answers"] = [answer["answers"][0]]
            result = self.run_cli("--suite", directory, "score", "-", "--require-decisions",
                                  input_text=json.dumps(answer))
            self.assertEqual(result.returncode, 0, result.stderr)
            answer["answers"][0]["targets"] = ["search-brand"]
            result = self.run_cli("--suite", directory, "score", "-", "--require-decisions",
                                  input_text=json.dumps(answer))
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("90.00/100", result.stdout)
            rubric_path = directory / "rubrics.json"
            broken = json.loads(rubric_path.read_text(encoding="utf-8"))
            broken["rubrics"][case_id]["facts"]["spend_to_date_usd"]["evidence"] = ["unknown-row"]
            rubric_path.write_text(json.dumps(broken), encoding="utf-8")
            result = self.run_cli("--suite", directory, "list")
            self.assertEqual(result.returncode, 2)
            self.assertIn("expected evidence must cite input rows", result.stderr)

    def test_refuses_to_overwrite_answer_file(self):
        result = self.run_cli("score", REFERENCE, "--output", REFERENCE)
        self.assertEqual(result.returncode, 2)
        self.assertIn("use a different path", result.stderr)
