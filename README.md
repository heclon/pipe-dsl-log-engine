# Pipe DSL Log Engine

A small language for questions about JSON log lines, with its own parser, planner and streaming evaluator. All logs are generated.

```
where level = "error" | where status >= 500 | count by service | head 5
```

**Status: early scaffold.** The tokenizer, the parser with column errors, a streaming evaluator, a simple reference evaluator and the first tests exist.

## The hard part

Speed comes from reading less. The planner fuses and reorders stages, and extracts only the fields a query needs without parsing the whole line. Every one of those shortcuts has to give exactly the same rows as the plain reference.

## Planned scale

1 million log lines of about 300 bytes, a query in under 5 seconds on one core, and a streaming run with memory that stays flat. Python with no third party packages.

## Milestones

| # | Milestone | Hours (estimate) |
|---|---|---|
| 1 | Parser, evaluator, reference and random equivalence tests | 4 |
| 2 | Type checks and better error messages | 3 |
| 3 | More stages: `top`, `distinct`, `rate` over time windows | 5 |
| 4 | Planner: fusing and reordering with proofs by random tests | 5 |
| 5 | Lazy field extraction without a full parse | 5 |
| 6 | Streaming reader for large files and memory limits | 3 |
| 7 | Benchmarks and profile driven work | 4 |
| 8 | Small command line tool and a report page | 2 |

## Done when

- The fast engine matches the reference on 10,000 random pipelines over random data.
- 1 million lines run a typical query in under 5 seconds on one core.
- Memory use stays flat on a 5 million line file.
- Every parse error reports the column of the problem.

## Run

```
python3 -m unittest
```
