import io
from contextlib import redirect_stdout
import unittest
from unittest.mock import patch, Mock

import torch

from scripts import predict019 as app


class LocalSearch(unittest.TestCase):
    def setUp(self):
        self.bank = dict(
            labels=['fuel', 'mushrooms', 'paper', 'textiles'],
            training_keys=[(1, 'spent coffee grounds'), (1, 'spent coffee grounds'),
                           (2, 'spent coffee grounds'), (3, 'coffee beans'), (4, 'bark')],
            semantic_train=torch.tensor([[1., 0.]] * 3 + [[.9, .1], [0., 1.]]),
            semantic_targets=torch.tensor([[1, 0, 0, 1], [1, 0, 0, 0], [1, 0, 0, 0],
                                           [0, 1, 0, 0], [0, 0, 1, 0]]))

    def test_exact_record_extras_and_weak_ranks_remain_distinct(self):
        result = app.explain(self.bank, app.clean(' Spent  COFFEE grounds '),
                             torch.tensor([1., 0.]), ['paper', 'fuel', 'mushrooms'])
        self.assertEqual(result['recorded'], {'fuel': 2, 'textiles': 1})
        direct, related = result['suggestions']
        self.assertEqual((direct['exact_groups'], direct['model_rank']), (2, 2))
        self.assertEqual(related['example'], 'coffee beans')
        self.assertEqual(related['exact_groups'], 0)
        self.assertEqual(result['speculative'][0]['activity'], 'paper')
        self.assertIn('textiles', app.render(result))
        self.assertNotIn('paper', app.render(result))

    def test_no_overlap_or_conflict_is_flagged(self):
        self.assertIsNone(app.evidence('waste xyz', 'waste timber'))
        self.assertIsNone(app.evidence('glass bottles', 'plastic bottles'))
        self.assertIsNone(app.evidence('clean PET bottle flakes', 'waste liquid'))

    def test_invalid_queries(self):
        for text in ('  ', '1234', 'x' * 161, 'glass\x1b[2J'):
            with self.assertRaises(ValueError):
                app.clean(text)

    def test_interactive_inspect_without_second_prediction(self):
        predictor = Mock()
        predictor.predict.return_value = app.explain(
            self.bank, 'unknown', torch.tensor([1., 0.]), ['paper'])
        output = io.StringIO()
        with patch('builtins.input', side_effect=['unknown', '+', '']), redirect_stdout(output):
            app.interactive(predictor)
        predictor.predict.assert_called_once_with('unknown')
        self.assertIn('No clear supporting example', output.getvalue())
        self.assertIn('paper  /  bark', output.getvalue())

    def test_known_description_skips_embedding_and_training(self):
        p = app.Predictor.__new__(app.Predictor)
        p.bank, p.fitted, p.known = self.bank, {}, {'bark': torch.tensor([0., 1.])}
        with patch.object(app.rank, 'predict', return_value={'neural': [['paper']]}):
            self.assertEqual(p.predict('Bark')['recorded'], {'paper': 1})

    def test_unverified_snapshot_cannot_enter_fit(self):
        with patch.object(app, 'file_sha256', return_value='wrong'):
            with self.assertRaisesRegex(ValueError, 'verified'):
                app.build(app.ROOT)
