"""Replay logged agent routing against explicit ordered decision rules."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "RouteRuleWitness"
TAGLINE = "Replay logged agent routing against explicit ordered decision rules."


def _priority(order, rule_ids):
    if (
        not isinstance(order, list)
        or any(not isinstance(key, str) for key in order)
        or len(order) != len(rule_ids)
        or set(order) != rule_ids
    ):
        raise ValueError("candidate_order must be a permutation of all rule IDs")
    return {key: i for i, key in enumerate(order)}


def analyze(data, base_dir):
    rules = []
    ids = set()
    default = data["default_route"]
    if not isinstance(default, str) or not default:
        raise ValueError("invalid default")

    def scalar(v):
        return v is None or type(v) in (str, bool, int, float)

    def eq(a, b):
        return type(a) is type(b) and a == b

    def matches(c, ctx):
        k = c["field"]
        op = c["op"]
        if op == "exists":
            return k in ctx
        if k not in ctx:
            return False
        a = ctx[k]
        b = c["value"]
        if op == "eq":
            return eq(a, b)
        if op == "ne":
            return not eq(a, b)
        if (
            isinstance(a, bool)
            or isinstance(b, bool)
            or not isinstance(a, (int, float))
            or not isinstance(b, (int, float))
        ):
            return False
        return {"lt": a < b, "le": a <= b, "gt": a > b, "ge": a >= b}[op]

    for r in rows(data, "rules"):
        k = r["id"]
        route = r["route"]
        conds = rows(r, "conditions")
        if not isinstance(k, str) or not k or k in ids or not isinstance(route, str) or not route:
            raise ValueError("invalid rule")
        for c in conds:
            if (
                not isinstance(c["field"], str)
                or not c["field"]
                or c["op"] not in ("eq", "ne", "lt", "le", "gt", "ge", "exists")
                or (c["op"] != "exists" and not scalar(c["value"]))
            ):
                raise ValueError("invalid condition")
        ids.add(k)
        rules.append((k, route, conds))
    priority = _priority(data["candidate_order"], ids) if "candidate_order" in data else None
    changed = 0
    different_winner = 0
    candidate_bad = 0
    reached = {k: 0 for k, _, _ in rules}
    matched = reached.copy()
    out = []
    seen = set()
    bad = 0
    for e in rows(data, "records"):
        k = e["id"]
        ctx = e["context"]
        obs = e["observed_route"]
        if (
            not isinstance(k, str)
            or not k
            or k in seen
            or not isinstance(ctx, dict)
            or any(not scalar(v) for v in ctx.values())
            or not isinstance(obs, str)
        ):
            raise ValueError("invalid record")
        seen.add(k)
        hits = [(rid, route) for rid, route, cs in rules if all(matches(c, ctx) for c in cs)]
        for rid, _ in hits:
            matched[rid] += 1
        rid, route = hits[0] if hits else (None, default)
        if rid is not None:
            reached[rid] += 1
        bad += route != obs
        out.append(
            {
                "id": k,
                "expected_route": route,
                "observed_route": obs,
                "winning_rule": rid,
                "matched_rules": [i for i, _ in hits],
                "pass": route == obs,
            }
        )
        if priority is not None:
            winner, candidate = min(
                hits, key=lambda item: priority[item[0]], default=(None, default)
            )
            changed += candidate != route
            different_winner += winner != rid
            candidate_bad += candidate != obs
            out[-1].update(
                candidate_rule=winner, candidate_route=candidate, route_changed=candidate != route
            )
    if not out:
        raise ValueError("need records")
    result = report(
        not bad and not changed,
        {
            "records": len(out),
            "mismatches": bad,
            "rules": len(rules),
            "shadowed_on_trace": sum(matched[k] > 0 and reached[k] == 0 for k in ids),
        },
        {
            "records": out,
            "rule_coverage": [
                {"id": k, "matched": matched[k], "won": reached[k]} for k, _, _ in rules
            ],
        },
    )
    if priority is not None:
        result["summary"].update(
            winner_changes=different_winner,
            route_changes=changed,
            candidate_mismatches=candidate_bad,
        )
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
