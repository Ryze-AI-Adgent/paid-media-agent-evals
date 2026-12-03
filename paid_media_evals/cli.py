"""Command-line entry point for the paid media benchmark."""

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from html import escape
from pathlib import Path

from . import __version__
from .schema import SCHEMA_VERSION, read_json, require
from .scoring import grade, score_percent, validate_answers
from .suite import load_suite

PROMPT_INSTRUCTIONS = (
    "Analyze each fictional task using only its supplied rows and question.",
    "Recommend a next step only. Do not execute changes or query live accounts.",
    "Return one JSON object with schema_version, suite_id, and an answers array.",
    "Each answer has case_id, decision, targets, facts, and an optional rationale string.",
    "Use one key from decision_options and put the relevant target IDs in targets.",
    "Use the requested facts' IDs as keys. Each fact has a JSON scalar value and an "
    "evidence array with the exact IDs of the rows needed to support it.",
    "Use unitless JSON numbers in the units requested. Use null for undefined values.",
    "Return raw JSON without code fences.",
)


def _json_text(document):
    return json.dumps(document, indent=2, allow_nan=False) + "\n"


def _write(text, output):
    if output is None:
        sys.stdout.write(text)
    else:
        output.write_text(text, encoding="utf-8", newline="\n")


def _selection(suite, requested):
    if not requested:
        return list(suite.tasks)
    for case_id in requested:
        require(case_id in suite.tasks, "case selection", f"unknown case {case_id!r}")
    return list(dict.fromkeys(requested))


def _prompt(suite, case_ids):
    return _json_text({
        "schema_version": SCHEMA_VERSION,
        "suite_id": suite.suite_id,
        "instructions": PROMPT_INSTRUCTIONS,
        "tasks": [{"case_id": case_id, **suite.tasks[case_id]} for case_id in case_ids],
    })


def _summary(report):
    summary = report["summary"]
    total = summary["total_cases"]
    return (
        f"{report['suite_id']}: {summary['score_percent']:.2f}/100 | "
        f"{summary['passed_cases']}/{total} cases passed | "
        f"{summary['matched_decisions']}/{total} decisions and targets matched"
    )


def _case_rows(report):
    return [
        [
            case["case_id"], case["category"], f"{case['earned']}/{case['possible']}",
            case["status"], "match" if case["decision_ok"] else "miss",
        ]
        for case in report["cases"]
    ]


def _render_text(report):
    rows = [["Case", "Category", "Checks", "Status", "Decision"]] + _case_rows(report)
    widths = [max(map(len, column)) for column in zip(*rows)]
    lines = ["  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip() for row in rows]
    return "\n".join([_summary(report), "", *lines]) + "\n"


def _inline_json(value):
    return f"<code>{escape(json.dumps(value))}</code>"


def _render_markdown(report):
    lines = [
        "# Paid media agent eval results", "", _summary(report), "",
        "| Case | Category | Checks | Status | Decision and targets |",
        "| --- | --- | ---: | --- | --- |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in _case_rows(report))
    for case in report["cases"]:
        if case["status"] == "pass":
            continue
        lines.extend(["", f"## {case['case_id']}", ""])
        if case["status"] == "missing":
            lines.append("No answer was submitted.")
            continue
        for check in case["checks"]:
            if check["status"] == "pass":
                continue
            expected = _inline_json(check["expected"])
            actual = _inline_json(check["actual"]) if "actual" in check else "missing"
            tolerance = f" (plus or minus {check['tolerance']})" if "tolerance" in check else ""
            lines.append(f"- `{check['id']}` expected {expected}{tolerance}. Received {actual}.")
    return "\n".join(lines) + "\n"


def _threshold(value):
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise argparse.ArgumentTypeError("expected a number from 0 to 100") from error
    if not number.is_finite() or not 0 <= number <= 100:
        raise argparse.ArgumentTypeError("expected a number from 0 to 100")
    return Fraction(number)


def _parser():
    parser = argparse.ArgumentParser(description="Score paid media analysis agents locally.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--suite", type=Path, help="directory with tasks.json and rubrics.json")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("list", help="list case IDs and titles")

    prompt = subcommands.add_parser("prompt", help="export agent-facing tasks")
    prompt.add_argument("case_id", nargs="*", help="case IDs to export (all by default)")
    prompt.add_argument("--output", type=Path, help="write the prompt to a UTF-8 file")

    score = subcommands.add_parser("score", help="score saved agent answers")
    score.add_argument("answers", help="UTF-8 answers JSON file, or - for stdin")
    score.add_argument("--case", action="append", help="score only this case (repeatable)")
    score.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    score.add_argument("--output", type=Path, help="write the report to a UTF-8 file")
    score.add_argument("--fail-under", type=_threshold, help="minimum overall score from 0 to 100")
    score.add_argument("--require-decisions", action="store_true",
                       help="fail if any selected decision or its targets are wrong or missing")
    return parser


class _Stdin:
    def read_text(self, *, encoding):
        return sys.stdin.buffer.read().decode(encoding)

    def __str__(self):
        return "stdin"


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        suite = load_suite(args.suite)
        if args.command == "list":
            for case_id, task in suite.tasks.items():
                print(f"{case_id}  {task['title']}")
            return 0
        if args.command == "prompt":
            _write(_prompt(suite, _selection(suite, args.case_id)), args.output)
            return 0

        source = _Stdin() if args.answers == "-" else Path(args.answers)
        if args.output is not None and isinstance(source, Path):
            require(args.output.resolve() != source.resolve(), "output", "use a different path than the answers file")
        case_ids = _selection(suite, args.case)
        answers = validate_answers(read_json(source), suite)
        report = grade(suite, answers, case_ids)
        render = {"text": _render_text, "json": _json_text, "markdown": _render_markdown}
        _write(render[args.format](report), args.output)

        if args.require_decisions and report["summary"]["matched_decisions"] < len(case_ids):
            return 1
        if args.fail_under is not None and score_percent(report["cases"]) < args.fail_under:
            return 1
        return 0
    except (OSError, ValueError) as error:
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return 2
