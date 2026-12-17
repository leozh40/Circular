import unittest
from unittest.mock import patch

import numpy as np
import torch

from scripts.recipient004 import METHODS
from scripts.transfer006 import fit, locked_cases, paired, score, summary, training_sets


def case(tag='jf01', country='JP', material='sand', activity='unknown industry'):
    return dict(id=tag, country=country, material=material, activity=activity, project=tag,
                scope='unspecified_or_external')


class TransferTests(unittest.TestCase):
    def test_locked_split_and_overlap_exclusions(self):
        rows, eu, test, excluded = locked_cases()
        self.assertEqual((len(rows), len(eu), len(test)), (33, 14, 16))
        self.assertTrue(all(r['country'] != 'JP' for r in eu))
        self.assertTrue(all(r['country'] == 'JP' for r in test))
        self.assertEqual(len({r['project'] for r in test}), len(test))
        self.assertTrue(excluded.isdisjoint({r['id'] for r in eu + test}))

    def test_training_disallows_test_and_does_not_expand_known_only(self):
        old = {('A', 'slag'): {'construction'}}
        extra = [case('ei01', 'ES', 'concrete', 'construction'),
                 case('ei02', 'FR', 'sand', 'glass manufacturing')]
        variants = training_sets(old, extra)
        self.assertEqual([len(v) for v in variants.values()], [1, 2, 3])
        self.assertEqual(set().union(*variants['known_only'].values()), {'construction'})
        self.assertEqual(old, {('A', 'slag'): {'construction'}})
        with self.assertRaisesRegex(ValueError, 'Test case'):
            training_sets(old, [case()])

    @patch('scripts.transfer006.encode_names')
    def test_unseen_answers_are_misses_and_target_is_never_an_input(self, encode):
        encode.return_value = np.array([[1., 0.], [0., 1.]], dtype=np.float32)
        model = fit({('A', 'glass'): {'glass works'}, ('B', 'wood'): {'paper mill'}}, None, None)
        self.assertEqual(encode.call_args.args[0], ['glass', 'wood'])
        vectors = {'sand': torch.tensor([1., 0.])}
        results = score([case(), case('ji01', activity='glass works')], vectors, model)
        self.assertEqual(results[0]['top5'], results[1]['top5'])
        report = summary(results)
        self.assertEqual((report['questions'], report['covered']), (2, 1))
        for method in METHODS:
            self.assertEqual(report[method]['hits_at_5'], 1)
            self.assertEqual(report[method]['hit_at_5'], 0.5)
        self.assertEqual(report['semantic_max_cosine']['mrr_at_5'], 0.5)

    def test_paired_changes_resample_projects_and_require_consistent_truth(self):
        def record(key, project, rank):
            return dict(id=key, project=project, target='industry', material='sand', scope='within_group',
                        ranks={m: rank for m in METHODS})
        old = [record('a','X',0), record('b','X',0), record('c','Y',1)]
        new = [record('c','Y',0), record('a','X',2), record('b','X',5)]
        result = paired(old, new)['minilm_ridge']
        self.assertEqual((result['wins'], result['losses']), (2, 1))
        self.assertEqual(result['project_mean_delta'], 0)
        with self.assertRaises(ValueError):
            paired(old, new[1:])
        with self.assertRaises(ValueError):
            paired(old, [*new, new[0]])
        new[0]['scope'] = 'same_site'
        with self.assertRaises(ValueError):
            paired(old, new)
        new[0]['scope'] = 'within_group'
        new[0]['target'] = 'changed'
        with self.assertRaises(ValueError):
            paired(old, new)
