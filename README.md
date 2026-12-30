<div align="center">

<img src="assets/banner.svg" alt="RouteRuleWitness · Move a rule. See who changes route." width="100%">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/RouteRuleWitness/actions/workflows/ci.yml)

</div>

**Replay logged routing decisions and test a new rule order to find records diverted by the first matching rule.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

The logged router sends uncertainty 0.8 to review. Promoting an unconditional fallback hides that rule and sends the same record to `answer`, even though the original replay matches every log entry.

From the checkout with Python 3.11 or later

```bash
python routerulewitness.py examples/priority.json --json
```

[Input](examples/priority.json) → [Full report](examples/priority.report.json) · `REVIEW` · exit `1`.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{
  "records": 2,
  "mismatches": 0,
  "rules": 2,
  "shadowed_on_trace": 0,
  "winner_changes": 1,
  "route_changes": 1,
  "candidate_mismatches": 1
}
```

</details>

<img src="assets/concept.svg" alt="With uncertainty 0.8, record x matches two rules. Moving fallback to the front sends it to answer instead of review." width="100%">

> Compare both orders on the same trace. The unchanged route for y is a useful control, and neither result covers unobserved inputs.

## Which routing decisions would change?

Set `candidate_order` to a permutation of every rule ID. Both passes use the same matches, so only priority changes. Empty conditions always match. With no matches both passes use `default_route`. Each row exposes `candidate_rule`, `candidate_route` and `route_changed`.

The original `mismatches` compares the baseline with logged routes. `candidate_mismatches` compares the proposed order with the same logs. Baseline mismatches or any changed destination trigger review. A different winner with the same destination increments only `winner_changes`. This evidence is limited to the supplied records.

## Why RouteRuleWitness?

- An earlier rule shadows a later one.
- A missing field changes a decision.
- The fallback route is logged incorrectly.

## How it works

Interpret an intentionally limited rule table: every condition must match a flat scalar context, first rule wins or a default applies. Detect observed route mismatches and never-matched versus shadowed rules from actual traces.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python routerulewitness.py examples/clean.json
python -m pip install .
routerulewitness examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
routerulewitness examples/flagged.json
```

<img src="assets/demo.svg" alt="RouteRuleWitness terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from routerulewitness import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][0]["observed_route"] = "answer"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "records": 2,
  "mismatches": 1,
  "rules": 1,
  "shadowed_on_trace": 0
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
routerulewitness examples/clean.json --json > report.json
```

## Input and output

rules [{id,route,conditions:[{field,op eq/ne/lt/le/gt/ge/exists, value when required}]}]; records [{id,context object,observed_route}]; default_route string. No eval or execution.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `default_route` | `answer` | `answer` |
| `rules` | array (1) | array (1) |
| `records` | array (2) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `records` | `2` | `1` |
| `mismatches` | `0` | `1` |
| `rules` | `1` | `1` |
| `shadowed_on_trace` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
routerulewitness [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Replay tests supplied cases only, not global reachability or semantic intent. Missing fields fail comparisons (including ne); exists checks presence. Numeric comparisons exclude booleans.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
