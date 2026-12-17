import csv
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch

from scripts import evaluate008 as study, ranker008 as model


class NeuralRanking(unittest.TestCase):
    def setUp(self):
        self.names = ['old wood', 'old wood', 'wood', 'glass']
        self.bank = dict(labels=['a', 'b'], training_keys=list(enumerate(self.names)),
                         semantic_train=torch.tensor([[1., 0.], [1., 0.], [.6, .8], [0., 1.]]),
                         semantic_targets=torch.tensor([[1., 1.], [1., 0.], [1., 0.], [1., 0.]]))

    def test_project_exclusion_and_support(self):
        train = self.bank['semantic_train']
        groups = [1, 1, 2, 3]
        x, allowed = model.features(self.names, train, self.bank, torch.eye(2), groups)
        self.assertEqual(allowed.tolist(), [[True, False]] * 2 + [[True, True]] * 2)
        self.assertTrue(x.isfinite().all())
        self.assertEqual(x[0, 1].tolist(), [0.] * 6)
        torch.testing.assert_close(x[0, 0], torch.tensor([.6, .3, .5, 0., 1.0986123, 1.]))
        unmasked, _ = model.features(self.names, train, self.bank, torch.eye(2))
        self.assertAlmostEqual(float(unmasked[0, 0, 1]), 2.6 / 3, places=6)
        self.assertEqual(float(unmasked[0, 0, 3]), 1.)
        with self.assertRaises(ValueError):
            model.features(self.names, train.flip(0), self.bank, torch.eye(2), groups)

    def test_normalization_uses_reachable_questions_only(self):
        values = torch.tensor([[[1.], [3.]], [[50.], [60.]], [[2.], [90.]]])
        mask = torch.tensor([[True, True], [True, False], [True, False]])
        y = torch.tensor([[1., 1.], [0., 1.], [1., 1.]])
        x, kept, targets, centre, scale = model.training_pairs(values, mask, y)
        self.assertEqual(centre.item(), 2.)
        self.assertAlmostEqual(scale.item(), (2 / 3) ** .5)
        self.assertEqual(targets.tolist(), [[.5, .5], [1., 0.]])
        self.assertEqual(kept.sum().item(), 3)
        self.assertTrue(x.isfinite().all())
        with self.assertRaises(ValueError):
            model.training_pairs(values, mask, y * 0)

    def test_masked_listwise_gradient(self):
        logits = torch.tensor([[0., 0., 1000.]], requires_grad=True)
        value = model.loss(logits, torch.tensor([[True, True, False]]), torch.tensor([[1., 0., 0.]]))
        self.assertAlmostEqual(value.item(), .69314718)
        value.backward()
        self.assertEqual(logits.grad.tolist(), [[-.5, .5, 0.]])

    def test_ties_and_inference(self):
        net = model.network('neural')
        self.assertEqual(sum(w.numel() for w in net.parameters()), 97)
        for p in net.parameters():
            p.data.zero_()
        fitted = dict(centre=torch.zeros(6), scale=torch.ones(6), activity_vectors=torch.eye(2),
                      features=model.FEATURES, models={'neural': [net.state_dict()]}, seeds=[7])
        answers = model.predict(['glass'], torch.tensor([[0., 1.]]), self.bank, fitted)
        self.assertEqual(answers['neural'], [['a', 'b']])
        self.assertEqual(answers['neural'], answers['neural_7'])

    def test_linked_project_blocks(self):
        old = {('006D:pallet cycle fire recovery', 'x'): {'a'},
               ('006D:pallet cycle dryer fuel', 'y'): {'b'}}
        row = dict(project='A', material='x', activities=['a'], component='same')
        _, groups = study.training(old, [row, dict(row, project='B')])
        self.assertEqual(groups[0], groups[1])
        self.assertEqual(groups[2], groups[3])
        self.assertNotEqual(groups[0], groups[2])
        with self.assertRaises(ValueError):
            study.training(old, [row, row])

    def test_overlap_screen(self):
        a = dict(id='one', url='https://example.org/a#1', project='case1',
                 supplier='Acme Ltd', recipient='unnamed')
        b = dict(id='two', url='https://example.org/b', project='case2',
                 supplier='unnamed', recipient='XYZ')
        study.screen([a, b], [], set())
        for key, value in [('recipient', 'Acme'), ('url', 'https://example.org/a#2'),
                           ('project', 'case1')]:
            with self.assertRaises(ValueError):
                study.screen([a, {**b, key: value}], [], set())

    def test_published_counts(self):
        study.verify()
        data = json.loads((study.REPORT / 'results.json').read_text())
        self.assertEqual(data['lock_sha256'], study.LOCK)
        self.assertEqual(sum(f['questions'] for f in data['families'].values()), 20)
        for m, stats in data['full'].items():
            hits = stats['hits_at_5']
            self.assertEqual(hits, sum(f['hits_at_5'][m] for f in data['families'].values()))
            self.assertEqual(hits, data['covered']['hits_at_5'][m])
            change = data['wording'][m]
            self.assertEqual(hits + change['wins'] - change['losses'], data['probes'][m]['hits_at_5'])
            if m != 'neural':
                d = data['vs_neural'][m]
                self.assertEqual(hits + d['wins'] - d['losses'], data['full']['neural']['hits_at_5'])

    @unittest.skipUnless((study.prep.PARENT / 'maestri.jsonl').is_file()
                         and (study.prep.LOCAL / 'train_wordings.jsonl').is_file()
                         and (study.ref.ENCODER / 'model.safetensors').is_file()
                         and (study.ROOT / 'data/005/evidence.json').is_file()
                         and study.ref.SOURCE.is_file(), 'Local studies and MiniLM required')
    def test_replay_and_checkpoint(self):
        report = study.REPORT
        with TemporaryDirectory() as tmp, patch.object(study, 'LOCAL', Path(tmp) / 'local'), \
                patch.object(study, 'REPORT', Path(tmp)):
            for file in ('cases.json', 'lock.json'):
                shutil.copy(report / file, tmp)
            study.run()
            self.assertEqual((Path(tmp) / 'results.json').read_bytes(),
                             (report / 'results.json').read_bytes())
            state = torch.load(study.LOCAL / 'ranker.pt', weights_only=True)
            self.assertEqual(state['lock'], study.LOCK)
            bank = state['bank']
            self.assertEqual(len(bank['training_keys']), 208)
            with (study.LOCAL / 'Circular-008-comparison.csv').open(encoding='utf-8-sig') as f:
                comparisons = list(csv.DictReader(f))
            self.assertEqual(len({(r['ID'], r['Method']) for r in comparisons}), 160)
            # Reconstruct all predictions from the serialized weights and query text alone.
            encoder = study.ref.load_encoder(study.ref.ENCODER)
            results = json.loads((study.LOCAL / 'predictions.json').read_text())
            for cohort in results.values():
                names = [row['material'] for row in cohort]
                embedded = study.ref.embed(names, *encoder)
                x = torch.stack([embedded[n] for n in names])
                orders = model.predict(names, x, bank, state['fitted'])
                for key, output in orders.items():
                    self.assertEqual(output, [row[key] for row in cohort])
                    self.assertTrue(all(len(set(labels)) == 5 for labels in output))
