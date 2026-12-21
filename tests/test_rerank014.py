import unittest

import torch

from scripts import evaluate014 as study, rerank014 as model, retrieve014 as retrieval


def example(value=1):
    return dict(candidates=list('abcdefghij'), features=[[value] * 8 for _ in range(10)])


class RerankTests(unittest.TestCase):
    def test_group_integrity(self):
        rows = [dict(component='a', fold=0), dict(component='a', fold=1)]
        with self.assertRaises(ValueError):
            retrieval.split(rows, (0,))

    def test_nested_training_excludes_outer_and_query_fold(self):
        records = [dict(id=i, fold=i, activities=[str(i)]) for i in range(5)]
        for outer in range(5):
            lists = {'-'.join(map(str, sorted((i, outer)))): {str(i): i}
                     for i in range(5) if i != outer}
            items, answers = study.practice(records, lists, outer)
            self.assertEqual(items, [i for i in range(5) if i != outer])
            self.assertEqual(answers, [[str(i)] for i in items])

    def test_training_mass_and_scaling_omit_unreachable_lists(self):
        x, y, centre, scale = model.training_pairs([example(), example(1000)],
                                                   [['a', 'd', 'outside'], ['elsewhere']])
        self.assertEqual(x.shape, (1, 10, 8))
        torch.testing.assert_close(y, torch.tensor([[.5, 0, 0, .5, 0, 0, 0, 0, 0, 0]]))
        self.assertTrue((centre == 1).all() and (scale > 0).all())
        with self.assertRaises(ValueError):
            model.training_pairs([example()], [['unknown']])

    def test_ties_keep_order_and_invalid_lists_fail(self):
        item = example()
        self.assertEqual(model.order([item], torch.zeros(1, 10)), [item['candidates']])
        with self.assertRaises(ValueError):
            model.features([dict(item, candidates=['a'] * 10)])
        with self.assertRaises(ValueError):
            model.features([example(float('nan'))])

    def test_inference_preserves_membership_and_rng(self):
        before = torch.random.get_rng_state()
        results, used = model.predict([example(), example(2)], [['a'], ['c']], [example(3)])
        self.assertEqual(used, 2)
        self.assertTrue(torch.equal(before, torch.random.get_rng_state()))
        for orders in results.values():
            self.assertCountEqual(orders[0], example()['candidates'])

    def test_all_misses_remain_in_denominator(self):
        top = example()['candidates']
        rows = [dict(id=i, candidates=top, activities=[a]) for i, a in enumerate('ajxy')]
        baseline = [dict(id=i, neural=top[:5], position=p) for i, p in enumerate([1, 10, 11, None])]
        self.assertEqual(study.misses(rows, baseline), dict(absent=1, below_ten=1, within_ten=1))
        baseline[-1]['position'] = 7
        with self.assertRaises(ValueError):
            study.misses(rows, baseline)
