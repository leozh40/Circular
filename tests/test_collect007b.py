import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import collect007b as collect, sources007b as src


class CollectionTests(unittest.TestCase):
    def test_snapshot(self):
        files = json.loads((src.REPORT / 'inputs.json').read_text())
        self.assertEqual(set(files), {
            *('experiments/007b_collection/' + key + '.csv' for key in collect.BATCHES),
            *('experiments/' + key + '.json' for key in collect.PRIOR)})
        for name, digest in files.items():
            self.assertEqual(src.sha(src.ROOT / name), digest)
        rows = collect.annotations()
        self.assertEqual(len(rows), 177)
        self.assertEqual(collect.counts(rows, 'scope'), {'reported_use': 152, 'route_only': 25})
        self.assertFalse(any(r['country'] == 'JP' for r in rows))

    def test_status_and_missing_fields(self):
        row = dict(V='Implemented', M='No', I='ash', G='brick maker', S='raw material')
        self.assertEqual(src.case_flags(row, True), [])
        self.assertIn('unresolved_source_pair', src.case_flags(row, False))
        for fields in [dict(V='Planned'), dict(V='Under feasibility study'),
                       dict(G='ND'), dict(S='NA'), dict(M='Yes'), dict(M='ND')]:
            self.assertTrue(src.case_flags(dict(row, **fields), True))

    def test_never_overwrite_wrong_release(self):
        with TemporaryDirectory() as folder, patch.object(src, 'LOCAL', Path(folder)):
            path = Path(folder, 'maestri.xlsx')
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                src.pinned('maestri', True)
            self.assertEqual(path.read_bytes(), b'changed')

    def test_project_hold_and_grouping(self):
        def row(i, project, *flags):
            return dict(id=i, project=project, flags=list(flags), material='wood', activity='reuse')
        items = [row(1, 'A', 'prior_source_or_party'), row(2, 'A'),
                 row(3, 'B'), row(4, 'B'), row(5, 'B', 'route_only'),
                 row(6, 'C', 'not_implemented'), row(7, 'D', 'reserved_country')]
        self.assertEqual([r['records'] for r in collect.queue(items)], [[3, 4]])
        self.assertEqual(items[1]['flags'], ['project_hold'])

    def test_lmop_multisite(self):
        project = dict(B='1; 2', C='sites', D='CA', G='5', H='Operational', J='Direct', K='Boiler')
        with patch.object(src, 'sheet', side_effect=[{2: dict(A='2', B='1')}, {2: project}]):
            rows, stats = src.gas(None)
            self.assertEqual((len(rows), stats['landfills'], stats['multiple_landfills']), (1, 2, 1))
            self.assertEqual(stats['end_user_field_present'], 0)
        with patch.object(src, 'sheet', side_effect=[{2: {}}, {2: project, 3: project}]):
            with self.assertRaises(ValueError):
                src.gas(None)

    @unittest.skipUnless(all((src.LOCAL / (k+'.xlsx')).exists() for k in src.RELEASES)
                         and (src.ROOT / 'data/005/evidence.json').exists(), 'Local releases needed')
    def test_full_replay(self):
        with TemporaryDirectory() as folder, patch.object(collect, 'LOCAL', Path(folder)):
            expected = json.loads((src.REPORT / 'results.json').read_text())
            self.assertEqual(collect.run(), expected)
            out = Path(folder, 'review')
            with (out / 'Circular-007B-review.csv').open(encoding='utf-8-sig') as stream:
                rows = list(csv.DictReader(stream))
            ids = [i for r in rows for i in r['record_ids'].split(' | ')]
            records = [json.loads(line) for stem in ('maestri', 'annotations')
                       for line in (out / (stem+'.jsonl')).read_text().splitlines()]
            self.assertEqual(len(rows), expected['review']['groups'])
            self.assertCountEqual(ids, [r['id'] for r in records if not r['flags']])
            self.assertTrue(all(r['source'].startswith('http') and r['country'] != 'JP' for r in rows))
            self.assertTrue(all(r['flags'] for r in records if r.get('status', 'Implemented') != 'Implemented'
                                or r.get('scope') == 'route_only' or r.get('hazard') == 'Yes'))
