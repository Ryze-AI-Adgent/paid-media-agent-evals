# Contributing

For a scoring bug, include the case ID, the command, and a minimal fictional answer that reproduces the problem.

## Add a case

1. Add fictional input rows and a clear decision to [tasks.json](paid_media_evals/data/tasks.json). State the unit, sign, denominator, date window, and decision rule where they matter.
2. Add the expected decision, targets, fact values, and minimum supporting row IDs to [rubrics.json](paid_media_evals/data/rubrics.json). See the [suite format](docs/format.md).
3. Independently work through the case and add its answer to [reference-answers.json](examples/reference-answers.json). Cover a plausible mistake or omission in [mixed-answers.json](examples/mixed-answers.json).
4. Use a new suite ID when you change the scoring rules or case content so readers can compare results from the same version. Update the example submissions and tests when the suite changes.

Use synthetic data and account labels. Keep the runner usable with the standard library.

## Verify

```sh
python -m unittest discover -s tests -v
```

Regenerate the checked-in reports after a change to the suite, examples, or rendering.

```sh
python -m paid_media_evals score examples/reference-answers.json --output examples/reference-report.txt --fail-under 100 --require-decisions
python -m paid_media_evals score examples/mixed-answers.json --format markdown --output examples/mixed-report.md
python -m paid_media_evals score examples/mixed-answers.json --format json --output examples/mixed-report.json
```
