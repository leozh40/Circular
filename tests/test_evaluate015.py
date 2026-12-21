"""Small checks for paired retrieval diagnostics and identical splits."""
import unittest
from unittest.mock import patch

import torch

from scripts import evaluate015 as study


def rows(positions):
    records = []
    for i, position in enumerate(positions):
        labels = [str(n) for n in range(1, 13)]
        if position is not None:
            labels[position - 1] = 'target'
        r = dict(id=i, component=str(i), activities=['target'], position=position,
                 first_ten=labels[:10], neural=labels[:5])
        r.update({f'neural_{s}': labels[:5] for s in study.model.SEEDS})
        records.append(r)
    return records


class EncoderComparisonTests(unittest.TestCase):
    def test_top_five_and_ten_gains_have_different_thresholds(self):
        left = rows([1, 5, 6, 10, 11, 12, None])
        right = rows([1, 9, 3, 11, 10, 5, None])
        result = study.compare(left, right)
        self.assertEqual(result['top_ten_gains'], 2)
        self.assertEqual(result['top_ten_losses'], 1)
        self.assertEqual(result['top_five_change']['wins'], 2)
        self.assertEqual(result['top_five_change']['losses'], 1)
        self.assertEqual(result['minilm']['absent'], 1)
        self.assertEqual(result['mpnet']['top_ten'], 5)
        self.assertEqual(result['mpnet']['n'], 7)

    def test_unavailable_uses_and_alignment_cannot_change(self):
        with self.assertRaises(ValueError):
            study.compare(rows([None]), rows([7]))
        with self.assertRaises(ValueError):
            study.compare(rows([4, 8]), rows([4, 8])[::-1])

    def test_group_leakage_fails_before_fit(self):
        row = dict(component='shared')
        with self.assertRaisesRegex(ValueError, 'Group leakage'):
            study.evaluate_bank([row], [row], {})

    def test_query_answers_do_not_enter_network(self):
        records = [dict(project=p, component=p, material=p, activities=[p]) for p in 'ab']
        vectors = {'a': torch.tensor([1., 0.]), 'b': torch.tensor([0., 1.])}
        questions = [dict(component='outside', material='a', activities=[a]) for a in ('b', 'c')]
        with patch.object(study.first, 'predict', return_value={'neural': [['a','b']]*2}) as pred:
            out = study.evaluate_bank(records, questions, vectors)
        self.assertEqual([r['position'] for r in out], [2, None])
        self.assertEqual(pred.call_args.args[-1], ['a', 'b'])
        features = pred.call_args.args[3]
        torch.testing.assert_close(features[0], features[1])

    def test_equal_fusion_is_symmetric_and_preserves_consensus(self):
        from scripts.fusion015 import fuse
        a, b = list('abcdefghij'), list('kbcdefghij')
        self.assertEqual(fuse(a, a), a)
        self.assertEqual(fuse(a, b), fuse(b, a))
        self.assertEqual(fuse(a, b)[0], 'b')
        with self.assertRaises(ValueError):
            fuse(a, a[:9])
