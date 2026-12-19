import unittest
from unittest.mock import patch

import torch

from scripts import ranker008, weight010


class ProjectWeightedRanking(unittest.TestCase):
    def test_projects_have_equal_mass_after_dropping_untrainable_rows(self):
        projects = ['a', 'b', 'a', 'excluded', 'b', 'a']
        keep = torch.tensor([True, True, True, False, False, True])
        weights = weight010.project_weights(projects, keep, torch.zeros(1))

        torch.testing.assert_close(weights, torch.tensor([1 / 3, 1., 1 / 3, 1 / 3]))
        torch.testing.assert_close(weights[[0, 2, 3]].sum(), weights[1])

    def test_loss_averages_project_means(self):
        scores = torch.tensor([[2., 0., 100.], [1., 0., 100.], [0., 2., 100.]],
                              requires_grad=True)
        mask = torch.tensor([[True, True, False]] * 3)
        targets = torch.tensor([[1., 0., 0.]] * 3)
        weights = torch.tensor([.5, .5, 1.])

        expected = (ranker008.loss(scores[:2], mask[:2], targets[:2])
                    + ranker008.loss(scores[2:], mask[2:], targets[2:])) / 2
        objective = weight010.loss(scores, mask, targets, weights)
        torch.testing.assert_close(objective, expected)
        objective.backward()
        torch.testing.assert_close(scores.grad[:, 2], torch.zeros(3))

    def test_equal_size_projects_match_reference_loss_and_gradient(self):
        scores = torch.tensor([[2., 0.], [1., 0.], [0., 2.], [0., 1.]], requires_grad=True)
        mask = torch.ones_like(scores, dtype=torch.bool)
        targets = torch.tensor([[1., 0.], [.5, .5], [0., 1.], [1., 0.]])
        weights = weight010.project_weights(['a', 'b', 'a', 'b'], mask.any(1), targets)

        objective = weight010.loss(scores, mask, targets, weights)
        reference = ranker008.loss(scores, mask, targets)
        torch.testing.assert_close(objective, reference)
        torch.testing.assert_close(torch.autograd.grad(objective, scores)[0],
                                   torch.autograd.grad(reference, scores)[0])

    def test_fit_uses_groups_for_exclusions_and_projects_for_weights(self):
        keys = [('p', 'wood'), ('q', 'pallet'), ('r', 'glass'), ('r', 'cullet')]
        bank = dict(training_keys=keys,
                    semantic_train=torch.tensor([[1., 0.], [.8, .6], [0., 1.], [.6, .8]]),
                    semantic_targets=torch.tensor([[1., 1.], [0., 1.], [1., 0.], [1., 0.]]))
        activity_vectors = torch.eye(2)
        groups = ['linked', 'linked', 'r', 'r']
        projects = [project for project, _ in keys]
        with patch.object(ranker008, 'SEEDS', (7,)), patch.object(weight010, 'loss', wraps=weight010.loss) as loss:
            fitted = weight010.fit(bank, activity_vectors, groups, projects)

        self.assertEqual(fitted['trainable'], 3)
        self.assertEqual(fitted['candidate_pairs'], 5)
        self.assertEqual(fitted['groups'], 2)
        self.assertEqual(tuple(fitted['models']), ranker008.MODELS)
        self.assertEqual(loss.call_count, 200)
        _, mask, _, weights = loss.call_args.args
        self.assertEqual(mask.tolist(), [[True, False], [True, True], [True, True]])
        torch.testing.assert_close(weights, torch.tensor([1., .5, .5]))

        with self.assertRaisesRegex(ValueError, 'Misaligned project rows'):
            weight010.fit(bank, activity_vectors, groups, projects[:-1])
