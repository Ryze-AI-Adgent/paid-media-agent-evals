<!-- ryze-readme-header-v7 -->

<p align="center">
  <a href="https://www.get-ryze.ai/?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=ryze-ai-agent-paid-media-agent-evals&amp;utm_content=readme_logo">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/ryze-wordmark-dark.png">
      <img alt="Ryze AI" src="assets/ryze-wordmark-light.png" width="270">
    </picture>
  </a>
</p>

<h1 align="center">Ryze AI - Paid Media Agent Evals</h1>

<p align="center">Score an agent’s saved answers on nine sample paid media cases. The Python CLI reads a JSON submission and checks its decisions, targets, reported values, and citations to source rows.</p>

<p align="center"><a href="#workflow-preview">Workflow preview</a> · <a href="#quick-start">Quick start</a> · <a href="#related-ryze-repositories">Related repositories</a> · <a href="#license">License</a></p>

<p align="center">
  <a href="https://www.get-ryze.ai/?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=ryze-ai-agent-paid-media-agent-evals&amp;utm_content=readme_badge"><img alt="Ryze AI" src="https://img.shields.io/badge/Ryze_AI-FF6B35"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-16a34a"></a>
</p>

## Workflow preview

<p align="center"><img src="assets/features/skill-and-ryze.gif" width="1280" height="640" alt="Ryze AI - Paid Media Agent Evals workflow comparison"></p>

| Capability | Without [Ryze](https://www.get-ryze.ai/) | With [Ryze](https://www.get-ryze.ai/) |
| --- | :---: | :---: |
| Score saved answers against fictional paid-media cases | ✅ | ✅ |
| Check claimed facts and evidence-row references | ✅ | ✅ |
| Run the grader on local JSON from any agent | ✅ | ✅ |
| Fetch a fresh campaign report to use as evidence in a separate live evaluation | ❌ | ✅ |
| Check calculations in an agent answer against current account totals | ❌ | ✅ |
| Detect changes in spend or conversions that make an older evaluation answer stale | ❌ | ✅ |

The CLI evaluates agent responses locally against your evidence without Ryze. [Connect Ryze](https://help.get-ryze.ai/claude/connect) to save time pulling current reports as evidence.

## Quick start

Unpack the repository and run the grader from its root with Python 3.10 or later. It uses the standard library and needs no package installation, API access, or ad account credentials.

```sh
python -B -m paid_media_evals score examples/reference-answers.json
```

```text
paid-media-v1: 100.00/100 | 9/9 cases passed | 9/9 decisions and targets matched
```

Score the mixed submission. Require a score of at least 90 and correct decisions and targets.

```sh
python -B -m paid_media_evals score examples/mixed-answers.json --fail-under 90 --require-decisions
```

It prints `74.44/100 | 4/9 cases passed | 5/9 decisions and targets matched` and exits `1`. The missing case still counts toward the overall score and earns zero. Invalid input makes the grader exit `2`. Both files contain hand-written answers. Compare the [reference report](examples/reference-report.txt) and the [mixed scorecard](examples/mixed-report.md).

## What it tests

| Area | Cases |
| --- | --- |
| Budget pacing | Forecast a monthly overspend, normalize currencies, and assess a daily spike against a weekly cap. |
| Creative performance | Identify fatigue, hold judgment on sparse data, and choose a purchase KPI over clicks. |
| Conversion tracking | Align attribution windows, detect duplicate events, and handle an incomplete reporting day. |

Each case includes a question, source rows, decision options, and an answer key. The grader checks the decision, its targets, the reported values, and citations to source rows. All checks must pass for the case to pass. The overall score is the average across cases. [Input format and scoring](docs/format.md)

## Test your agent

1. List the cases and export one task to give to your agent.

   ```sh
   python -m paid_media_evals list
   python -m paid_media_evals prompt budget-midmonth-pacing --output task.json
   ```

2. Give the agent only `task.json` in a fresh context. Save its raw JSON response as `answers.json`. The prompt contains the input rows and answer instructions.

3. Score the same case.

   ```sh
   python -m paid_media_evals score answers.json --case budget-midmonth-pacing --format markdown
   ```

Run `prompt` with no case IDs to export the full suite. Score the full submission with `score answers.json --format json`. For automation, use `score -` to read JSON from stdin. Add `--fail-under 90 --require-decisions` to turn a score below 90 or any missed decision or target into a failing exit code.

## What the score covers

The grader accepts saved answers from any client that uses the [specified JSON format](docs/format.md). It exports prompts and scores answers offline. Generate answers separately and give the agent only the exported task. Review the agent’s written reasoning, tool use, and live account results separately. Use private holdout cases when comparing agents that may have seen the public answer key.

The same rubric, scoring method, input format, and command apply to budget, creative, and tracking cases. The grader covers all three areas. See [Contributing](CONTRIBUTING.md) to add a case or load a private suite.

## Related [Ryze](https://www.get-ryze.ai/) repositories

- [Ryze AI - Paid Media Reporting Starter for Google, Meta, and LinkedIn Ads](https://github.com/Ryze-AI-Adgent/ryze-ai-agent-paid-media-reporting-starter): Paid media reporting starter by [Ryze AI](https://www.get-ryze.ai/) for weekly Google Ads, Meta Ads, and LinkedIn Ads reports from CSV.
- [Ryze AI - PPC MCP and Claude PPC Skills](https://github.com/Ryze-AI-Adgent/ryze-ai-agent-ppc-mcp): Claude skills to compare PPC budgets and performance across Google Ads, Meta Ads and Microsoft Ads from exports.
- [Ryze AI - Google Analytics MCP and Google Analytics skill pack for Claude](https://github.com/Ryze-AI-Adgent/ryze-ai-agent-google-analytics-mcp): Claude skills to analyze GA4 acquisition, landing pages and key events from exports or authorized hosted reports.

## License

[MIT](LICENSE)

---

<p align="center"><a href="https://www.get-ryze.ai/">Ryze AI</a> · <a href="https://help.get-ryze.ai/">Help Center</a></p>
