from collections import Counter
import csv
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import evaluate008e as study
from scripts.wood008e import use_expanded


class MixedMaterials(unittest.TestCase):
    def setUp(self):
        self.rows = study.ref.read_json(study.REPORT / 'cases.json')

    def test_routing_rule(self):
        for text in ('WOOD chips', 'oak-beams', 'SCAFFOLD boards', 'timber/plywood', 'sawdust'):
            self.assertTrue(use_expanded(text))
        for text in ('', 'woodland', 'chips', 'plastic wood', 'timber and steel', 'paperboard',
                     'PET', 'aluminium beverage cans', 'barrel heads', 'sleeper', 'discarded Christmas trees'):
            self.assertFalse(use_expanded(text))

    def test_only_text_selects_a_policy(self):
        rows = [dict(id=str(i), family=f, activity=f, material='oak beams', probe='beams')
                for i, f in enumerate(('wood', 'minerals'))]

        def fake(batch, field, model):
            return [dict(id=r['id'], component=r['id'], material=r[field], family=r['family'],
                         activities=[r['activity']], neural=[model]) for r in batch]

        fits = dict(baseline='old', expanded='new')
        with patch.object(study.prev, 'predict', side_effect=fake):
            main = study.predict(rows, 'material', fits)
            short = study.predict(rows, 'probe', fits)
        self.assertEqual([r['neural'] for r in main['routed']], [['new'], ['new']])
        self.assertEqual([r['neural'] for r in short['routed']], [['old'], ['old']])
        short['routed'].reverse()
        with self.assertRaises(ValueError):
            study.robust(dict(material=main, probe=short))
        with patch.object(study.prev, 'predict', side_effect=lambda *args: fake(*args)[::-1]):
            with self.assertRaises(ValueError):
                study.predict(rows, 'material', fits)

    def test_frozen_cases_and_008d_exclusions(self):
        study.verify()
        prior = study.ref.read_json(study.prev.REPORT / 'cases.json')
        study.screen(self.rows, prior)
        self.assertEqual(len({r['recipient'] for r in self.rows}), 48)
        for changes in (dict(family='food'), dict(supplier=prior[0]['recipient']),
                        dict(url=prior[-1]['url']), dict(activity='organic composting')):
            with self.assertRaises(ValueError):
                study.screen([dict(self.rows[0], **changes), *self.rows[1:]], prior)

    def test_report_consistency(self):
        result = study.ref.read_json(study.REPORT / 'results.json')
        self.assertEqual(result['lock'], study.LOCK)
        self.assertEqual(result['prior_records'], 1172)
        self.assertEqual(result['policies'], {'baseline': 208, 'expanded': 232})
        self.assertEqual(result['activity_count'], 110)
        for v in result['variants'].values():
            groups = v['neural_subsets']
            self.assertEqual(groups['covered']['projects'], 43)
            self.assertEqual(groups['wood']['sent_to_expanded'] + len(v['false_negatives']), 16)
            self.assertEqual(groups['nonwood']['sent_to_expanded'], len(v['false_positives']))
            for policy, scores in v['scores'].items():
                self.assertEqual(set(scores), set(study.base.METHODS))
                hits = scores['neural']['hits_at_5']
                self.assertEqual(hits, groups['covered']['scores'][policy]['hits_at_5'])
                self.assertEqual(hits, sum(groups[k]['scores'][policy]['hits_at_5'] for k in study.FAMILIES))
                self.assertEqual(hits, sum(groups[k]['scores'][policy]['hits_at_5']
                                           for k in ('wood_targeted', 'wood_other', 'nonwood')))
                self.assertGreaterEqual(hits, result['neural_both']['hits'][policy])
            for summary in [dict(v, projects=48), *groups.values()]:
                for key, comparison in summary['paired'].items():
                    after, before = key.split('_vs_')
                    scores = summary['scores']
                    if 'neural' in scores[after]:
                        scores = {k: s['neural'] for k, s in scores.items()}
                    diff = scores[after]['hits_at_5'] - scores[before]['hits_at_5']
                    self.assertEqual(diff, comparison['wins'] - comparison['losses'])
                    self.assertEqual(diff / summary['projects'], comparison['delta_hit_at_5'])
        can = result['aluminium_replay']
        self.assertEqual(can['routed'], can['baseline'])
        self.assertIn('metal recycling', can['routed'])
        self.assertNotIn('metal recycling', can['expanded'])

    @unittest.skipUnless((study.prev.prep.PARENT / 'maestri.jsonl').is_file()
                         and (study.prev.prep.LOCAL / 'train_wordings.jsonl').is_file()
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
            with (study.LOCAL / 'Circular-008E-comparison.csv').open(encoding='utf-8-sig') as f:
                records = list(csv.DictReader(f))
            self.assertEqual(len(records), 768)
            self.assertEqual(len({(r['ID'], r['Wording'], r['Method']) for r in records}), 768)
            sources = {r['id']: r for r in self.rows}
            hits = Counter()
            for r in records:
                self.assertEqual(r['Query'], sources[r['ID']][r['Wording']])
                choice = 'expanded' if use_expanded(r['Query']) else 'baseline'
                self.assertEqual(r['Route'], choice)
                self.assertEqual(r['Routed top five'], r[choice.title() + ' top five'])
                for policy in study.POLICIES:
                    labels = r[policy.title() + ' top five'].split(' | ')
                    self.assertEqual(len(set(labels)), 5)
                    target = sources[r['ID']]['activity']
                    expected = str(labels.index(target) + 1) if target in labels else 'miss'
                    self.assertEqual(r[policy.title() + ' rank'], expected)
                    hits[r['Wording'], policy, r['Method']] += target in labels
            for field, value in result['variants'].items():
                for policy, methods in value['scores'].items():
                    for method, stats in methods.items():
                        self.assertEqual(hits[field, policy, method], stats['hits_at_5'])
