import unittest

from scripts.supply004 import collect
from scripts.temporal004 import evaluate_temporal, later_unlinked


class Temporal004Tests(unittest.TestCase):
    def test_transitive_links_include_ineligible_permits(self):
        earlier, _ = collect([
            (11, {"A": "old", "C": "Company One", "K": "010101", "P": "Energy"}),
        ])
        later, _ = collect([
            (11, {"A": "old", "C": "Company Changed", "K": "010101", "P": "Energy"}),
            (12, {"A": "bridge", "C": "Company Changed", "E": "SW1A 1AA"}),
            (13, {"A": "linked", "C": "Company Three", "E": "SW1A 1AA",
                  "K": "010101", "P": "Energy"}),
            (14, {"A": "new", "C": "Company Four", "K": "020101", "P": "Energy"}),
        ])
        self.assertEqual(later_unlinked(earlier, later), {"NEW"})
        result = evaluate_temporal(earlier, later)["subsets"]
        self.assertAlmostEqual(result["all"]["scores"]["global_hit_at_5"], 2 / 3)
        self.assertEqual(result["new"]["scores"]["seen_code_macro_recall"], 0)
        self.assertEqual(result["new"]["scores"]["hierarchical_macro_recall_at_5"], 0)
        self.assertEqual(result["new"]["fraction_of_all_later_permits"], 0.25)
