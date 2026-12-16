"""Run from the repository root with python3 -m unittest discover -s tests."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from diagnose import compare_rankings, diagnose, popularity_ranking


class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.popular = ["a", "b", "c", "d", "e"]
        self.train = {"q": set(self.popular) | {"f", "g"}}
        self.dev = {"both": {"a"}, "only_popular": {"b"},
                    "only_neural": {"f", "g", "z"}, "neither": {"z"}}
        self.rankings = {
            "both": self.popular,
            "only_popular": ["a", "c", "d", "e", "f"],
            "only_neural": ["a", "b", "c", "d", "f"],
            "neither": self.popular,
        }

    def test_counts_rankings_and_paired_outcomes(self):
        result = compare_rankings(self.train, self.dev, self.popular, {"17": self.rankings})
        seed = result["neural_by_seed"]["17"]
        self.assertEqual(seed["distinct_ranked_top_five_lists"], 3)
        self.assertEqual(seed["unique_predicted_outputs"], 6)
        self.assertEqual(seed["popularity_overlap"]["mean_shared_outputs_per_query"], 4.5)
        self.assertEqual(seed["popularity_overlap"]["queries_with_identical_ranked_list"], 2)
        self.assertEqual(seed["paired_hit_at_5"], {
            "neural_only": 1, "popularity_only": 1, "both_hit": 1, "both_miss": 1,
        })
        self.assertEqual(seed["by_observed_label_count"]["3_or_more"]["hit_at_5"], 1)
        self.assertEqual(result["popularity"]["by_observed_label_count"]["1_to_2"],
                         {"queries": 3, "hits": 2, "hit_at_5": 2 / 3})
        unseen = result["observed_development_outputs"]
        self.assertEqual(unseen["query_output_pairs_absent_from_training"], 2)
        self.assertEqual(unseen["distinct_outputs_absent_from_training"], 1)
        self.assertEqual(unseen["queries_with_all_outputs_absent_from_training"], 1)

    def test_counts_outputs_absent_from_training_in_prediction_slots(self):
        self.rankings["both"] = ["a", "b", "c", "d", "z"]
        self.rankings["neither"] = ["a", "b", "c", "d", "z"]
        result = compare_rankings(self.train, self.dev, self.popular, {"17": self.rankings})
        seed = result["neural_by_seed"]["17"]
        self.assertEqual(seed["unique_predicted_outputs_absent_from_training"], 1)
        self.assertEqual(seed["prediction_slots_absent_from_training"], 2)

    def test_validates_development_coverage_and_labels(self):
        rows = [{"input": query, "relevant": list(labels), "frequency": self.popular,
                 "linear": {"17": self.rankings[query]}, "mlp": {"17": self.rankings[query]}}
                for query, labels in self.dev.items()]
        payload = {"seeds": [17], "queries": rows}
        self.assertEqual(popularity_ranking(self.train), self.popular)
        self.assertEqual(diagnose(self.train, self.dev, payload)["development_queries"], 4)
        rows[0]["relevant"] = ["z"]
        with self.assertRaisesRegex(ValueError, "labels or popularity"):
            diagnose(self.train, self.dev, payload)
        rows.append(rows[0])
        with self.assertRaisesRegex(ValueError, "exactly once"):
            diagnose(self.train, self.dev, payload)
