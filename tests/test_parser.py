import unittest

from pipelog.parser import Count, Head, ParseError, Sum, Where, parse


class ParserTests(unittest.TestCase):
    def test_full_pipeline(self):
        plan = parse('where level = "error" | where status >= 500 | count by service | head 3')
        self.assertEqual(plan, [Where("level", "=", "error"), Where("status", ">=", 500), Count("service"), Head(3)])

    def test_sum(self):
        self.assertEqual(parse("sum bytes by host"), [Sum("bytes", "host")])

    def test_errors_carry_a_column(self):
        for text, col in [("where a = ", 1), ("count by", 7), ("nope", 1), ("where a ~ 3", 11), ("count | where a = 1", 9), ("", 1)]:
            with self.assertRaises(ParseError) as cm:
                parse(text)
            self.assertIn(f"column {col}", str(cm.exception), text)

    def test_unexpected_character(self):
        with self.assertRaises(ParseError) as cm:
            parse("where a = 1 | #")
        self.assertIn("column 15", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
