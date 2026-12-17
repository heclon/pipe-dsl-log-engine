# Architecture

Planned design. `pipelog/parser.py`, `pipelog/engine.py` and `pipelog/reference.py` exist today.

```
text -> tokenizer -> parser -> plan -> planner (fuse, reorder, lazy fields) -> streaming evaluator -> rows
                                   \
                                    -> reference evaluator (loads everything, plain loops) checks the output
```

- The language has `where`, `count`, `sum` and `head`. Errors carry the column.
- The planner may fuse and reorder stages and extract fields without parsing a whole line, but the result must always equal the reference.
- Missing fields never match a comparison. Numbers and strings are never equal to each other.
- Lines that are not valid JSON are skipped.
