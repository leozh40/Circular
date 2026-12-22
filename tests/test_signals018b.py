import unittest

import torch

from scripts.signals018b import signals


class SignalTests(unittest.TestCase):
    def test_selects_distinct_groups_with_stable_ties_and_activity_specific_support(self):
        similarities = torch.tensor([[.9, .9, .8, .8, .8, -.2]])
        targets = torch.tensor([
            [1, 0, 0], [1, 1, 0], [1, 1, 0],
            [1, 0, 0], [1, 0, 0], [0, 1, 0],
        ], dtype=torch.float32)
        groups = ['a', 'a', 'b', 'c', 'd', 'b']
        train_props = [
            {'family': ['metal'], 'form': ['piece'], 'composition': ['x', 'y']},
            {'family': ['plastic'], 'stage': ['raw'], 'composition': ['z']},
            {'family': ['metal', 'plastic'], 'form': ['piece'], 'composition': ['x']},
            {'family': ['metal'], 'stage': ['used'], 'form': [], 'composition': []},
            {'family': ['plastic'], 'stage': ['raw'], 'form': ['powder']},
            {'family': ['metal'], 'stage': ['raw'], 'form': ['powder']},
        ]
        query_props = [{
            'family': ['metal', 'metal'],
            'stage': ['raw'],
            'form': ['piece'],
            'composition': ['y', 'x'],
            'treatment': ['ignored'],
        }]
        expected = torch.tensor([[
            [2/3, 1, 0, 1/3, 1, 2/3, .75, 2/3],
            [0, 1, 1, .5, 1, .5, .25, 1],
            [0, 0, 0, 0, 0, 0, 0, 0],
        ]])
        result = signals(similarities, targets, groups, train_props, query_props)
        torch.testing.assert_close(result, expected)

    def test_votes_with_unknown_properties_and_no_training_rows(self):
        similarities = torch.tensor([[-.9], [-.3]])
        targets = torch.tensor([[1., 0.]])
        result = signals(similarities, targets, ['a'], [{'stage': ['raw']}],
                         [{}, {'family': ['metal'], 'stage': ['used']}])
        expected = torch.zeros((2, 2, 8))
        expected[1, 0, 3] = 1
        torch.testing.assert_close(result, expected)

        result = signals(torch.empty((2, 0)), torch.empty((0, 2)),
                         [], [], [{}, {}])
        torch.testing.assert_close(result, torch.zeros((2, 2, 8)))
