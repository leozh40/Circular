import unittest
from itertools import combinations

import torch

from scripts import correct018b as correction


def examples(folds):
    width = 2 if 0 in folds else 3
    x = torch.ones(len(folds), width, 8)
    base = torch.tensor(folds, dtype=torch.float32)[:, None].expand(-1, width)
    return dict(folds=torch.tensor(folds), derived=x, shuffled=x, reviewed=x,
                base=base, y=torch.ones_like(base))


class CorrectionTests(unittest.TestCase):
    def test_outer_rows_never_enter_practice_and_missing_answers_drop_out(self):
        batches = {key: examples(key) for key in combinations(range(5), 2) if 2 in key}
        batches[(2, 4)]['y'][1].zero_()
        train = correction.practice(batches, 2)
        self.assertEqual(train['base'][:, 0].tolist(), [0., 1., 3.])
        self.assertEqual(train['mask'].tolist(), [[True, True, False], [True]*3, [True]*3])
        self.assertEqual(train['derived'][0, 2].sum().item(), 0)
        self.assertEqual(train['y'][0].tolist(), [.5, .5, 0.])
        torch.testing.assert_close(train['y'].sum(1), torch.ones(3))

    def test_development_uses_five_single_exclusions_and_rejects_missing_fold(self):
        batches = {(i,): examples((i,)) for i in range(5)}
        train = correction.practice(batches, None)
        self.assertEqual(train['base'][:, 0].tolist(), list(range(5)))
        batches[(3,)] = examples((1,))
        with self.assertRaisesRegex(ValueError, 'Missing practice fold'):
            correction.practice(batches, None)

    def test_availability_control_preserves_coverage_and_original(self):
        x = torch.arange(8).reshape(1, 1, 8)
        batch = dict(derived=x)
        self.assertEqual(correction.select(batch, 'availability').tolist(),
                         [[[0, 1, 0, 3, 0, 5, 0, 7]]])
        self.assertEqual(correction.select(batch, 'family_stage').tolist(), [[[0, 1, 2, 3]]])
        self.assertEqual(x.flatten().tolist(), list(range(8)))

    def test_no_evidence_preserves_text_even_with_learned_intercept(self):
        x = torch.zeros(1, 2, 8)
        x[0, 1, 7] = .5
        base = torch.tensor([[2., 4.]])
        for kind in ('linear', 'neural'):
            net = correction.network(8, kind)
            torch.testing.assert_close(correction.adjust(net, x, base), base)
            with torch.no_grad():
                (net[-1] if kind == 'neural' else net).bias.fill_(3.)
            self.assertEqual(correction.adjust(net, x, base).tolist(), [[2., 7.]])


class DiagnosticTests(unittest.TestCase):
    def test_support_counts_distinct_outside_groups_for_best_supported_use(self):
        from scripts.support018b import breakdown
        rows = [dict(id=i, component=g, fold=f, activities=uses, position=p)
                for i, (g, f, uses, p) in enumerate([
                    ('a', 0, ['x', 'y'], 6), ('b', 0, ['x'], None),
                    ('c', 1, ['y'], 1), ('c', 1, ['y'], 1), ('d', 1, ['y'], 1)])]
        result = breakdown(rows, [dict(rows[0], position=5), *rows[1:]])
        self.assertEqual(result['0']['questions'], 1)
        self.assertEqual(result['1-2'], dict(questions=4, text=3, corrected=4, gains=1, losses=0))
