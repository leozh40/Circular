import csv
import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from scripts.tri006b import HEADERS, MEMBER
from scripts.tri006c import extract


class TriTest(unittest.TestCase):
    def archive(self, rows, bad_header=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / 'x.zip'
        header = [f'{i}. {HEADERS.get(i, "FIELD")}' for i in range(1, 199)] + ['20241231']
        if bad_header:
            header[1] = 'bad'
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, delimiter='\t', quoting=csv.QUOTE_NONE)
        writer.writerow(header)
        writer.writerows(rows)
        with ZipFile(path, 'w') as z:
            z.writestr(MEMBER, stream.getvalue())
        return path

    def row(self, reporter='abc', receiver='TXD123456789', chemical='Acetone', unit='pounds'):
        row = [''] * 199
        row[1], row[104], row[5], row[11], row[40], row[105] = reporter, receiver, chemical, unit, '2024', '7'
        return row

    def test_rejects_undecodable_reporter(self):
        # The fixture writes UTF-8. This character introduces byte 0x81, invalid in cp1252.
        with self.assertRaises(UnicodeDecodeError):
            extract(self.archive([self.row(reporter='XÁ')]), lambda row: None)

    def test_exclusions_and_records(self):
        rows = [self.row(), self.row(reporter=''), self.row(receiver='bad'), self.row(chemical=''), self.row(unit='kg'), self.row()]
        records = []
        counts = extract(self.archive(rows), records.append)
        self.assertEqual(counts, {'input_rows': 6, 'emitted_rows': 2, 'excluded_reporter': 1, 'excluded_receiver': 1, 'excluded_chemical': 1, 'excluded_unit': 1, 'distinct_pairs': 1})
        self.assertEqual(records[0], {'source_row': 1, 'origin_id': 'ABC', 'destination_id': 'TXD123456789', 'material': 'Acetone', 'unit': 'POUNDS', 'sequence': '7'})
        self.assertEqual(records[1]['source_row'], 6)

    def test_schema_validation(self):
        with self.assertRaises(ValueError):
            extract(self.archive([], True), lambda _: None)
        with self.assertRaises(ValueError):
            extract(self.archive([['bad']]), lambda _: None)
