import math
import unittest

import torch

from scripts.lexical014 import lexical_scores


class LexicalScoreTests(unittest.TestCase):
    def test_partial_words_and_best_multilabel_support(self):
        names = ['Wood shavings', 'wood', 'steel']
        targets = torch.tensor([[1., 1., 0., 0.],
                                [1., 0., 0., 0.],
                                [0., 0., 1., 0.]])
        scores = lexical_scores(names, targets, ['WOOD', 'shaving', 'zzz'])
        self.assertEqual(scores.dtype, targets.dtype)
        self.assertEqual(scores.shape, (3, 4))
        self.assertEqual(scores[0, 0].item(), 1.)
        self.assertGreater(scores[0, 1].item(), 0.)
        self.assertLess(scores[0, 1].item(), 1.)
        self.assertGreater(scores[1, 0].item(), 0.)
        self.assertEqual(scores[1, 0].item(), scores[1, 1].item())
        self.assertTrue(torch.equal(scores[:, 2:], torch.zeros(3, 2)))
        self.assertTrue(torch.equal(scores[2], torch.zeros(4)))

    def test_idf_is_fit_on_training_names_only(self):
        targets = torch.eye(2)
        names = ['a a b', 'b']
        one = lexical_scores(names, targets, ['a b'])
        batch = lexical_scores(names, targets, ['a b', 'a', 'unknown', 'b b b'])
        self.assertTrue(torch.equal(one[0], batch[0]))

        # Single-letter words each contribute one padded trigram.
        rare_idf = 1 + math.log(3 / 2)
        query_norm = math.hypot(rare_idf, 1)
        train_norm = math.hypot(2 * rare_idf, 1)
        self.assertAlmostEqual(one[0, 0].item(), (2 * rare_idf ** 2 + 1) / (query_norm * train_norm))
        self.assertAlmostEqual(one[0, 1].item(), 1 / query_norm)

    def test_empty_inputs(self):
        self.assertEqual(lexical_scores(['wood'], torch.ones(1, 1), []).shape, (0, 1))
        self.assertTrue(torch.equal(lexical_scores([], torch.zeros(0, 2), ['wood']),
                                    torch.zeros(1, 2)))
        self.assertTrue(torch.equal(lexical_scores([''], torch.ones(1, 1), ['', 'wood']),
                                    torch.zeros(2, 1)))
