import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import review010 as study


class ArchitectureReview(unittest.TestCase):
    def test_crossed_paths(self):
        # Rows 1 to 4 lose their hits. Row 5 gains one after both changes.
        def row(i, hit):
            return dict(id=i, component=i, family='wood', study='sample', material='timber',
                        activities=['match'], neural=['match' if hit else 'other'])

        data = {k: [row(i, flag) for i, flag in enumerate(flags)]
                for k, flags in zip(study.ARMS, [(1, 1, 1, 1, 0), (0, 1, 0, 1, 0),
                                                  (1, 0, 0, 1, 0), (0, 0, 0, 0, 1), (0, 0, 0, 0, 0)])}
        self.assertEqual(study.trace(data), dict(
            lost=dict(bank_only=1, refit_only=1, either=1, combined_only=1),
            gained=dict(combined_only=1)))
        self.assertEqual(study.concentration(data)['bank_only']['entrants_on_losses'], {'other': 2})
        data['original'].reverse()
        with self.assertRaises(ValueError):
            study.trace(data)

    def test_replay_rejects_seed_drift(self):
        with self.assertRaises(ValueError):
            study.check_replay([dict(id=1, neural_7=['x'])], [dict(id=1, neural_7=['y'])])

    def test_report(self):
        result = study.ref.read_json(study.REPORT / 'results.json')
        self.assertEqual(result['lock'], study.LOCK)
        self.assertEqual(result['questions'], 180)
        for k in study.ARMS:
            arm = result['arms'][k]
            for split in ('family', 'study'):
                self.assertEqual(sum(g['hits_at_5'] for g in arm[split].values()), arm['neural']['hits_at_5'])
            for baseline, delta in arm['paired'].items():
                self.assertEqual(arm['neural']['hits_at_5'], result['arms'][baseline]['neural']['hits_at_5']
                                 + delta['wins'] - delta['losses'])
        self.assertEqual(sum(result['transitions']['lost'].values()), 15)
        self.assertEqual(sum(result['transitions']['gained'].values()), 4)

    @unittest.skipUnless(all((study.data.LOCAL / k).exists()
                             for k in ('train.jsonl', 'previous.jsonl', 'predictions.json'))
                         and (study.ref.ENCODER / 'model.safetensors').exists(), '009D replay files required')
    def test_offline_replay(self):
        with TemporaryDirectory() as tmp, patch.object(study, 'LOCAL', Path(tmp)):
            expected = study.ref.read_json(study.REPORT / 'results.json')
            with patch.object(study.ref, 'write_json') as write:
                self.assertEqual(study.run(), expected)
            predictions = write.call_args_list[0].args[1]
            with (Path(tmp) / 'Circular-010-comparison.csv').open(encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 180)
            for k in study.ARMS:
                for record, p in zip(rows, predictions[k], strict=True):
                    self.assertEqual(record['ID'], p['id'])
                    self.assertEqual(record[k], str(study.rank.rank(p['neural'], p['activities']) or 'miss'))
