import json
import tempfile
import unittest
from pathlib import Path

from scripts.routes006d import NaiveBayes, run


class DestinationRankingTest(unittest.TestCase):
    def test_grouping_backoff_and_unseen_coverage(self):
        train = [
            (1, 10, "A", "x", "north"),
            (2, 10, "A", "y", "north"),
            (3, 20, "A", "z", "south"),
            (4, 20, "B", "z", "south"),
            (5, 10, "A", "x", "north"),
        ]
        test = [
            (6, 20, "A", "elsewhere", "south"),
            (6, 20, "A", "elsewhere", "south"),
            (6, 99, "A", "elsewhere", "south"),
            (7, 99, "new", "x", "north"),
            (8, 10, "new", "unknown", "unknown"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "routes.npz"
            result = run(train, test, checkpoint)
            replay = run(reversed(train), reversed(test), checkpoint)
            model = NaiveBayes.load(checkpoint)
            self.assertEqual(model.rank("A", "south", "elsewhere")[0], 20)

        self.assertEqual(result, replay)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["test"]["rows"], 5)
        self.assertEqual(result["test"]["questions"], 3)
        self.assertEqual(result["test"]["unique_question_destination_pairs"], 4)
        self.assertEqual(result["test"]["multi_answer_questions"], 1)
        self.assertEqual(result["coverage"]["questions_with_any_seen_destination"], 2)
        self.assertEqual(result["coverage"]["unseen_destination_pairs"], 2)
        self.assertEqual(result["coverage"]["distinct_test_codes_seen_in_train"], 1)
        self.assertEqual(result["metrics"]["popularity"]["top1"], 1 / 3)
        self.assertEqual(result["metrics"]["commune_code"]["top1"], 2 / 3)
        self.assertEqual(result["metrics"]["commune_code"]["mrr5"], 2 / 3)
        self.assertEqual(result["ml_vs_baselines"]["popularity"]["top1"],
                         {"wins": 1, "losses": 1, "ties": 1})

    def test_train_duplicate_and_id_tie(self):
        train = [(1, 9, "A", "x", "r"), (2, 4, "A", "x", "r")]
        train += [train[0]] * 5
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "routes.npz"
            result = run(train, [(3, 4, "A", "x", "r")], checkpoint)
            self.assertEqual(NaiveBayes.load(checkpoint).rank("A", "r", "x"), (4, 9))
        self.assertEqual(result["train"]["unique_question_destination_pairs"], 2)
        self.assertEqual(result["metrics"]["popularity"]["top1"], 1.0)

    def test_origin_cannot_appear_in_both_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "routes.npz"
            with self.assertRaisesRegex(ValueError, "origin overlap"):
                run([(1, 2, "A", "x", "r")], [(1, 3, "B", "y", "s")], checkpoint)
            self.assertFalse(checkpoint.exists())
