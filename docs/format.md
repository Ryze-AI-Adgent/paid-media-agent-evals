# Input format and scoring

## Agent answers

Run `python -m paid_media_evals prompt CASE_ID` for the agent-facing JSON. Include the prompt's `schema_version` and `suite_id` in the reply. This partial answer shows the format.

```json
{
  "schema_version": 1,
  "suite_id": "paid-media-v1",
  "answers": [
    {
      "case_id": "budget-midmonth-pacing",
      "decision": "recommend_cap",
      "targets": ["search-prospecting"],
      "facts": {
        "spend_to_date_usd": {
          "value": 6000,
          "evidence": ["apr-01-10", "apr-11-20"]
        }
      },
      "rationale": "Recommend a lower average daily spend for the rest of April."
    }
  ]
}
```

- Each `case_id` appears at most once. Leave unknown facts out or submit `null` when the metric is mathematically undefined.
- Values are JSON numbers, strings, booleans, or `null`. Submit percentages on the scale requested by the task, such as `1.2` for 1.2%.
- Cite the row IDs needed for each fact. For a derived metric, cite the input rows used in its calculation. The order of IDs can vary.
- `rationale` is optional and available in the original submission for human review.

Use the same JSON structure for a custom script, a local model, or a chat assistant. For a batch run, export one prompt per case, combine the replies into one `answers` array, and score them together. Keep the prompt, settings, and raw answers with your scorecard when comparing runs.

## How scores work

| Check | Points | Match rule |
| --- | ---: | --- |
| Decision | 1 | Exact decision ID. |
| Targets | 1 | Exact set of target IDs. |
| Fact value | 1 per fact | Exact JSON type and value for strings, booleans, and null. Numeric values use the rubric's inclusive absolute tolerance, with zero as the default. |
| Evidence | 1 per fact | Exact set of supporting row IDs. This point is independent of the value. |

Every selected case counts equally. A missing case earns zero. A missing fact earns neither the value point nor the evidence point. The grader rejects invalid JSON, duplicate keys or case IDs, unknown case or fact IDs, and wrong field types. A decision, target, or citation with a well-formed but incorrect ID loses its check.

Text reports show the results table. Markdown also lists failed checks. JSON includes every check, its expected and submitted values, and whether it passed, failed, or was missing. All selected cases count toward the score and coverage, including cases missing from the answer file.

| Exit code | Meaning |
| --- | --- |
| 0 | Report written and any requested gates passed. |
| 1 | Report written and a requested gate failed. |
| 2 | Invalid input, arguments, or file access. |

`--fail-under` compares the unrounded average with an inclusive minimum. `--require-decisions` requires both the decision and the target set to match in every selected case.

## Private suites

Put `tasks.json` and `rubrics.json` in a private directory. Use the same structure as the bundled suite and assign your own `suite_id`. Keep the files on the grading side and share only the generated prompt with the agent.

```sh
python -m paid_media_evals --suite private-suite prompt --output private-task.json
python -m paid_media_evals --suite private-suite score answers.json --format json
```

- Both files contain `schema_version: 1` and the same `suite_id`. IDs begin with a lowercase ASCII letter and use lowercase letters, digits, hyphens, and underscores.
- In `tasks.json`, `tasks` maps case IDs to a `category`, `title`, `question`, `decision_options`, `targets`, `fact_specs`, and `rows`. The three option and spec objects map IDs to descriptions. Supply at least two decision options. Each row has an `id`, a `source`, and a `data` object.
- In `rubrics.json`, `rubrics` maps the same IDs to `decision`, `targets`, and `facts`. Targets can be empty if the decision has no target. Each expected fact has a `value`, one or more `evidence` row IDs, and an optional nonnegative `tolerance` for numeric values.
