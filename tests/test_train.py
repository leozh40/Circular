"""Run from the repository root with python -m unittest discover -s tests."""

import unittest

import numpy as np
import torch

from scripts.train import count_without_name_features, evaluate, fit_tfidf, targets_for, transform


class TrainTests(unittest.TestCase):
    def test_tfidf_fits_on_training_names_and_handles_unknown_grams(self):
        vocabulary, idf = fit_tfidf(["wood scrap", "wood chips", "iron"])
        self.assertIn("wood", vocabulary)
        self.assertNotIn("iron", vocabulary)
        self.assertNotIn("zz", vocabulary)
        np.testing.assert_allclose(idf[vocabulary.index("wood")], 1 + np.log(4 / 3))
        torch.testing.assert_close(transform(["wood"], vocabulary, idf).norm(dim=1), torch.ones(1))
        torch.testing.assert_close(
            transform(["zzzz"], ["wood"], np.ones(1, dtype=np.float32)), torch.zeros((1, 1))
        )
        self.assertEqual(count_without_name_features(["wood", "zzzz"], vocabulary), 1)

    def test_multilabel_target_distributes_one_unit_of_mass(self):
        train = {"wood": {"char", "heat"}, "husks": {"heat"}}
        targets = targets_for(["wood", "husks"], train, ["ash", "char", "heat"])
        torch.testing.assert_close(targets, torch.tensor([[0.0, 0.5, 0.5], [0.0, 0.0, 1.0]]))

    def test_evaluation_uses_full_ranks_and_all_queries(self):
        rankings = np.tile(np.arange(7), (3, 1))
        outputs = list("abcdefg")
        metrics = evaluate(rankings, [{"a", "c", "unseen"}, {"f"}, {"missing"}], outputs)
        self.assertEqual(metrics["hits_at_5"], 1)
        self.assertAlmostEqual(metrics["hit_at_5"], 1 / 3)
        self.assertAlmostEqual(metrics["macro_recall_at_5"], (2 / 3) / 3)
        self.assertAlmostEqual(metrics["mrr"], (1 + 1 / 6) / 3)


if __name__ == "__main__":
    unittest.main()
