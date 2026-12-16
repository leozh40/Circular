from collections import Counter
import csv
from pathlib import Path
import unittest

from scripts.sample003 import FIELDS, STRATA, sample_pairs, spreadsheet_text
from scripts.split003 import _load_rows, load_split


class Sample003Tests(unittest.TestCase):
    def test_samples_training_pairs_and_uses_retained_process_excerpt(self):
        rows = [
            ("a", "test output", "10.1/test_chunk1", "test process"),
            ("f", "dev output", "10.1/dev", "dev process"),
            ("b", "single", "10.1/test_chunk2", "purged process"),
            ("B ", "SINGLE", "10.1/clean_chunk1", "clean  process"),
            ("b", "multiple", "10.1/clean_chunk1", "x" * 150),
            ("c", "multiple", "10.1/clean_chunk2", "x" * 150),
        ]
        rows = [
            dict(waste=waste, transformed_resource=product, reference=ref, transforming_process=process)
            for waste, product, ref, process in rows
        ]
        sample, populations = sample_pairs(rows, per_stratum=1)
        self.assertEqual(populations, dict(zip(STRATA, (1, 2))))
        self.assertEqual(sample[0], ("003-001", STRATA[0], "b", "single", "clean process"))
        self.assertEqual(sample[1][3:], ("multiple", "x" * 120))
        self.assertEqual(sample_pairs(rows, per_stratum=1), (sample, populations))

    def test_excel_formula_starters_are_escaped(self):
        for value in ("=1+1", "+10", "-10", "@SUM(1)", " ＋10", "\tplain", "\rplain", "\nplain"):
            with self.subTest(value=value):
                self.assertEqual(spreadsheet_text(value), "'" + value)
        self.assertEqual(spreadsheet_text("copper + zinc"), "copper + zinc")

    def test_pinned_sample(self):
        data = Path(__file__).resolve().parents[1] / "data"
        source = data / "w2r.json"
        if not source.is_file():
            self.skipTest("The pinned W2RKG dataset is downloaded separately")
        sample, populations = sample_pairs(_load_rows(source))
        train, _ = load_split(source)
        frequencies = Counter(output for outputs in train.values() for output in outputs)
        self.assertEqual(populations, dict(zip(STRATA, (833, 4421))))
        self.assertEqual(Counter(row[1] for row in sample), dict(zip(STRATA, (50, 50))))
        self.assertEqual(len({(row[2], row[3]) for row in sample}), 100)
        for _, stratum, waste, output, excerpt in sample:
            self.assertIn(output, train[waste])
            self.assertEqual(frequencies[output] == 1, stratum == STRATA[0])
            self.assertLessEqual(len(excerpt), 120)
        exported = data / "003_review.csv"
        if exported.is_file():
            with exported.open(encoding="utf-8", newline="") as contents:
                self.assertEqual(list(csv.reader(contents)), [list(FIELDS), *map(list, sample)])


if __name__ == "__main__":
    unittest.main()
