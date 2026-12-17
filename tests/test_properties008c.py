import csv
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import evaluate008c as study


class MaterialProperties(unittest.TestCase):
    def setUp(self):
        self.rows = study.ref.read_json(study.REPORT / 'cases.json')

    def test_input_fields(self):
        row = dict(material='oak', form='planks', condition='used', activity='secret', note='hidden')
        self.assertEqual([study.description(row, k) for k in study.EXTRAS],
                         ['oak', 'oak, planks', 'oak, used', 'oak, planks, used'])
        row['form'] = ''
        self.assertEqual(study.description(row, 'both'), 'oak, used')
        self.assertEqual(study.description(row, 'form'), 'oak')
        self.assertEqual(study.description(dict(row, condition=''), 'both'), 'oak')

    def test_screen(self):
        study.verify()
        study.screen(self.rows, [])
        a, b = self.rows[:2]
        for invalid in (dict(a, form='', condition=''), dict(a, condition=a['material']),
                        dict(a, form='  '), dict(a, url='http://invalid')):
            with self.assertRaises(ValueError):
                study.screen([invalid], [])
        for prior in (dict(b, alternate_url=a['url'] + '#page=3'), dict(b, supplier=a['recipient']),
                      dict(b, project=a['project'])):
            with self.assertRaises(ValueError):
                study.screen([a], [prior])

    def test_project_pairing(self):
        rows = self.rows[:2]
        data = {}
        for mode in study.EXTRAS:
            data[mode] = []
            for i, r in enumerate(rows):
                top = ['a', 'b', 'c', 'd', 'e']
                if i == 0 and mode == 'both':
                    top[4] = r['activity']
                data[mode].append(dict(id=r['id'], component=r['id'], family=r['family'],
                                       material=study.description(r, mode), activities=[r['activity']],
                                       **{k: top for k in study.base.METHODS}))
        result = study.summarize(rows, data, [rows[0]['activity']])
        self.assertEqual(result['neural_subsets']['covered']['questions'], 1)
        self.assertEqual(result['neural_vs_name']['both']['delta_hit_at_5'], 0.5)
        self.assertEqual(result['scores']['both']['neural']['mrr_at_5'], 0.1)
        data['both'].reverse()
        with self.assertRaises(ValueError):
            study.summarize(rows, data, [])

    def test_report(self):
        result = study.ref.read_json(study.REPORT / 'results.json')
        self.assertEqual(result['lock'], study.LOCK)
        self.assertEqual(result['questions'], 16)
        self.assertEqual(result['prior_records'], 1108)
        subsets = result['neural_subsets']
        for k, expected in {**study.FAMILIES, 'covered': 14, 'form': 9, 'condition': 15, 'both': 8}.items():
            self.assertEqual(subsets[k]['questions'], expected)
        for mode, scores in result['scores'].items():
            self.assertEqual(set(scores), set(study.base.METHODS))
            hits = scores['neural']['hits_at_5']
            self.assertEqual(hits, sum(subsets[k]['scores'][mode]['hits_at_5'] for k in study.FAMILIES))
            self.assertEqual(hits, subsets['covered']['scores'][mode]['hits_at_5'])
            if mode != 'name':
                diff = result['neural_vs_name'][mode]
                self.assertEqual(hits, result['scores']['name']['neural']['hits_at_5']
                                 + diff['wins'] - diff['losses'])

    @unittest.skipUnless((study.prep.PARENT / 'maestri.jsonl').is_file()
                         and (study.prep.LOCAL / 'train_wordings.jsonl').is_file()
                         and (study.ref.ENCODER / 'model.safetensors').is_file()
                         and (study.ROOT / 'data/005/evidence.json').is_file()
                         and study.ref.SOURCE.is_file(), 'Local studies and MiniLM required')
    def test_replay_and_export(self):
        report = study.REPORT
        with TemporaryDirectory() as tmp, patch.object(study, 'LOCAL', Path(tmp) / 'local'), \
                patch.object(study, 'REPORT', Path(tmp)):
            for name in ('cases.json', 'lock.json'):
                shutil.copy(report / name, tmp)
            result = study.run()
            self.assertEqual((Path(tmp) / 'results.json').read_bytes(), (report / 'results.json').read_bytes())
            examples = study.ref.read_json(study.LOCAL / 'wood_training_examples.json')
            self.assertEqual(examples['pallet repair'], [])
            self.assertEqual(examples['particleboard manufacturing'], ['wood production residues'])
            with (study.LOCAL / 'Circular-008C-comparison.csv').open(encoding='utf-8-sig') as f:
                records = list(csv.DictReader(f))
            self.assertEqual(len(records), 512)
            self.assertEqual(len({(r['ID'], r['Method'], r['Variant']) for r in records}), 512)
            for r in records:
                labels = r['Top five'].split(' | ')
                self.assertEqual(len(set(labels)), 5)
                target = r['Documented activity']
                self.assertEqual(r['Rank'], str(labels.index(target) + 1) if target in labels else 'miss')
            for mode, methods in result['scores'].items():
                for method, values in methods.items():
                    ranks = [r['Rank'] for r in records if r['Method'] == method and r['Variant'] == mode]
                    self.assertEqual(len(ranks), 16)
                    self.assertEqual(ranks.count('1'), values['hits_at_1'])
                    self.assertEqual(16 - ranks.count('miss'), values['hits_at_5'])
