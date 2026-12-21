from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

from scripts import expand009b as study, compare009b as comparison


def candidate(key='new', **changes):
    return {**dict(id=key, project='Harbour', supplier='Surplus Mill', recipient='Test Papers',
                   locator='1', url='https://example.org/ledger', other_parties='',
                   original='bundles', material='old paper', activity='paper mill',
                   evidence_type='reported', note='The mill produced paper.'), **changes}


class BatchTwo(unittest.TestCase):
    def test_parent_overlap_in_either_direction(self):
        links = study.read(study.REPORT / 'ownership.csv')
        for name, prior in [('SARVAL', 'Devro'), ('ReFood', 'SARVAL'),
                            ('USG', 'Knauf'), ('Knauf', 'USG')]:
            old = [dict(id='test', supplier=prior)]
            fresh = [candidate(recipient=name),
                     candidate('other', project='Other', url='https://example.org/different')]
            _, added, decisions, _ = study.merge([], fresh, old, set(), links)
            self.assertEqual(added, [])
            self.assertTrue(all(r['prior_ids'] == ['test'] for r in decisions))
            self.assertFalse(fresh[0]['other_parties'])

    def test_existing_rows_never_count_twice(self):
        previous = [candidate('a')]
        _, added, decisions, ledger = study.merge(previous, previous * 2, [], set(), [])
        self.assertEqual((added, decisions, len(ledger)), ([], [], 1))
        with self.assertRaisesRegex(ValueError, 'Earlier group'):
            study.merge(previous, [candidate('b', original='old newspapers')], [], set(), [])
        with self.assertRaisesRegex(ValueError, 'Earlier review'):
            study.merge(previous, [candidate('b', supplier='Old Bank')],
                        [dict(id='held', recipient='Old Bank')], set(), [])

    def test_group_support(self):
        rows = [candidate('a'), candidate('b', material='waste board'),
                candidate('c', project='Second site')]
        _, questions, _, _ = study.merge([], rows, [], set(), [])
        self.assertEqual(study.support(questions)['paper mill'],
                         dict(examples=3, projects=2, groups=1))

    def test_live_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            report = study.run(path)
            self.assertEqual(report, study.first.ref.read_json(study.REPORT / 'results.json'))
            def read(name):
                return [json.loads(v) for v in (path / (name + '.jsonl')).read_text().splitlines()]
            previous, combined = read('previous'), read('train')
            self.assertEqual(previous + read('accepted'), combined)
            self.assertEqual(len(combined), 398)
            self.assertEqual(report['evaluation_total'], 180)
            self.assertEqual(sum(report['dispositions'].values()) + report['repeated_ids'],
                             report['raw_rows'])
            self.assertEqual(report['dispositions']['accepted'], report['duplicate_links'] +
                             report['additional_destinations'] + report['additions']['examples'])
            ids = Counter(r['id'] for r in read('batch02') if r['status'] == 'accepted')
            self.assertEqual(Counter(i for q in read('accepted') for i in q['records']), ids)
            self.assertEqual(ids.keys() & {r['id'] for r in read('excluded') + read('review')}, set())
            self.assertEqual(sum(v['after']['examples'] for v in report['coverage'].values()),
                             report['combined']['links'])

    def test_comparison(self):
        result = study.first.ref.read_json(study.REPORT / 'comparison.json')
        audit = study.first.ref.read_json(study.REPORT / 'results.json')
        self.assertEqual(result['train_sha256'], audit['local_sha256']['train'])
        self.assertEqual(result['training'], dict(original=232, previous=289, full=398,
                                                  reduced=262, reduced_plus_batch=371))
        for arm in ('scores', 'cumulative', 'sensitivity'):
            scores = result[arm]
            for method in comparison.replay.base.METHODS:
                total = scores['all'][method]
                self.assertEqual(total['gains'] - total['losses'], total['top5'][1]-total['top5'][0])
                for metric in ('first', 'top5'):
                    self.assertEqual(total[metric], [sum(scores[k][method][metric][side]
                                                          for k in audit['evaluation']) for side in (0, 1)])
        path = study.LOCAL / 'predictions.json'
        if path.exists():
            self.assertEqual(study.sha(path), result['predictions_sha256'])
            frozen = study.first.ref.read_json(study.first.REPORT / 'comparison.json')
            for key, value in comparison.summarize(study.first.ref.read_json(path), frozen).items():
                self.assertEqual(result[key], value)
