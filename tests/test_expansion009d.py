from collections import Counter
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts import expand009d as data, compare009d as comparison


class FourthBatch(unittest.TestCase):
    def test_group_reserve_is_stable_and_blocks_later_reimports(self):
        sample = data.second.read(data.REPORT / 'batch04.csv')[0]
        a = dict(sample, id='one', url='https://example.org/source', project='First site')
        b = dict(a, id='two', project='Another site', recipient='Maker B')
        c = dict(b, id='three', project='Third site', url='https://example.org/second')
        ledger, train, test = data.split([a, b, c], [], set(), [])
        self.assertEqual((ledger, train, test), data.split([c, b, a, b], [], set(), []))
        self.assertEqual(sorted(map(len, (train, test))), [0, 3])
        self.assertEqual(len({q['component'] for q in train+test}), 1)
        with self.assertRaisesRegex(ValueError, 'historical record'):
            data.split([a], ledger, set(), [])
        future = dict(c, id='four', project='New name', url='https://example.org/future')
        records, extra, reserve = data.split([future], ledger, set(), [])
        self.assertEqual((extra, reserve), ([], []))
        self.assertEqual(records[0]['status'], 'overlap')

    def test_audit_and_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            audit = data.run(path)
            self.assertEqual(audit, data.first.ref.read_json(data.REPORT / 'results.json'))
            def read(name):
                return data.read_lines(path / (name + '.jsonl'))
            train, reserve, accepted = read('train'), read('reserve'), read('accepted')
            self.assertEqual(read('previous') + accepted, train)
            self.assertEqual((len(train), len(reserve), len(accepted)), (612, 28, 103))
            self.assertEqual(data.sha(path / 'previous.jsonl'),
                             data.first.ref.read_json(data.third.REPORT / 'results.json')['local_sha256']['train'])
            self.assertEqual({q['component'] for q in train} & {q['component'] for q in reserve}, set())
            rows = read('batch04')
            self.assertEqual(Counter(r['status'] for r in rows), audit['dispositions'])
            self.assertEqual(len(rows) + audit['repeated_ids'], audit['raw_rows'])
            self.assertEqual(next(r for r in rows if r['recipient']=='Ecopneus')['prior_ids'],
                             ['b2P22', 'b2P23'])
            support = data.second.support(train)
            self.assertEqual(support, {k: v['after'] for k, v in audit['coverage'].items()})
            by_id = {r['id']: r for r in rows}
            for status, questions in [('accepted', accepted), ('reserved', reserve)]:
                self.assertEqual(Counter(r['id'] for r in rows if r['status']==status),
                                 Counter(i for q in questions for i in q['records']))
                for group in {q['component'] for q in questions}:
                    key = min(data.first.document(by_id[i]['url']) for q in questions
                              if q['component']==group for i in q['records'])
                    self.assertEqual(int.from_bytes(hashlib.sha256(key.encode()).digest(), 'big') % 5 == 0,
                                     status == 'reserved')
            def identities(records):
                return {key for r in records for key in data.first.keys(r)}
            self.assertFalse(identities(r for r in rows if r['status']=='reserved') &
                             identities(r for r in read('ledger') if r['status']=='accepted'))
            self.assertEqual(sum(r['status'] in ('accepted','reserved') for r in rows),
                             len(reserve)+len(accepted)+audit['duplicate_links']+audit['additional_destinations'])

    def test_same_benchmark(self):
        result = data.first.ref.read_json(data.REPORT / 'comparison.json')
        audit = data.first.ref.read_json(data.REPORT / 'results.json')
        self.assertEqual(result['training'], dict(original=232, previous=509, full=612))
        self.assertEqual(result['train_sha256'], audit['local_sha256']['train'])
        self.assertEqual(audit['evaluation_total'], 180)
        for arm in ('scores', 'cumulative'):
            check = result[arm]
            self.assertEqual(check['all']['n'], 180)
            for method in comparison.replay.base.METHODS:
                s = check['all'][method]
                self.assertEqual(s['gains']-s['losses'], s['top5'][1]-s['top5'][0])
                for metric in ('first', 'top5'):
                    for parts in (audit['evaluation'], check.keys()-audit['evaluation'].keys()-{'all'}):
                        self.assertEqual(s[metric], [sum(check[k][method][metric][i]
                                                        for k in parts) for i in (0, 1)])
        path = data.LOCAL / 'predictions.json'
        if path.exists():
            self.assertEqual(data.sha(path), result['predictions_sha256'])
            predictions = data.first.ref.read_json(path)
            self.assertEqual(set(predictions), {'original', 'previous', 'full'})
            for k, v in comparison.summarize(predictions).items():
                self.assertEqual(result[k], v)

    def test_exploratory_sampling(self):
        from scripts import sensitivity009d as probe
        q = [dict(project='A', material='one', activities=['x', 'y']),
             dict(project='A', material='two', activities=['x']),
             dict(project='B', material='one', activities=['x'])]
        def pairs(bank):
            return {(r['project'], a) for r in bank for a in r['activities']}
        for order in range(3):
            selected = probe.sample(q, order)
            self.assertEqual(pairs(selected), pairs(q))
            self.assertEqual(selected, probe.sample(list(reversed(q)), order))
            self.assertIn(q[0], selected)
        results = data.first.ref.read_json(data.REPORT / 'sensitivity.json')
        self.assertEqual(results['plan'], data.sha(data.REPORT / 'sensitivity.md'))
        self.assertEqual([r['order'] for r in results['runs']], [0, 1, 2])
        path = data.LOCAL / 'accepted.jsonl'
        if path.exists():
            extra = data.read_lines(path)
            for run in results['runs']:
                bank = probe.sample(extra, run['order'])
                self.assertEqual(pairs(bank), pairs(extra))
                self.assertEqual(run['selected'], [q['records'] for q in bank])
                self.assertEqual(run['training'], 509 + len(bank))
