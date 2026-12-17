import csv
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch

from scripts import ranking007d as rank, retrain007d as study
from scripts.recipient004 import fit_refit


class Retraining(unittest.TestCase):
    def test_weighted_ridge_matches_replication(self):
        x = torch.tensor([[4., 3.], [5., 8.], [8., 2.]], dtype=torch.float64)
        y = torch.tensor([[1., 0.], [0., 1.], [1., 1.]], dtype=torch.float64)
        repeated = [0, 0, 1, 2, 2, 2]
        expected = fit_refit(x[repeated], y[repeated])
        actual = rank.weighted_ridge(x, y, [2, 1, 3])
        for key in expected:
            torch.testing.assert_close(actual[key], expected[key])
        for weights in ([1], [-1, 1, 1], [1, 0, 1], [1, float('nan'), 1]):
            with self.assertRaises(ValueError):
                rank.weighted_ridge(x, y, weights)
        for alpha in (0, -1, float('inf')):
            with self.assertRaises(ValueError):
                rank.weighted_ridge(x, y, [1] * 3, alpha)

    def test_split_and_weight_guards(self):
        a = dict(component='a', project='x', records=['r'], groups=[1], material='wood')
        b = dict(component='b', project='y', records=['s'], groups=[2], material='ash')
        original = dict(a, synthetic=False, text='wood', weight=.5)
        alias = dict(a, synthetic=True, text='timber', weight=.5)
        rank.validate([a], [b], [original, alias])
        for key in ('component', 'project', 'records', 'groups'):
            with self.assertRaisesRegex(ValueError, key):
                rank.validate([a], [{**b, key: a[key]}], [original, alias])
        for bad in (dict(weight=1), dict(text='ash'), dict(text='wood'), dict(groups=[2]),
                    dict(synthetic=False), dict(project='z')):
            with self.assertRaises(ValueError):
                rank.validate([a], [b], [original, {**alias, **bad}])

    def test_probes_aligned_and_separate(self):
        test = [dict(material='fly ash', groups=[i]) for i in (1, 2)]
        with TemporaryDirectory() as tmp, patch.object(study, 'REPORT', Path(tmp)):
            path = Path(tmp) / 'probes.csv'
            path.write_text('first_group,text\n1,fly-ash\n2,fly-ash\n')
            self.assertEqual(study.probes(test, set())[0]['material'], 'fly-ash')
            with self.assertRaises(ValueError):
                study.probes(test, {'fly-ash'})
            for last in ('2,dust', '3,fly-ash', '2,fly ash', ''):
                path.write_text('first_group,text\n1,fly-ash\n' + last + '\n')
                with self.assertRaises(ValueError):
                    study.probes(test, set())

    def test_first_correct_within_five(self):
        rows = [dict(activities=['a', 'b'], m=list(s)) for s in ('abcde', 'cbade', 'cdefga')]
        stats = rank.score(rows, 'm')
        self.assertEqual(stats['hits_at_1'], 1)
        self.assertEqual(stats['hits_at_5'], 2)
        self.assertAlmostEqual(stats['mrr_at_5'], .5)

    def test_paired_components(self):
        rows = [dict(id=i, component=i // 2, activities=['a'], m=['b'], n=['a' if i == 0 else 'b'])
                for i in range(3)]
        stats = rank.paired(rows, rows, 'm', 'n')
        self.assertEqual((stats['wins'], stats['losses']), (1, 0))
        self.assertEqual(stats['delta_hit_at_5'], 1 / 3)
        # The one gain always travels with the second question in its component.
        self.assertEqual(stats['interval_95'], [0., .5])
        self.assertEqual(stats['same_first'], 2)
        for misaligned in (rows[1:], rows[::-1], [rows[0], rows[0]], []):
            with self.assertRaises(ValueError):
                rank.paired(rows, misaligned, 'm')
        with self.assertRaises(ValueError):
            rank.paired(rows * 2, rows * 2, 'm')

    def test_report(self):
        study.verify()
        data = json.loads((study.REPORT / 'results.json').read_text())
        self.assertEqual(data['lock_sha256'], study.LOCK)
        self.assertEqual((data['questions'], data['components']), (26, 12))
        for model, methods in data['full'].items():
            for name in rank.METHODS:
                hits = methods[name]['hits_at_5']
                self.assertEqual(hits, sum(data[k][model][name]['hits_at_5']
                                           for k in ('common', 'new_labels')))
                self.assertLessEqual(hits, data['coverage'][model])
                delta = data['wording_effect'][model][name]
                self.assertEqual(hits + delta['wins'] - delta['losses'],
                                 data['probes'][model][name]['hits_at_5'])

    @unittest.skipUnless((study.prep.LOCAL / 'train_wordings.jsonl').is_file()
                         and (study.ref.ENCODER / 'model.safetensors').is_file()
                         and (study.ROOT / 'data/005/evidence.json').is_file()
                         and study.ref.SOURCE.is_file(), 'Local encoder and study inputs required')
    def test_full_offline_replay(self):
        report = study.REPORT
        with TemporaryDirectory() as tmp, patch.object(study, 'LOCAL', Path(tmp) / 'local'), \
                patch.object(study, 'REPORT', Path(tmp)):
            for file in ('probes.csv', 'lock.json'):
                shutil.copy(report / file, tmp)
            study.run()
            self.assertEqual((Path(tmp) / 'results.json').read_bytes(),
                             (report / 'results.json').read_bytes())
            with (study.LOCAL / 'Circular-007D-comparison.csv').open(encoding='utf-8-sig') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 26 * 4 * 4)
            fitted = [torch.load(study.LOCAL / (k + '.pt'), weights_only=True)['model']
                      for k in ('expanded', 'augmented')]
            self.assertEqual([len(m['training_keys']) for m in fitted], [208, 266])
            self.assertAlmostEqual(sum(fitted[1]['sample_weights']), 208.)
            for field in ('counts', 'labels', 'lookup'):
                self.assertEqual(fitted[0][field], fitted[1][field])
