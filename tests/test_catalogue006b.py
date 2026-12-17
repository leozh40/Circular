import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('catalogue006b', Path(__file__).resolve().parents[1] / 'scripts/catalogue006b.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def record(**changes):
    row = {field: 'example' for field in module.FIELDS}
    row.update(role='exchange', url='https://example.com/a', resource='')
    row.update(changes)
    return row


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        (self.base / 'regions').mkdir()
        self.addCleanup(self.tmp.cleanup)

    def write(self, rows):
        (self.base / 'regions' / 'region.json').write_text(json.dumps(rows), encoding='utf-8')

    def test_export_and_formula_safety(self):
        self.write([record(name='=SUM(1,2)', evidence='  +cmd')])
        module.export(self.base)
        with (self.base / 'sources.csv').open(encoding='utf-8', newline='') as f:
            row = next(csv.DictReader(f))
        self.assertEqual(row['region'], 'region')
        self.assertEqual(row['name'], "'=SUM(1,2)")
        self.assertEqual(row['evidence'], "'  +cmd")

    def test_reject_invalid_rows(self):
        for row in [record(role='other'), record(url='https://'), record(resource='bad'), record(name=''), {'name': 'x'}, 4]:
            with self.subTest(row=row):
                self.write([row])
                with self.assertRaises(ValueError):
                    module.load_records(self.base / 'regions')

    def test_reject_credentials_in_public_links(self):
        for url in ('https://user:pass@example.org', 'https://example.org/?api%5FKey=example',
                    'https://example.org/?access-token=example'):
            self.assertFalse(module.valid_url(url))
        self.assertTrue(module.valid_url('https://example.org/?year=2025'))

    def test_reject_duplicates(self):
        for second in [record(url='https://example.com/b'), record(name='another')]:
            self.write([record(), second])
            with self.assertRaises(ValueError):
                module.load_records(self.base / 'regions')


if __name__ == '__main__':
    unittest.main()
