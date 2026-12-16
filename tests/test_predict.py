import unittest

import torch

from scripts.predict import predict
from scripts.train import NGRAM_RANGE, build_model


class PredictTests(unittest.TestCase):
    def setUp(self):
        vocabulary = ["  ", "wo"]
        outputs = list("abcdef")
        model = build_model(len(vocabulary), len(outputs), 2)
        with torch.no_grad():
            for parameter in model.parameters():
                parameter.zero_()
        self.checkpoint = {
            "ngram_range": NGRAM_RANGE,
            "vocabulary": vocabulary,
            "idf": torch.ones(len(vocabulary)),
            "outputs": outputs,
            "hidden_units": 2,
            "state_dict": model.state_dict(),
        }

    def test_top_five_with_stable_ties_and_normalized_query(self):
        ranked, known, total = predict(" WO ", self.checkpoint)
        self.assertEqual(ranked, list("abcde"))
        self.assertEqual((known, total), (1, 10))

    def test_padding_alone_does_not_prevent_abstention(self):
        self.assertEqual(predict("   ", self.checkpoint), ([], 0, 0))
        ranked, known, total = predict("🧪", self.checkpoint)
        self.assertEqual((ranked, known, total), ([], 0, 7))


if __name__ == "__main__":
    unittest.main()
