# RouteRuleWitness

**Replay logged agent routing against explicit ordered decision rules.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Interpret an intentionally limited rule table: every condition must match a flat scalar context, first rule wins or a default applies. Detect observed route mismatches and never-matched versus shadowed rules from actual traces.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
routerulewitness examples/clean.json
routerulewitness examples/flagged.json --json
```

Or run without installing: `python routerulewitness.py examples/clean.json`.

## Input contract

rules [{id,route,conditions:[{field,op eq/ne/lt/le/gt/ge/exists, value when required}]}]; records [{id,context object,observed_route}]; default_route string. No eval or execution. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from routerulewitness import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
records: 2
mismatches: 0
rules: 1
shadowed_on_trace: 0
exit: 0
```
### Flagged fixture

```text
records: 1
mismatches: 1
rules: 1
shadowed_on_trace: 0
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Replay tests supplied cases only, not global reachability or semantic intent. Missing fields fail comparisons (including ne); exists checks presence. Numeric comparisons exclude booleans.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
