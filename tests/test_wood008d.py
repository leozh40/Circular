from collections import Counter
import csv
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch

from scripts import evaluate008d as study


class WoodTraining(unittest.TestCase):
    def setUp(self):
        self.rows = study.ref.read_json(study.REPORT / 'cases.json')
        self.train, self.test = study.split(self.rows)

    def test_assignment_and_lock(self):
        study.verify()
        study.screen(self.rows, [])
        self.assertEqual(study.assign(self.rows[::-1]), self.rows[::-1])
        for part in (self.train, self.test):
            self.assertEqual(Counter(r['activity'] for r in part), {a: 3 for a in study.ACTIVITIES})
        with self.assertRaises(ValueError):
            study.split([dict(self.train[0], split='test'), *self.train[1:], *self.test])
        with self.assertRaises(ValueError):
            study.assign(self.rows[:-1])
        with self.assertRaises(ValueError):
            study.training(self.test)

    def test_exclusions_across_splits_and_old_sources(self):
        a, b = self.train[0], self.test[0]
        for bad in (dict(b, project=a['project']), dict(b, supplier=a['recipient']),
                    dict(b, url=a['url'] + '#page=2'), dict(b, id=a['id']), dict(b, probe=b['material'])):
            with self.assertRaises(ValueError):
                study.screen([a, bad], [])
        with self.assertRaises(ValueError):
            study.screen([b], [dict(a, alternate_url=b['url'])])

    def test_no_targets_or_alternatives_in_queries(self):
        with patch.object(study.base, 'evaluate', side_effect=lambda rows: rows):
            main = study.predict(self.test, 'material', ())
            alt = study.predict(self.test, 'probe', ())
        for r, a, b in zip(self.test, main, alt, strict=True):
            self.assertEqual(a['material'], r['material'])
            self.assertEqual(b['material'], r['probe'])
            self.assertEqual(a['activities'], [r['activity']])
            self.assertEqual(set(a), {'id', 'component', 'material', 'family', 'activities'})
        with self.assertRaises(ValueError):
            study.summarize(self.test, {'baseline': {'material': main[::-1]}}, {})

    def test_counts(self):
        report = study.ref.read_json(study.REPORT / 'results.json')
        self.assertEqual(report['prior_records'], 1124)
        self.assertEqual(report['lock'], study.LOCK)
        for arm, n in zip(study.ARMS, (208, 232)):
            self.assertEqual(report['training'][arm]['questions'], n)
            self.assertEqual(report['training'][arm]['activities'], 110)
        for field, variant in report['variants'].items():
            for arm, scores in variant['scores'].items():
                self.assertEqual(set(scores), set(study.base.METHODS))
                self.assertEqual(len(variant['neural_seeds'][arm]), 5)
                self.assertEqual(scores['neural']['hits_at_5'], sum(
                    v['hits_at_5'][arm][field] for v in report['neural_by_activity'].values()))
                self.assertGreaterEqual(scores['neural']['hits_at_5'], report['neural_both'][arm])
            check = report['exploratory'][field]
            for comparison, before in [(variant['neural_paired'], variant['scores']['baseline']['neural']),
                                       (check['refit_effect'], check['frozen_weights'])]:
                self.assertEqual(before['hits_at_5'] + comparison['wins'] - comparison['losses'],
                                 variant['scores']['expanded']['neural']['hits_at_5'])
        self.assertEqual(report['variants']['material']['exact_matches']['expanded'], 0)

    @unittest.skipUnless((study.prep.PARENT / 'maestri.jsonl').is_file()
                         and (study.prep.LOCAL / 'train_wordings.jsonl').is_file()
                         and (study.ref.ENCODER / 'model.safetensors').is_file()
                         and (study.ROOT / 'data/005/evidence.json').is_file()
                         and study.ref.SOURCE.is_file(), 'Local studies and MiniLM required')
    def test_full_replay(self):
        report = study.REPORT
        with TemporaryDirectory() as tmp, patch.object(study, 'LOCAL', Path(tmp) / 'local'), \
                patch.object(study, 'REPORT', Path(tmp)):
            for name in ('cases.json', 'lock.json'):
                shutil.copy(report / name, tmp)
            result = study.run()
            self.assertEqual((Path(tmp) / 'results.json').read_bytes(), (report / 'results.json').read_bytes())
            state = torch.load(study.LOCAL / 'ranker.pt', weights_only=True)
            self.assertEqual(state['lock'], study.LOCK)
            keys = state['bank']['training_keys']
            self.assertEqual([k for k in keys if k[0].startswith('008D:')],
                             sorted(('008D:' + r['id'], r['material']) for r in self.train))
            with (study.LOCAL / 'Circular-008D-comparison.csv').open(encoding='utf-8-sig') as f:
                records = list(csv.DictReader(f))
            self.assertEqual(len(records), 384)
            self.assertEqual(len({(r['ID'], r['Wording'], r['Method']) for r in records}), 384)
            self.assertEqual({r['ID'] for r in records}, {r['id'] for r in self.test})
            for arm in study.ARMS:
                for r in records:
                    labels = r[arm.title() + ' top five'].split(' | ')
                    self.assertEqual(len(set(labels)), 5)
                    target = r['Activity']
                    expected = str(labels.index(target) + 1) if target in labels else 'miss'
                    self.assertEqual(r[arm.title() + ' rank'], expected)
                for field, variant in result['variants'].items():
                    for method, stats in variant['scores'][arm].items():
                        ranks = [r[arm.title() + ' rank'] for r in records
                                 if r['Wording'] == field and r['Method'] == method]
                        self.assertEqual(len(ranks), 24)
                        self.assertEqual(ranks.count('1'), stats['hits_at_1'])
                        self.assertEqual(24 - ranks.count('miss'), stats['hits_at_5'])
