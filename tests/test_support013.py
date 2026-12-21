import math
import unittest

import torch

from scripts import evaluate013 as study, support013 as support, ranker008 as model


class GroupSupportTests(unittest.TestCase):
    def setUp(self):
        self.groups = ['a', 'a', 'b', 'c', 'd']
        self.x = torch.tensor([[1., 0.], [.9, .1], [.5, .5], [.2, .8], [-.5, .5]])
        self.names = ['one', 'two', 'three', 'four', 'five']
        self.bank = dict(semantic_train=self.x, training_keys=list(zip(self.groups, self.names)),
                         semantic_targets=torch.tensor([[1., 1.], [1., 1.], [1., 0.],
                                                        [1., 0.], [1., 0.]]))

    def test_one_vote_per_group_and_use(self):
        q = self.x[:1]
        raw, eligible = model.features(['one'], q, self.bank, torch.eye(2))
        changed = support.grouped(raw, eligible, q, self.bank, self.groups)
        self.assertAlmostEqual(changed[0, 0, 1].item(), (1 + .5 + .2) / 3)
        self.assertAlmostEqual(changed[0, 0, 4].item(), math.log1p(4))
        self.assertEqual(changed[0, 1, 1].item(), 1.)
        self.assertAlmostEqual(changed[0, 1, 4].item(), math.log1p(1))
        self.assertTrue(torch.equal(raw[:, :, [0, 2, 3, 5]], changed[:, :, [0, 2, 3, 5]]))

    def test_training_excludes_siblings_keeps_negative_scores_and_masks_unsupported(self):
        raw, eligible = model.features(self.names, self.x, self.bank, torch.eye(2), self.groups)
        changed = support.grouped(raw, eligible, self.x, self.bank, self.groups, training=True)
        self.assertAlmostEqual(changed[0, 0, 1].item(), (.5 + .2 - .5) / 3)
        self.assertTrue(torch.equal(changed[0, 1], torch.zeros(6)))
        self.assertTrue(torch.isfinite(changed).all())
        with self.assertRaises(ValueError):
            support.grouped(raw, eligible, self.x, self.bank, self.groups)

    def test_no_repeated_groups_reproduces_standard_feature_values(self):
        groups = list('abcde')
        raw, eligible = model.features(self.names, self.x, self.bank, torch.eye(2), groups)
        changed = support.grouped(raw, eligible, self.x, self.bank, groups, training=True)
        torch.testing.assert_close(raw, changed)

    def test_group_assignment_does_not_use_labels_or_source_order(self):
        records = [dict(component=g) for g in 'aaabbbccdefghij']
        fold = support.folds(records)
        self.assertEqual(fold, support.folds(records[::-1]))
        self.assertEqual(set(fold.values()), set(range(5)))
        self.assertEqual(len(fold), 10)

    def test_held_out_activities_do_not_enter_bank(self):
        row = dict(project='p', component='g', material='one', activities=['known'])
        bank, groups = study.material_bank([row], {'one': self.x[0], 'other': self.x[1]})
        self.assertEqual(bank['labels'], ['known'])
        self.assertEqual(groups, ['g'])
        with self.assertRaisesRegex(ValueError, 'Evaluation group'):
            study.compare([[row], [row]], [row], {})

    def test_rank_diagnostics_keep_uncovered_questions(self):
        rows = [dict(id=i, component=str(i), activities=['yes'],
                     neural=['yes' if pos == 1 else 'no'], position=pos)
                for i, pos in enumerate([1, 6, 10, 11, None])]
        for r in rows:
            r.update({f'neural_{seed}': r['neural'] for seed in model.SEEDS})
        result = study.describe({arm: rows for arm in study.ARMS})['612']
        self.assertEqual([result[k] for k in ('n', 'hits_at_5', 'ranks_6_10', 'below_10', 'absent')],
                         [5, 1, 2, 1, 1])

    def test_coverage_and_ranking_changes_are_disjoint(self):
        def rows(positions):
            return [dict(id=i, component=str(i // 2), position=p, activities=['a'])
                    for i, p in enumerate(positions)]
        result = study.expansion_effect({'509': rows([None, 2, 6, 11, None]),
                                         '612': rows([5, 6, 2, 4, 9])})
        self.assertEqual(result['newly_reachable'], 2)
        self.assertEqual(result['newly_reachable_hits'], 1)
        self.assertEqual(result['net_on_previously_reachable'], 1)
        self.assertEqual(result['lost_hit_positions'], {'6': 1})
        self.assertEqual((result['groups_up'], result['groups_down']), (1, 0))
        with self.assertRaises(ValueError):
            study.expansion_effect({'509': rows([2]), '612': rows([None])})
