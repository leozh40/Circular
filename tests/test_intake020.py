import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import torch

from scripts import compare020, intake020 as intake


class IntakeTests(unittest.TestCase):
    def test_support_uses_independent_groups_and_separate_denominators(self):
        def row(group, label):
            return dict(project=group, component=group, activities=[label])
        old = [row('a', 'reuse'), row('a', 'reuse'), row('b', 'reuse')]
        combined = old + [row('c', 'reuse'), row('d', 'new')]
        report = intake.support_delta(old, combined)
        self.assertEqual(report['changes'], {'reuse': [2, 3]})
        self.assertEqual(report['one_or_two_before'], 1)
        self.assertEqual(report['one_or_two_after_original'], 0)
        self.assertEqual(report['one_or_two_after_all'], 1)

    def test_changed_input_rejected_before_screen(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path / 'train.jsonl').write_text('{}\n')
            with self.assertRaisesRegex(ValueError, 'Changed 017B train'):
                intake.load(path)

    def test_verified_sources_and_dispositions(self):
        report = json.loads((intake.REPORT / 'results.json').read_text())
        rows = []
        for path in intake.INPUTS:
            self.assertEqual(intake.sha(path), report['inputs'][path.name])
            for item in intake.base.second.read(path):
                intake.base.first.validate(item)
                rows.append(item)
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        self.assertEqual(sum(report['dispositions'].values()), len(rows))
        self.assertEqual(report['combined']['examples'],
                         report['baseline']['examples'] + report['train']['examples'])

    def test_frequency_then_alphabetical_ties(self):
        scores = torch.tensor([[.8, .8, .8, .9, .8, .1]])
        counts = torch.tensor([2., 4., 4., 1., 5., 30.])
        self.assertEqual(compare020.order(scores, counts, list('abcdef')), [list('debca')])
