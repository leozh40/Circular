"""Check shared ranking methods and family-paired comparisons."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

from scripts.compare003 import family_bootstrap, load_embeddings, neighbor_scores, ridge_scores


class CompareTests(unittest.TestCase):
    def test_neighbors_transfer_mass_only_from_positive_cosines(self):
        train = torch.tensor([[1., 0.], [0., 1.], [-1., 0.]])
        dev = torch.tensor([[1., 0.], [0., 0.]])
        targets = torch.tensor([[0.5, 0.5], [0., 1.], [1., 0.]])
        torch.testing.assert_close(
            neighbor_scores(train, dev, targets),
            torch.tensor([[0.5, 0.5], [0., 0.]]),
        )

    def test_dual_ridge_matches_primal_ridge_with_unpenalized_intercept(self):
        train = torch.tensor([[1., 0.], [0., 1.], [-1., 0.]])
        dev = torch.tensor([[0., -1.], [0., 0.]])
        targets = torch.tensor([[0.5, 0.5], [0., 1.], [1., 0.]])
        centered = train - train.mean(dim=0)
        beta = torch.linalg.solve(centered.T @ centered + torch.eye(2), centered.T @ targets)
        expected = (dev - train.mean(dim=0)) @ beta + targets.mean(dim=0)
        torch.testing.assert_close(ridge_scores(train, dev, targets), expected)

    def test_family_bootstrap_keeps_unequal_family_sizes(self):
        results = family_bootstrap(
            ["a", "a", "b"],
            {"model": np.array([True, True, False]), "baseline": np.array([False, False, False])},
            [("model", "baseline"), ("baseline", "baseline")],
        )
        self.assertAlmostEqual(results["model_minus_baseline"]["difference"], 2 / 3)
        self.assertEqual(results["model_minus_baseline"]["ci_95"], [0, 1])
        self.assertEqual(results["baseline_minus_baseline"]["ci_95"], [0, 0])

    def test_embeddings_align_names_and_normalize(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "vectors.npz"
            np.savez(
                archive, names=["dev", "train"],
                embeddings=np.array([[0, 4], [3, 0]], dtype=np.float32), model="fixture",
            )
            train, dev, model = load_embeddings(archive, ["train"], ["dev"])
            torch.testing.assert_close(train, torch.tensor([[1., 0.]]))
            torch.testing.assert_close(dev, torch.tensor([[0., 1.]]))
            self.assertEqual(model, {"model": "fixture"})
            with self.assertRaisesRegex(ValueError, "names must cover"):
                load_embeddings(archive, ["train"], ["other"])
