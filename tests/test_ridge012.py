import unittest

import torch

from scripts.recipient004 import fit_refit, score_refit
from scripts.ridge012 import excluded_scores


class ExcludedRidgeTests(unittest.TestCase):
    def setUp(self):
        self.x = torch.tensor([[2., 1.], [1., 3.], [4., 2.], [1., 1.], [0., 3.]],
                              dtype=torch.float64)
        self.y = torch.tensor([[1., 0.], [0., 1.], [1., 1.], [0., 0.], [0., 1.]],
                              dtype=torch.float64)
        self.groups = ["a", "b", "a", "c", "b"]

    def test_matches_explicit_refits_in_input_order(self):
        expected = []
        for row, group in enumerate(self.groups):
            train = [i for i, other in enumerate(self.groups) if other != group]
            expected.append(score_refit(self.x[row], fit_refit(self.x[train], self.y[train])))
        torch.testing.assert_close(excluded_scores(self.x, self.y, self.groups),
                                   torch.stack(expected))

    def test_held_out_targets_do_not_leak_to_linked_rows(self):
        baseline = excluded_scores(self.x, self.y, self.groups)
        changed = self.y.clone()
        changed[[0, 2]] += 100
        updated = excluded_scores(self.x, changed, self.groups)
        torch.testing.assert_close(updated[[0, 2]], baseline[[0, 2]], rtol=0, atol=0)
        self.assertFalse(torch.equal(updated[1], baseline[1]))

    def test_rejects_invalid_inputs(self):
        cases = [
            (self.x[0], self.y, self.groups),
            (self.x, self.y.long(), self.groups),
            (self.x, self.y.float(), self.groups),
            (self.x, self.y[:-1], self.groups),
            (self.x, self.y, self.groups[:-1]),
            (self.x, self.y, ["a"] * 5),
            (self.x, self.y, [None] * 5),
            (self.x, self.y * float("nan"), self.groups),
        ]
        for x, y, groups in cases:
            with self.subTest(groups=groups), self.assertRaises(ValueError):
                excluded_scores(x, y, groups)
