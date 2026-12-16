import csv
import hashlib
import tempfile
import unittest
from pathlib import Path
from scripts.prepare004 import extract


class Prepare004Tests(unittest.TestCase):
    def test_filter_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp) / 'in.csv', Path(tmp) / 'out.csv'
            source.write_text('Supplier,Accepter,Transaction,Attribute,location\nA,B,C,bY-PrOduCt,D\nNA,B,C,By-product,D\nA,B,C,Product,D\n', encoding='utf-8')
            extract(source, output, hashlib.sha256(source.read_bytes()).hexdigest())
            with output.open(newline='', encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual((rows[0]['source_row'], rows[0]['source_line']), ('2', '2'))
            self.assertEqual(rows[0]['evidence_type'], 'research_case_only')

    def test_creates_output_directory_and_rejects_source_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'in.csv'
            source.write_text('Supplier,Accepter,Transaction,Attribute,location\nA,B,C,By-product,D\n', encoding='utf-8')
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            output = Path(tmp) / 'nested' / 'out.csv'
            extract(source, output, digest)
            self.assertTrue(output.exists())
            before = source.read_bytes()
            with self.assertRaises(ValueError):
                extract(source, source, digest)
            self.assertEqual(source.read_bytes(), before)

    def test_rejects_unpinned_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'in.csv'
            source.write_text('wrong', encoding='utf-8')
            with self.assertRaises(ValueError):
                extract(source, Path(tmp) / 'out.csv')


if __name__ == '__main__':
    unittest.main()
