import unittest

import torch

from scripts import compatibility007 as exp
from scripts.graph007 import Graph, PROCESSES, profile


class CompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, eu, cls.japan, _ = exp.b.locked_cases()
        cls.eu = eu
        cls.add = exp.b.read_json(exp.d.REPORT / 'additions.json')
        cls.graph = Graph(eu + cls.add)

    def test_study_inputs(self):
        exp.d.verify()
        self.assertEqual(exp.b.digest(exp.REPORT / 'lock.json'), exp.LOCK)
        for name, checksum in exp.b.read_json(exp.REPORT / 'lock.json').items():
            self.assertEqual(exp.b.digest(exp.b.ROOT / name), checksum)
        self.assertEqual(set(PROCESSES), {r['id'] for r in self.eu + self.add})

    def test_no_evaluation_or_duplicate_edges(self):
        for bad in (self.japan, exp.b.read_json(exp.REPORT / 'new.json'), self.eu * 2):
            with self.assertRaises(ValueError):
                Graph(bad)

    def test_project_overlap(self):
        row = exp.b.read_json(exp.REPORT / 'new.json')[0]
        with self.assertRaises(ValueError):
            exp.screen([row], [dict(row, id='first')])
        with self.assertRaises(ValueError):
            exp.screen([row, row], [])

    def test_wood_forms_and_sources(self):
        for query, expected in [('wood ash', 'd03'), ('charred wood', 'd04'),
                                ('untreated wood waste', 'd07')]:
            info = self.graph.explain(query, 'brick production')
            self.assertEqual(info['status'], 'supported')
            self.assertEqual([e['case'] for e in info['evidence']], [expected])
            self.assertTrue(info['evidence'][0]['url'].startswith('https://'))
        self.assertEqual(self.graph.explain('sawdust', 'pallet manufacturing')['status'], 'conflict')
        self.assertEqual(Graph(self.eu).explain('wood ash', 'brick production')['status'], 'unknown')

    def test_unknowns_preserve_order(self):
        labels = list(self.graph.paths)
        for name in ['mystery residue', 'mixed wood and glass', 'painted wood', 'wood and metal']:
            self.assertEqual(profile(name)[0], 'unknown')
            self.assertEqual([r['activity'] for r in self.graph.shortlist(name, labels)], labels[:5])

    def test_wood_offcuts_displace_glass_within_ten(self):
        order = ['paper mill', 'flat glass manufacturing', 'a', 'b', 'c', 'd', 'e', 'f', 'g',
                 'particleboard manufacturing', 'pallet manufacturing']
        result = self.graph.shortlist('wood offcuts', order)
        self.assertEqual([r['activity'] for r in result],
                         ['particleboard manufacturing', 'paper mill', 'a', 'b', 'c'])
        self.assertEqual(result[0]['evidence'][0]['case'], 'ei02')

    def test_stable_ties(self):
        model = {'labels': ['a', 'b'], 'semantic_train': torch.ones(3, 1),
                 'semantic_targets': torch.tensor([[1., 0.], [0., 1.], [0., 1.]]),
                 'counts': {'a': 1, 'b': 2}, 'x_mean': torch.zeros(1),
                 'target_mean': torch.zeros(2), 'weights': torch.zeros(1, 2)}
        scores = exp.rankings(torch.ones(1), model)
        self.assertEqual(scores['minilm_ridge'], ['a', 'b'])
        self.assertEqual(scores['semantic_max_cosine'], ['b', 'a'])

    def test_losses_gains_and_unseen_targets(self):
        first = [{'activity': 'x', 'status': 'conflict'}]
        second = [{'activity': 'y', 'status': 'unknown'}]
        rows = [dict(target=t, method={'before': first, 'after': second}) for t in 'xyz']
        summary = exp.metrics(rows, 'method')
        self.assertEqual((summary['wins'], summary['losses']), (1, 1))
        self.assertEqual(summary['after']['hit_at_5'], 1/3)
        self.assertEqual(summary['conflicts_displaced'], 3)
