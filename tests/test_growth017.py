import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import check017, grow017 as growth


class GrowthTests(unittest.TestCase):
    def test_partial_check(self):
        counts = check017.run()
        self.assertEqual(counts, json.loads((growth.B / 'preflight.json').read_text()))
        self.assertEqual(counts['raw'], counts['ids'])
        self.assertIn('ff027', counts['matches'])
        for path in check017.CANDIDATES:
            for row in check017.read(growth.B / path):
                growth.base.first.validate(row)

    @unittest.skipUnless((growth.data.SOURCE / 'ledger.jsonl').exists(), 'local history required')
    def test_end_to_end(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = growth.run('017b', root)
            original = growth.data.pinned('train').read_bytes()
            a, b = root / '017a', root / '017b'
            self.assertTrue((a / 'train.jsonl').read_bytes().startswith(original))
            self.assertTrue((b / 'train.jsonl').read_bytes().startswith((a / 'train.jsonl').read_bytes()))
            read = growth.data.rows
            self.assertEqual(len(read(a / 'train.jsonl')), 690)
            bank = read(b / 'train.jsonl')
            self.assertEqual(len(read(b / 'features.jsonl')), len(bank))
            self.assertEqual(len(bank), result['combined']['examples'])
            reserved = read(a / 'new_reserve.jsonl') + read(b / 'new_reserve.jsonl')
            self.assertFalse({r['component'] for r in bank} & {r['component'] for r in reserved})
            used = {key for r in bank for key in r.get('records', [])}
            checks = check017.run()
            self.assertFalse(used.intersection(checks['matches'] + checks['uncertain']))
            decisions = {r['id']: r['status'] for r in read(b / 'ledger.jsonl')}
            self.assertEqual(len(growth.PRODUCT_ONLY), 5)
            self.assertTrue(all(decisions[x] == 'review' for x in growth.PRODUCT_ONLY))
            self.assertEqual(len(bank), 733)
            survey = [r for r in bank if any(i.startswith('apc') for i in r.get('records', []))]
            self.assertEqual(len(survey), 8)
            self.assertEqual(len({r['component'] for r in survey}), 1)
            self.assertEqual(result, growth.run('017b', root))
