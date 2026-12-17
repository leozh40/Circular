import csv
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import evaluate008b as study
from scripts.names008b import Normalizer


class MaterialNames(unittest.TestCase):
    def test_train_only_and_qualifiers(self):
        normalize = Normalizer(['carbon dioxide', 'wood chips', 'wood', 'scrap plastic',
                                'aluminum scrap', 'brewers spent grain', 'hdpe'], [])
        for text, result in [('untreated timber', 'untreated wood'),
                             ('treated timber', 'treated wood'),
                             ('partly treated timber', 'partly treated wood'),
                             ('plastic scrap', 'scrap plastic'),
                             ('Scrap Aluminium', 'aluminum scrap'),
                             ('high-density polyethylene film', 'hdpe film'),
                             ('CO₂ from fermentation', 'carbon dioxide from fermentation'),
                             ('BSG', 'brewers spent grain'), ('bsg pellets', 'bsg pellets'),
                             ('woodchips', 'wood chips'), ('timberland', 'timberland'),
                             ('spent brewery grains', 'brewers spent grain'),
                             ('sulphur', 'sulphur'), ('co2e', 'co2e')]:
            self.assertEqual(normalize(text), result)
            self.assertEqual(normalize(result), result)
        with self.assertRaises(ValueError):
            normalize('  ')

    def test_alias_checks(self):
        names = ['wood', 'waste co2', 'carbon dioxide']
        row = dict(synthetic=True, material='wood', text='wood synonym')
        normalize = Normalizer(names, [row])
        self.assertEqual(normalize('Wood Synonym'), 'wood')
        self.assertEqual(normalize('waste co2'), 'waste co2')
        self.assertEqual(normalize('treated wood synonym'), 'treated wood synonym')
        for bad in [dict(text='waste co2'), dict(material='not training'), dict(material='carbon dioxide')]:
            with self.assertRaises(ValueError):
                Normalizer(names, [row, {**row, **bad}])

    def test_both_url_checks(self):
        a = dict(id='a', project='one', supplier='Acme Ltd', recipient='unnamed',
                 url='https://example.org/a', alternate_url='https://example.org/b',
                 material='wood', probe='timber')
        b = dict(a, id='b', project='two', supplier='other', url='https://example.org/c',
                 alternate_url='https://example.org/d')
        study.screen([a, b], [])
        for change in (dict(url=a['alternate_url']), dict(alternate_url=a['url'] + '#page=5'),
                       dict(alternate_url=a['alternate_url']), dict(alternate_url=b['url']),
                       dict(recipient='Acme'), dict(probe='wood')):
            with self.assertRaises(ValueError):
                study.screen([a, {**b, **change}], [])
        with self.assertRaises(ValueError):
            study.screen([a], [dict(b, url=a['alternate_url'])])

    def test_robust_hit_needs_both_descriptions(self):
        def case(i, hit):
            top = ['right' if hit else 'wrong', 'b', 'c', 'd', 'e']
            return dict(id=i, family='food', material='x', activities=['right'],
                        **{m: top for m in study.base.METHODS})

        data = {'raw': {'material': [case(1, True), case(2, False)],
                        'probe': [case(1, False), case(2, True)]},
                'normalized': {'material': [case(1, True), case(2, False)],
                               'probe': [case(1, True), case(2, False)]}}
        result = study.summarize(data, ['right'])['methods']['neural']
        self.assertEqual(result['raw']['both'], 0)
        self.assertEqual(result['normalized']['both'], 1)
        self.assertEqual(result['change'], .5)
        self.assertEqual(result['interval_95'], [0., 1.])
        data['normalized']['probe'].reverse()
        with self.assertRaises(ValueError):
            study.matched(data)

    def test_inputs(self):
        study.verify()
        rows = json.loads((study.REPORT / 'cases.json').read_text())
        self.assertEqual(len(rows), 16)
        study.screen(rows, [])
        self.assertEqual(len({study.prep.document(r[k]) for r in rows
                              for k in ('url', 'alternate_url')}), 32)

    def test_locked_report(self):
        report = json.loads((study.REPORT / 'results.json').read_text())
        self.assertEqual(report['lock'], study.LOCK)
        for name, total in [('fresh', 16), ('replay', 20)]:
            cohort = report[name]
            self.assertEqual(cohort['questions'], total)
            for stats in cohort['methods'].values():
                self.assertEqual(stats['raw']['both'] + stats['wins'] - stats['losses'],
                                 stats['normalized']['both'])
                for mode in study.MODES:
                    hits = stats[mode]['both']
                    self.assertEqual(hits, stats['subsets']['covered'][mode])
                    self.assertEqual(hits, sum(stats['subsets'][f][mode] for f in study.base.FAMILIES))
                    self.assertLessEqual(hits, min(stats[mode][k]['hits_at_5'] for k in ('first', 'second')))

    @unittest.skipUnless((study.prep.PARENT / 'maestri.jsonl').is_file()
                         and (study.prep.LOCAL / 'train_wordings.jsonl').is_file()
                         and (study.ref.ENCODER / 'model.safetensors').is_file()
                         and (study.ROOT / 'data/005/evidence.json').is_file()
                         and study.ref.SOURCE.is_file(), 'Local studies and MiniLM required')
    def test_offline_replay(self):
        report = study.REPORT
        with TemporaryDirectory() as tmp, patch.object(study, 'LOCAL', Path(tmp) / 'local'), \
                patch.object(study, 'REPORT', Path(tmp)):
            for file in ('cases.json', 'lock.json'):
                shutil.copy(report / file, tmp)
            study.run()
            self.assertEqual((Path(tmp) / 'results.json').read_bytes(), (report / 'results.json').read_bytes())
            self.assertEqual(study.ref.read_json(study.LOCAL / 'screening.json')['prior_records'], 1092)

    @unittest.skipUnless(all((study.prep.LOCAL / f'{name}.jsonl').is_file()
                             for name in ('train', 'test', 'train_wordings'))
                         and (study.ref.ENCODER / 'model.safetensors').is_file()
                         and study.ref.SOURCE.is_file(), 'Pinned training files and MiniLM required')
    def test_ranking_replay(self):
        # Recheck model outputs independently of the 005 context workbook.
        study.verify()
        study.base.graph.check_inputs()
        earlier = study.ref.read_json(study.base.REPORT / 'cases.json')
        sources = study.ref.read_json(study.REPORT / 'cases.json')
        _, eu, _, _ = study.ref.locked_cases()
        added = study.ref.read_json(study.base.graph.d.REPORT / 'additions.json')
        routes = study.base.graph.Graph(eu + added)
        with TemporaryDirectory() as tmp, patch.object(study, 'LOCAL', Path(tmp)):
            result = study.score_cases(earlier, sources, study.prep.reference(), routes)
            self.assertEqual(result, study.ref.read_json(study.REPORT / 'results.json'))
            with (study.LOCAL / 'Circular-008B-comparison.csv').open(encoding='utf-8-sig') as f:
                records = list(csv.DictReader(f))
            self.assertEqual(len(records), 256)
            for method, stats in result['fresh']['methods'].items():
                for mode in study.MODES:
                    hits = sum(int(r['Hit on both']) for r in records
                               if r['Input'] == mode and r['Method'] == method)
                    self.assertEqual(hits, stats[mode]['both'])
            self.assertEqual(len({(r['ID'], r['Method'], r['Input']) for r in records}), 256)
            for r in records:
                both = True
                for key in ('First', 'Second'):
                    labels = r[key + ' shortlist'].split(' | ')
                    target = r['Documented activity']
                    self.assertEqual(len(set(labels)), 5)
                    expected = str(labels.index(target) + 1) if target in labels else 'miss'
                    self.assertEqual(r[key + ' rank'], expected)
                    both = both and target in labels
                self.assertEqual(r['Hit on both'], str(int(both)))
