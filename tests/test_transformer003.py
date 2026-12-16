"""Checks for train-only tokenization and Transformer padding behavior."""

import unittest

import torch

from scripts.transformer003 import (
    MAX_LENGTH, PAD, UNK, CharacterTransformer, encode, fit_tokens, rank,
)


class TransformerTests(unittest.TestCase):
    def test_uses_train_tokens_and_limits_length(self):
        tokens = fit_tokens(["wood", "root"])
        self.assertNotIn("x", tokens)
        rows = encode(["wx", "", "w" * (MAX_LENGTH + 1)], tokens)
        self.assertEqual(rows.shape, (3, MAX_LENGTH))
        self.assertEqual(rows[0, :3].tolist(), [tokens["w"], UNK, PAD])
        self.assertEqual(rows[1, :2].tolist(), [UNK, PAD])
        self.assertEqual(rows[2, -1].item(), tokens["w"])

    def test_padding_does_not_change_scores_and_rankings_cover_all_outputs(self):
        torch.manual_seed(17)
        tokens = fit_tokens(["wood", "wood scraps"])
        xs = encode(["wood", "wood scraps"], tokens)
        model = CharacterTransformer(len(tokens) + 2, 6).eval()
        with torch.inference_mode():
            torch.testing.assert_close(model(xs[:1])[0], model(xs)[0])
        rankings = rank(model, xs)
        self.assertEqual(rankings.shape, (2, 6))
        self.assertEqual(sorted(rankings[0]), list(range(6)))


if __name__ == "__main__":
    unittest.main()
