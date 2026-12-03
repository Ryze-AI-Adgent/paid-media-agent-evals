"""Load the public tasks and the separate answer key."""

from dataclasses import dataclass
from importlib.resources import files

from .schema import (
    check_version,
    fields,
    id_list,
    is_id,
    is_number,
    is_scalar,
    label_map,
    nonempty_text,
    read_json,
    require,
)


@dataclass(frozen=True)
class Suite:
    suite_id: str
    tasks: dict
    rubrics: dict


def _load_rows(rows, where):
    require(isinstance(rows, list) and rows, where, "expected a nonempty array")
    row_ids = []
    for row in rows:
        fields(row, where, ("id", "source", "data"))
        row_ids.append(row["id"])
        require(nonempty_text(row["source"]), where, "row source must be text")
        require(isinstance(row["data"], dict) and row["data"], where, "row data must be an object")
    id_list(row_ids, where)
    return set(row_ids)


def _validate_task(case_id, task):
    where = f"task {case_id}"
    fields(
        task, where,
        ("category", "title", "question", "decision_options", "targets", "fact_specs", "rows"),
    )
    require(is_id(task["category"]), where, "category must be an ID")
    for key in ("title", "question"):
        require(nonempty_text(task[key]), where, f"{key} must be text")
    for key in ("decision_options", "targets", "fact_specs"):
        label_map(task[key], f"{where}.{key}")
    require(len(task["decision_options"]) >= 2, where, "need at least two decision options")
    return _load_rows(task["rows"], f"{where}.rows")


def _validate_rubric(case_id, task, rubric, row_ids):
    where = f"rubric {case_id}"
    fields(rubric, where, ("decision", "targets", "facts"))
    require(is_id(rubric["decision"]) and rubric["decision"] in task["decision_options"],
            where, "expected decision is outside decision_options")
    id_list(rubric["targets"], f"{where}.targets")
    require(set(rubric["targets"]) <= task["targets"].keys(), where, "unknown expected target")
    fields(rubric["facts"], f"{where}.facts", task["fact_specs"])
    for key, fact in rubric["facts"].items():
        location = f"{where}.{key}"
        fields(fact, location, ("value", "evidence"), ("tolerance",))
        require(is_scalar(fact["value"]), location, "value must be a JSON scalar")
        id_list(fact["evidence"], f"{location}.evidence")
        require(fact["evidence"] and set(fact["evidence"]) <= row_ids, location,
                "expected evidence must cite input rows")
        if "tolerance" in fact:
            tolerance = fact["tolerance"]
            require(is_number(fact["value"]) and is_number(tolerance) and tolerance >= 0,
                    location, "tolerance must be a nonnegative number on a numeric fact")


def load_suite(directory=None):
    directory = files("paid_media_evals").joinpath("data") if directory is None else directory
    task_doc = read_json(directory.joinpath("tasks.json"))
    rubric_doc = read_json(directory.joinpath("rubrics.json"))
    for name, doc, key in (("tasks.json", task_doc, "tasks"), ("rubrics.json", rubric_doc, "rubrics")):
        fields(doc, name, ("schema_version", "suite_id", key))
        check_version(doc["schema_version"], name)
        require(is_id(doc["suite_id"]), name, "suite_id must be an ID")
        require(isinstance(doc[key], dict) and doc[key], name, f"{key} must be a nonempty object")

    suite_id, tasks = task_doc["suite_id"], task_doc["tasks"]
    rubrics = rubric_doc["rubrics"]
    require(rubric_doc["suite_id"] == suite_id, "suite", "suite_id differs between inputs and rubrics")
    require(tasks.keys() == rubrics.keys(), "suite", "task and rubric case IDs differ")
    for case_id, task in tasks.items():
        require(is_id(case_id), "suite", f"invalid case ID {case_id!r}")
        row_ids = _validate_task(case_id, task)
        _validate_rubric(case_id, task, rubrics[case_id], row_ids)
    return Suite(suite_id, tasks, rubrics)
