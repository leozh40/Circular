from collections import Counter
import csv
from pathlib import Path
import tempfile
import unittest

import torch

from scripts.compare003 import ridge_scores
from scripts.recipient004 import METHODS, evaluate, exact_rank, fit_refit, normalize, rank_refit, read_queries, score_refit, semantic_rank


class RecipientTests(unittest.TestCase):
    def test_read_queries_merges_kwinana_years_and_audits_exclusions(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        source = Path(temp.name) / "cases.csv"
        with source.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["location", "Accepter_word_vector_term", "Transaction_word_vector_term", "Transaction"])
            writer.writerows([
                ["Kwinana1990", "cement_plant", "fly_ash", ""],
                ["Kwinana2005", "cement_plant", "", "Fly Ash"],
                ["Kwinana2005", "air_liquide", "fly_ash", ""],
                ["Kwinana2000", "", "fly_ash", ""],
            ])
        queries, audit, missing = read_queries(source)
        assert queries == {("Kwinana", "fly ash"): {"cement plant", "air liquide"}}
        assert audit["duplicate_park_material_label_rows"] == 1
        assert audit["raw_material_fallback_rows"] == 1
        assert audit["missing_target_rows"] == 1
        assert missing == {"Kwinana": 1}


    def test_whole_park_holdout_counts_unseen_targets_as_misses(self):
        queries = {
            ("A", "ash"): {"cement", "unique"},
            ("A", "sand"): {"unique"},
            ("B", "ash"): {"cement"},
        }
        vectors = {"ash": torch.tensor([1.0, 0.0]), "sand": torch.tensor([0.0, 1.0])}
        folds, predictions = evaluate(queries, vectors)
        assert folds["A"]["training_labels"] == 1
        for method in METHODS:
            assert folds["A"][method] == {"recall_at_5": 0.25, "hit_at_5": 0.5}
            assert predictions[0]["top5"][method] == ["cement"]
        assert folds["A"]["label_coverage"] == 0.25
        assert predictions[0]["material_seen_in_training"]
        assert not predictions[1]["material_seen_in_training"]


    def test_exact_material_ranks_by_park_then_frequency_then_lexical_order(self):
        global_counts = {"z": 20, "b": 5, "c": 5, "a": 3, "y": 2, "d": 1}
        material_counts = Counter({"a": 2, "b": 1, "c": 1, "y": 1})
        self.assertEqual(exact_rank(material_counts, global_counts), ["a", "b", "c", "y", "z"])
        self.assertEqual(exact_rank(Counter(), global_counts), ["z", "b", "c", "a", "y"])
        self.assertEqual(normalize("  FLY_ Ash "), "fly ash")

    def test_refit_roundtrip_matches_fold_scorer_on_unseen_vectors(self):
        train = torch.tensor([[1., 0.], [0., 1.], [-1., 0.]])
        targets = torch.tensor([[1., 0.], [1., 1.], [0., 1.]])
        unseen = torch.tensor([[0., -1.], [0.2, 0.3]])
        with tempfile.TemporaryFile() as handle:
            torch.save(fit_refit(train, targets), handle)
            handle.seek(0)
            reloaded = torch.load(handle, weights_only=True)
        torch.testing.assert_close(score_refit(unseen, reloaded), ridge_scores(train, unseen, targets))


    def test_semantic_baseline_uses_max_positive_cosine(self):
        similarities = torch.tensor([0.8, 0.6, 0.2])
        targets = torch.tensor([[1., 1., 0.], [0., 0., 1.], [0., 1., 1.]])
        labels = ["a", "b", "c"]
        self.assertEqual(semantic_rank(similarities, targets, labels, {"a": 1, "b": 2, "c": 2}),
                         ["b", "a", "c"])


    def test_refit_ranks_an_unseen_query_with_both_methods(self):
        train = torch.tensor([[1., 0.], [0., 1.], [-1., 0.]])
        targets = torch.tensor([[1., 0., 0.], [0., 1., 0.], [0., 0., 1.]])
        refit = {"labels": ["a", "b", "c"], "semantic_train": train,
                 "semantic_targets": targets, **fit_refit(train, targets)}
        ranking = rank_refit(torch.tensor([0.6, 0.8]), refit)
        self.assertEqual(ranking, {
            "recipient_proxy_top5": ["b", "a", "c"],
            "semantic_max_cosine_top5": ["b", "a", "c"],
        })
