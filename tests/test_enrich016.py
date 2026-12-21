import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import enrich016 as data


class EnrichmentTests(unittest.TestCase):
    def test_blind_features(self):
        row = dict(material='timber', project='A', activities=['paint'], records=['x'])
        other = dict(row, project='B', activities=['steel'])
        evidence = [dict(id='x', original='clean timber', status='accepted', note='PVC')]
        a, b = data.enrich([row, other], evidence)[0]
        self.assertEqual(a, b)
        self.assertFalse(a['contamination'])
        self.assertEqual(set(a), set(data.RULES))
        with self.assertRaises(ValueError):
            data.enrich([row], [dict(evidence[0], status='reserved')])
        with self.assertRaises(ValueError):
            data.enrich([row, row], evidence)

    def test_reviewed_fields_only(self):
        features, spans, _ = data.describe('gypsum board', {'b4082': 'clean gypsum panel scrap'})
        self.assertEqual(features['contamination'], ['reported_clean'])
        self.assertEqual([s['span'] for s in spans if s['source'] == 'b4082'], ['clean'])

    @unittest.skipUnless((data.SOURCE / 'train.jsonl').exists(), 'local 009D exports required')
    def test_locked_replay(self):
        with TemporaryDirectory() as tmp:
            expected = json.loads((data.REPORT / 'results.json').read_text())
            self.assertEqual(data.run(Path(tmp)), expected)
            bank = data.rows(data.pinned('train'))
            originals = {r['id']: r['original'] for r in data.rows(data.pinned('ledger'))
                         if r['status'] == 'accepted'}
            for record in data.rows(Path(tmp) / 'provenance.jsonl'):
                row = bank[record['index']]
                for e in record['evidence']:
                    text = row['material'] if e['source'] == 'material' else originals[e['source']]
                    self.assertEqual(e['span'], text[e['start']:e['end']])
