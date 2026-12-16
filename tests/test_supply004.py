import unittest

from scripts.supply004 import collect, connected_groups, evaluate, fit


class Supply004Tests(unittest.TestCase):
    def test_label_presence_and_transitive_grouping(self):
        permits, counts = collect([
            (11, {"A": "a", "C": "Some Co", "K": "01 01 01", "P": "Energy",
                  "O": "Below Reporting Threshold"}),
            (12, {"A": "a", "C": "Some Co", "K": "010101", "P": "Energy"}),
            (13, {"A": "bridge", "C": "SOME CO.", "E": "SW1A 1AA", "K": "junk"}),
            (14, {"A": "c", "C": "Other Co", "E": "sw1a1aa", "K": "020101",
                  "P": "Water"}),
        ])
        self.assertEqual(permits["A"].labels, {"010101"})
        self.assertEqual(counts["threshold_rows_with_valid_ewc"], 1)
        self.assertEqual(counts["rows_without_valid_ewc"], 1)
        self.assertEqual(list(connected_groups(permits).values()), [["A", "C"]])

    def test_training_only_ranks_and_unseen_industry_fallback(self):
        permits, _ = collect([
            (11, {"A": "1", "C": "One", "K": "010101", "P": "Energy"}),
            (12, {"A": "2", "C": "Two", "K": "020101", "P": "Water"}),
        ])
        baseline, rank = fit(permits, ["1"])
        self.assertEqual(rank(("water", "")), baseline)
        self.assertEqual(baseline, ["010101"])
        summary, predictions = evaluate(permits, connected_groups(permits), 2)
        self.assertEqual(summary["metrics"]["hierarchical"]["hit_at_5"], 0)
        self.assertEqual(len(predictions), 2)
