import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import prepare007c as prep


def sample(project, supplier, recipient, url, role='feedstock'):
    r = dict(project=project, supplier=supplier, recipient=recipient, url=url,
             role=role, reason='', material='sawdust', activity='paper mill')
    r['keys'] = prep.identifiers(r)
    return r


class Preparation(unittest.TestCase):
    def test_inputs(self):
        result = json.loads((prep.REPORT / 'results.json').read_text())
        for path, checksum in result['inputs'].items():
            self.assertEqual(prep.sha(prep.ROOT / path), checksum)
        with (prep.REPORT / 'review.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([int(r['group']) for r in rows], list(range(1, 195)))
        self.assertTrue(all(r['reason'].strip() for r in rows if r['role'] == 'hold'))

    def test_linkage_across_roles_and_held_rows(self):
        a = sample('A', 'unnamed', 'Kurtz Bros.', 'https://example.org/1')
        b = sample('B', 'Kurtz Brothers', 'Third', 'https://example.org/2#page=10', 'hold')
        c = sample('C', 'ND', 'unnamed', 'https://example.org/2#page=11')
        d = sample('D', 'ND', 'unnamed', 'https://example.org/3')
        prep.split([a, b, c, d], set())
        self.assertEqual(a['component'], c['component'])
        self.assertNotEqual(c['component'], d['component'])
        self.assertEqual(b['split'], 'hold')
        prep.split([a, b, c, d], {('party', 'third')})
        self.assertEqual([r['split'] for r in (a,b,c)], ['hold'] * 3)

    def test_order_independent_split(self):
        rows = [sample(str(i), 'ND', 'unnamed', f'https://example.org/{i}') for i in range(13)]
        a = {r['project']: r['split'] for r in prep.split(rows, set())}
        b = {r['project']: r['split'] for r in prep.split(rows[::-1], set())}
        self.assertEqual(a, b)
        self.assertEqual(Counter(a.values()), {'train': 9, 'test': 4})

    def test_keep_targets_together(self):
        r = dict(project='P', material='wood', component='x', split='train',
                 role='reuse', group=1, activity='flooring', records=['a'])
        rows = [r, dict(r, group=2, activity='furniture', records=['b']),
                dict(r, group=3, role='fuel', activity='heating')]
        q, = prep.questions(rows, 'train')
        self.assertEqual(q['activities'], ['flooring', 'furniture'])
        self.assertEqual(prep.coverage([q], {'furniture'}), 1)
        self.assertEqual(prep.coverage([q], {'heating'}), 0)

    def test_collisions_fail_closed(self):
        train = [dict(material='one'), dict(material='two')]
        for name, alt in [('one', 'two'), ('one', 'old'), ('one', 'TEST'), ('test', 'new'),
                          ('two', ''), ('unknown', 'new')]:
            with self.assertRaises(ValueError):
                prep.augment(train, {'test'}, {'old'}, [dict(material=name, variant=alt)])
        with self.assertRaises(ValueError):
            prep.augment(train, set(), set(), [dict(material=k, variant='common') for k in ('one','two')])

    @unittest.skipUnless((prep.PARENT / 'Circular-007B-review.csv').is_file()
                         and (prep.ROOT / 'data/005/evidence.json').is_file()
                         and (prep.ROOT / 'data/external/isdata/byproduct_candidates.csv').is_file(),
                         'Local 007B and historical data required')
    def test_offline_replay(self):
        with TemporaryDirectory() as tmp, patch.object(prep, 'LOCAL', Path(tmp)):
            actual = prep.run()
            self.assertEqual(actual, json.loads((prep.REPORT / 'results.json').read_text()))

            def read(stem):
                return [json.loads(line) for line in (Path(tmp) / (stem+'.jsonl')).read_text().splitlines()]

            train, test = read('train'), read('test')
            for key in ('component', 'project'):
                self.assertTrue({r[key] for r in train}.isdisjoint(r[key] for r in test))
            groups = [i for r in train + test for i in r['groups']]
            groups.extend(r['group'] for r in read('auxiliary') + read('hold'))
            self.assertCountEqual(groups, range(1, 195))
            weights = defaultdict(float)
            reserved = {r['material'] for r in test} | prep.prior_test()[1]
            for row in read('train_wordings'):
                weights[tuple(row['groups'])] += row['weight']
                if row['synthetic']:
                    self.assertNotIn(row['text'], reserved)
                    self.assertNotIn(row['material'], reserved)
            self.assertEqual(len(weights), len(train))
            for weight in weights.values():
                self.assertAlmostEqual(weight, 1.0)
            self.assertEqual(len(read('coverage')), len(test))
            self.assertEqual(sum(bool(r['available_after']) for r in read('coverage')), 16)
