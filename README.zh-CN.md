<div align="center">

<img src="assets/banner.zh-CN.svg" alt="RouteRuleWitness · 调换规则，谁会改道？" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/RouteRuleWitness/actions/workflows/ci.yml)

</div>

**回放路由日志，试排新的规则顺序，定位因首条匹配规则变化而改道的记录。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

历史路由将不确定度 0.8 的请求交给复核。把无条件兜底规则提前后，同一记录会直接走 `answer`，尽管原顺序能复现全部日志。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python routerulewitness.py examples/priority.json --json
```

[输入](examples/priority.json) → [完整报告](examples/priority.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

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

<img src="assets/concept.zh-CN.svg" alt="记录 x 的不确定性为 0.8，同时匹配两条规则。把 fallback 提到最前会将它从 review 改送至 answer。" width="100%">

> 用同一段日志比较两种顺序。y 的路由保持不变，可作为对照。结果只适用于日志中出现的输入。

## 哪些路由决策会改变？

将 `candidate_order` 设为全部规则 ID 的一个排列。两次回放复用同一组命中结果，只改变优先级。空条件恒命中，无规则命中时两次都走 `default_route`。每条记录增加 `candidate_rule`、`candidate_route` 和 `route_changed`。

原有 `mismatches` 对比基线与日志，`candidate_mismatches` 对比新顺序与相同日志。基线与日志不符或目的地发生变化都会触发复核。若只更换了获胜规则，目的地未变，则仅增加 `winner_changes`。结论只适用于所给记录。

## 为什么用 RouteRuleWitness

- 前面的规则遮挡后续规则。
- 字段缺失改变决策。
- 实际回退路径记录有误。

## 工作原理

按顺序匹配扁平上下文，只有全部条件均满足的规则才算命中。首条命中规则决定路由，否则走默认路由。把回放结果与实际记录对照，区分从未命中的规则和命中却被更早规则遮挡的规则。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python routerulewitness.py examples/clean.json
python -m pip install .
routerulewitness examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
routerulewitness examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="RouteRuleWitness 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "records": 2,
  "mismatches": 1,
  "rules": 1,
  "shadowed_on_trace": 0
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
routerulewitness examples/clean.json --json > report.json
```

## 输入与输出

`rules` 的每项包含 `id`、`route` 和 `conditions`。条件使用 `field` 和 `op`，操作符可选 `eq`、`ne`、`lt`、`le`、`gt`、`ge` 或 `exists`。除 `exists` 外还需 `value`。`records` 的每项包含 `id`、`context` 和 `observed_route`，`default_route` 指定默认目的地。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `default_route` | `answer` | `answer` |
| `rules` | 数组 (1) | 数组 (1) |
| `records` | 数组 (2) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `records` | `2` | `1` |
| `mismatches` | `0` | `1` |
| `rules` | `1` | `1` |
| `shadowed_on_trace` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
routerulewitness [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

只回放提供的记录，不执行表达式，也无法推断全局可达性。字段缺失时所有比较都失败，`ne` 也不例外。`exists` 只检查字段是否存在。大小比较不接受布尔值。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
