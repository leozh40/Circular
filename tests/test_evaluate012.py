import unittest

import torch

from scripts.evaluate012 import augment, coverage, shortlist


class RankingTests(unittest.TestCase):
    def test_feature_respects_mask_and_preserves_inputs(self):
        x = torch.ones(2, 2, 6)
        scores = torch.tensor([[1., 4.], [3., 7.]])
        mask = torch.tensor([[True, False], [False, True]])
        out = augment(x, scores, mask)
        torch.testing.assert_close(out[:, :, :6], x)
        torch.testing.assert_close(out[:, :, 6], torch.diag(torch.tensor([1., 7.])))
        with self.assertRaises(ValueError):
            augment(x, scores[:1], mask)

    def test_ties_follow_label_order(self):
        self.assertEqual(shortlist(torch.ones(1, 6), list('abcdef')), [list('abcde')])

    def test_partly_supported_labels_are_reachable_and_linked_rows_count_once(self):
        bank = [dict(component=c, activities=[a]) for c, a in [('x', 'a'), ('x', 'a'),
                                                              ('x', 'b'), ('y', 'b')]]
        rows = [dict(activities=labels, neural=['a', 'b']) for labels in
                [['a', 'unknown'], ['b'], ['absent']]]
        report = coverage(bank, rows)
        self.assertEqual(report['missing_activities'], ['absent'])
        self.assertEqual(report['by_support']['absent']['misses'], 1)
        for key in ('one_group', 'multiple_groups'):
            self.assertEqual(report['by_support'][key]['hits'], 1)
