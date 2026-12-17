import json
import random
import unittest

from pipelog.engine import run
from pipelog.parser import parse
from pipelog.reference import run_reference

LINES = [json.dumps(r) for r in [
    {"level": "error", "status": 500, "service": "api", "ms": 120},
    {"level": "info", "status": 200, "service": "api", "ms": 20},
    {"level": "error", "status": 503, "service": "db", "ms": 900},
    {"level": "warn", "status": 404, "service": "web", "req": {"ms": 7}},
]] + ["not json", ""]


class EngineTests(unittest.TestCase):
    def test_known_results(self):
        self.assertEqual(run(parse('where level = "error" | count by service'), LINES),
                         [{"service": "api", "count": 1}, {"service": "db", "count": 1}])
        self.assertEqual(run(parse("where status >= 500 | sum ms"), LINES), [{"sum": 1020.0}])
        self.assertEqual(run(parse("where req.ms < 10 | head 1"), LINES)[0]["service"], "web")
        self.assertEqual(run(parse('where service ~ "a" | count'), LINES), [{"count": 2}])

    def test_fast_engine_matches_reference_on_random_pipelines(self):
        for seed in range(300):
            rng = random.Random(seed)
            lines = _lines(rng, 150)
            text = _pipeline(rng)
            plan = parse(text)
            self.assertEqual(run(plan, lines), run_reference(plan, lines), (seed, text))


def _lines(rng, n):
    out = []
    for _ in range(n):
        if rng.random() < 0.05:
            out.append(rng.choice(["{bad", "", "[1,2]", "7"]))
            continue
        rec = {"level": rng.choice(["info", "warn", "error"]), "service": rng.choice(["api", "db", "web"])}
        if rng.random() < 0.9:
            rec["status"] = rng.choice([200, 404, 500, 503, 500.5, "500"])
        if rng.random() < 0.8:
            rec["ms"] = rng.choice([1, 20, 120, 900.25, None, True])
        if rng.random() < 0.3:
            rec["req"] = {"ms": rng.randint(0, 50)}
        out.append(json.dumps(rec))
    return out


def _pipeline(rng):
    stages = []
    for _ in range(rng.randint(0, 3)):
        stages.append(rng.choice([
            f'where level = "{rng.choice(["info", "warn", "error"])}"',
            f'where level != "{rng.choice(["info", "error"])}"',
            f"where status >= {rng.choice([200, 404, 500])}",
            f"where ms < {rng.choice([10, 500])}",
            f"where req.ms > {rng.randint(0, 40)}",
            f'where service ~ "{rng.choice(["a", "b", "w"])}"',
            "where status = 500",
        ]))
    tail = rng.choice(["", "count", "count by service", "count by level", "sum ms", "sum ms by service", "sum req.ms by level"])
    if tail:
        stages.append(tail)
    if rng.random() < 0.4:
        stages.append(f"head {rng.randint(0, 5)}")
    return " | ".join(stages) or "head 1000"


if __name__ == "__main__":
    unittest.main()
