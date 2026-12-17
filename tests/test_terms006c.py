import csv
import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.terms006c import extract


class TermsTest(unittest.TestCase):
    def archive(self, rows, fields=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / 'labels.zip'
        out = io.StringIO(newline='')
        writer = csv.writer(out)
        writer.writerow(fields or ['token_canon', 'feedstock_item_representative', 'curated_material_status', 'n_rows_merged'])
        writer.writerows(rows)
        with ZipFile(path, 'w') as z:
            z.writestr('nested/global__unique_items_dictionary_labeling_all_technologies.csv', out.getvalue())
        return path

    def test_filter_and_preserve(self):
        path = self.archive([['apple', 'Apple peel', 'waste', '2'], ['x', 'X', 'other', '1'], ['?', 'unknown', 'waste', '1'], ['y', 'Y', 'renewable_by_product', '0']])
        records = []
        counts = extract(path, records.append)
        self.assertEqual(records, [{'source_row': 1, 'key': 'apple', 'material': 'Apple peel', 'status': 'waste', 'members': 2}])
        self.assertEqual(counts, {'input_rows': 4, 'emitted_rows': 1, 'excluded_status': 1, 'excluded_placeholder': 1, 'excluded_members': 1})

    def test_duplicate_and_missing_fields(self):
        with self.assertRaises(ValueError):
            extract(self.archive([['x', 'X', 'waste', '1'], ['x', 'X', 'other', '1']]), lambda _: None)
        with self.assertRaises(ValueError):
            extract(self.archive([], ['wrong']), lambda _: None)
