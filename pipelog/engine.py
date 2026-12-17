"""Streaming evaluator. Consecutive where stages are fused into one predicate."""
from __future__ import annotations

import json
import math
import operator
from itertools import islice

from .parser import Count, Head, Sum, Where

_MISSING = object()
_NUM = (int, float)
_ORDER = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def _is_num(x) -> bool:
    return type(x) in _NUM


def _getter(field: str):
    parts = tuple(field.split("."))

    def get(rec):
        for p in parts:
            if not isinstance(rec, dict) or p not in rec:
                return _MISSING
            rec = rec[p]
        return rec
    return get


def _predicate(w: Where):
    get, v, op = _getter(w.field), w.value, w.op
    if op == "~":
        return lambda r: type(get(r)) is str and v in get(r)
    if op in ("=", "!="):
        want_num = _is_num(v)

        def eq(r):
            x = get(r)
            if x is _MISSING:
                return None
            return (_is_num(x) if want_num else type(x) is str) and x == v
        if op == "=":
            return lambda r: eq(r) is True
        return lambda r: eq(r) is False
    cmp = _ORDER[op]

    def ordered(r):
        x = get(r)
        return _is_num(x) and cmp(x, v)
    return ordered


def _fuse(preds: list):
    def fused(r):
        for p in preds:
            if not p(r):
                return False
        return True
    return fused


def _records(lines):
    for line in lines:
        try:
            yield json.loads(line)
        except ValueError:
            continue


def _key(get, rec):
    v = get(rec)
    return json.dumps(None if v is _MISSING else v, sort_keys=True)


def run(plan: list, lines) -> list:
    stream = _records(lines)
    i = 0
    while i < len(plan):
        st = plan[i]
        if isinstance(st, Where):
            preds = []
            while i < len(plan) and isinstance(plan[i], Where):
                preds.append(_predicate(plan[i]))
                i += 1
            fused = _fuse(preds)
            stream = (r for r in stream if fused(r))
            continue
        if isinstance(st, Head):
            stream = islice(stream, st.n)
        elif isinstance(st, Count):
            stream = iter(_count(st, stream))
        elif isinstance(st, Sum):
            stream = iter(_sum(st, stream))
        i += 1
    return list(stream)


def _count(st: Count, stream) -> list:
    if st.by is None:
        return [{"count": sum(1 for _ in stream)}]
    get, counts = _getter(st.by), {}
    for r in stream:
        k = _key(get, r)
        counts[k] = counts.get(k, 0) + 1
    return [{st.by: json.loads(k), "count": counts[k]} for k in sorted(counts)]


def _sum(st: Sum, stream) -> list:
    val = _getter(st.field)
    if st.by is None:
        return [{"sum": math.fsum(x for x in map(val, stream) if _is_num(x))}]
    grp, groups = _getter(st.by), {}
    for r in stream:
        x = val(r)
        groups.setdefault(_key(grp, r), []).append(x if _is_num(x) else None)
    return [{st.by: json.loads(k), "sum": math.fsum(x for x in groups[k] if x is not None)} for k in sorted(groups)]
