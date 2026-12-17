"""Oracle: loads every line into a list and applies each stage with plain loops."""
from __future__ import annotations

import json
import math

from .parser import Count, Head, Sum, Where


def _lookup(rec, field):
    cur = rec
    for part in field.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def _number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _match(rec, w: Where) -> bool:
    ok, x = _lookup(rec, w.field)
    if not ok:
        return False
    v = w.value
    if w.op == "~":
        return isinstance(x, str) and v in x
    if w.op in ("=", "!="):
        equal = (_number(x) and x == v) if _number(v) else (isinstance(x, str) and x == v)
        return equal if w.op == "=" else not equal
    if not _number(x):
        return False
    return {"<": x < v, "<=": x <= v, ">": x > v, ">=": x >= v}[w.op]


def _group(rec, field):
    ok, v = _lookup(rec, field)
    return json.dumps(v if ok else None, sort_keys=True)


def run_reference(plan: list, lines) -> list:
    rows = []
    for line in lines:
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    for st in plan:
        if isinstance(st, Where):
            rows = [r for r in rows if _match(r, st)]
        elif isinstance(st, Head):
            rows = rows[: st.n]
        elif isinstance(st, Count):
            if st.by is None:
                rows = [{"count": len(rows)}]
            else:
                keys = sorted({_group(r, st.by) for r in rows})
                rows = [{st.by: json.loads(k), "count": sum(1 for r in rows if _group(r, st.by) == k)} for k in keys]
        elif isinstance(st, Sum):
            def nums(rs):
                vals = [_lookup(r, st.field) for r in rs]
                return [v for ok, v in vals if ok and _number(v)]
            if st.by is None:
                rows = [{"sum": math.fsum(nums(rows))}]
            else:
                keys = sorted({_group(r, st.by) for r in rows})
                rows = [{st.by: json.loads(k), "sum": math.fsum(nums([r for r in rows if _group(r, st.by) == k]))}
                        for k in keys]
    return rows
