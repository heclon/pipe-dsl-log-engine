"""Parser for a small pipe language over JSON log lines.

    where level = "error" | where status >= 500 | count by service | head 5
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Optional


class ParseError(ValueError):
    def __init__(self, message: str, pos: int) -> None:
        super().__init__(f"{message} at column {pos + 1}")
        self.pos = pos


@dataclass(frozen=True)
class Where:
    field: str
    op: str
    value: object


@dataclass(frozen=True)
class Count:
    by: Optional[str]


@dataclass(frozen=True)
class Sum:
    field: str
    by: Optional[str]


@dataclass(frozen=True)
class Head:
    n: int


_TOKEN = re.compile(
    r"""\s*(?:(?P<pipe>\|)|(?P<op>>=|<=|!=|=|>|<|~)|(?P<str>"(?:[^"\\]|\\.)*")"""
    r"""|(?P<num>-?\d+(?:\.\d+)?)|(?P<word>[A-Za-z_][A-Za-z0-9_.]*))"""
)


def tokenize(text: str) -> list:
    out, pos = [], 0
    while pos < len(text):
        if not text[pos:].strip():
            break
        m = _TOKEN.match(text, pos)
        if not m:
            raise ParseError("unexpected character", pos + len(text[pos:]) - len(text[pos:].lstrip()))
        kind = m.lastgroup
        out.append((kind, m.group(kind), m.start(kind)))
        pos = m.end()
    return out


def parse(text: str) -> list:
    stages, cur = [], []
    for tok in tokenize(text):
        if tok[0] == "pipe":
            if not cur:
                raise ParseError("empty stage", tok[2])
            stages.append(cur)
            cur = []
        else:
            cur.append(tok)
    if not cur:
        raise ParseError("empty stage", len(text))
    stages.append(cur)
    plan = [_stage(s) for s in stages]
    aggregated = False
    for stage, toks in zip(plan, stages):
        if aggregated and not isinstance(stage, Head):
            raise ParseError("only head can follow count or sum", toks[0][2])
        if isinstance(stage, (Count, Sum)):
            aggregated = True
    return plan


def _stage(toks: list):
    kind, name, pos = toks[0]
    rest = toks[1:]
    if kind != "word":
        raise ParseError("expected a stage name", pos)
    if name == "where":
        if len(rest) != 3 or rest[0][0] != "word" or rest[1][0] != "op" or rest[2][0] not in ("str", "num"):
            raise ParseError("where needs: field operator value", pos)
        op, (vk, vt, vp) = rest[1][1], rest[2]
        if op in (">", ">=", "<", "<=") and vk == "str":
            raise ParseError("ordering operators need a number", vp)
        if op == "~" and vk != "str":
            raise ParseError("~ needs a string", vp)
        value = json.loads(vt) if vk == "str" else (float(vt) if "." in vt else int(vt))
        return Where(rest[0][1], op, value)
    if name == "count":
        return Count(_by(rest, pos))
    if name == "sum":
        if not rest or rest[0][0] != "word":
            raise ParseError("sum needs a field", pos)
        return Sum(rest[0][1], _by(rest[1:], pos))
    if name == "head":
        if len(rest) != 1 or rest[0][0] != "num" or "." in rest[0][1] or int(rest[0][1]) < 0:
            raise ParseError("head needs a whole number", pos)
        return Head(int(rest[0][1]))
    raise ParseError(f"unknown stage {name}", pos)


def _by(rest: list, pos: int) -> Optional[str]:
    if not rest:
        return None
    if len(rest) == 2 and rest[0][0] == "word" and rest[0][1] == "by" and rest[1][0] == "word":
        return rest[1][1]
    raise ParseError("expected: by field", rest[0][2])
