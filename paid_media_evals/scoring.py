"""Grade submitted decisions, targets, fact values, and source rows."""

from decimal import Decimal
from fractions import Fraction

from .schema import (
    SCHEMA_VERSION,
    check_version,
    fields,
    id_list,
    is_id,
    is_number,
    is_scalar,
    require,
)

MISSING = object()


def validate_answers(document, suite):
    fields(document, "answers file", ("schema_version", "suite_id", "answers"))
    check_version(document["schema_version"], "answers file")
    require(document["suite_id"] == suite.suite_id, "answers file",
            f"expected suite_id {suite.suite_id!r}")
    answers = document["answers"]
    require(isinstance(answers, list), "answers file", "answers must be an array")
    by_case = {}
    for index, answer in enumerate(answers):
        where = f"answer {index + 1}"
        fields(answer, where, ("case_id", "decision", "targets", "facts"), ("rationale",))
        case_id = answer["case_id"]
        require(is_id(case_id) and case_id in suite.tasks, where, f"unknown case {case_id!r}")
        require(case_id not in by_case, where, f"duplicate case {case_id!r}")
        where = f"answer {case_id}"
        require(is_id(answer["decision"]), where, "decision must be an ID")
        id_list(answer["targets"], f"{where}.targets")
        require("rationale" not in answer or isinstance(answer["rationale"], str), where,
                "rationale must be text")
        fields(answer["facts"], f"{where}.facts", (), suite.tasks[case_id]["fact_specs"])
        for key, fact in answer["facts"].items():
            location = f"{where}.{key}"
            fields(fact, location, ("value", "evidence"))
            require(is_scalar(fact["value"]), location, "value must be a JSON scalar")
            id_list(fact["evidence"], f"{location}.evidence")
        by_case[case_id] = answer
    return by_case


def _number(value):
    return Fraction(Decimal(str(value)))


def _matches(expected, actual, tolerance):
    if is_number(expected):
        return is_number(actual) and abs(_number(expected) - _number(actual)) <= _number(tolerance)
    return type(expected) is type(actual) and expected == actual


def _check(key, expected, actual, tolerance=0):
    result = {"id": key, "expected": expected}
    if isinstance(expected, list):
        result["expected"] = sorted(expected)
        if actual is not MISSING:
            actual = sorted(actual)
    if tolerance:
        result["tolerance"] = tolerance
    if actual is MISSING:
        result["status"] = "missing"
        return result
    matches = (
        result["expected"] == actual if isinstance(expected, list)
        else _matches(expected, actual, tolerance)
    )
    result.update(actual=actual, status="pass" if matches else "fail")
    return result


def _grade_case(case_id, task, rubric, answer):
    inputs = {} if answer is None else answer
    checks = [
        _check("decision", rubric["decision"], inputs.get("decision", MISSING)),
        _check("targets", rubric["targets"], inputs.get("targets", MISSING)),
    ]
    for key, expected in rubric["facts"].items():
        fact = inputs.get("facts", {}).get(key, {})
        checks.append(_check(f"{key}.value", expected["value"], fact.get("value", MISSING),
                             expected.get("tolerance", 0)))
        checks.append(_check(f"{key}.evidence", expected["evidence"], fact.get("evidence", MISSING)))
    decision_ok = all(check["status"] == "pass" for check in checks[:2])
    earned = sum(check["status"] == "pass" for check in checks)
    status = "missing" if answer is None else ("pass" if earned == len(checks) else "fail")
    return {
        "case_id": case_id, "category": task["category"], "status": status,
        "earned": earned, "possible": len(checks), "decision_ok": decision_ok, "checks": checks,
    }


def score_percent(cases):
    return 100 * sum(Fraction(case["earned"], case["possible"]) for case in cases) / len(cases)


def grade(suite, answers, case_ids):
    cases = [
        _grade_case(case_id, suite.tasks[case_id], suite.rubrics[case_id], answers.get(case_id))
        for case_id in case_ids
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "suite_id": suite.suite_id,
        "summary": {
            "score_percent": round(float(score_percent(cases)), 2),
            "passed_cases": sum(case["status"] == "pass" for case in cases),
            "matched_decisions": sum(case["decision_ok"] for case in cases),
            "total_cases": len(cases),
        },
        "cases": cases,
    }
