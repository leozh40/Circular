import tempfile
import unittest
from pathlib import Path

from scripts.split import bucket, load_split, normalize, split_rows


class SplitTests(unittest.TestCase):
    def test_javascript_whitespace_and_code_point_hash(self):
        self.assertEqual(normalize("\ufeffFOO\u00a0\tBAR\u3000"), "foo bar")
        self.assertEqual(normalize("FOO\u0085BAR"), "foo\u0085bar")
        self.assertEqual(bucket("a🧪"), 0)

    def test_reserved_dois_grouping_and_row_level_filtering(self):
        rows = [
            ("a", "reserved", "10.1/test_chunk1"),
            (" F ", "  Dev\tOutput ", "10.1/dev_chunk1"),
            ("f", "dev output", "10.1/dev_chunk2"),
            ("f", "second", "10.1/dev_chunk3"),
            ("b", "remove by test DOI", "10.1/free, 10.1/test_chunk2"),
            ("b", "remove by dev DOI", "10.1/dev_chunk4"),
            (" B ", "keep", "https://example.org, 10.1/clean"),
            ("b", " keep ", "10.1/clean"),
            ("c", "remove invalid reference", "https://doi.org/10.1/clean"),
            ("d", "remove missing whitespace", "no reference,10.1/clean"),
            ("e", "  ", "10.1/clean"),
        ]
        train, dev = split_rows(
            dict(waste=waste, transformed_resource=output, reference=ref)
            for waste, output, ref in rows
        )
        self.assertEqual(train, {"b": {"keep"}})
        self.assertEqual(dev, {"f": {"dev output", "second"}})

    def test_checksum_is_validated_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "w2r.json"
            path.write_bytes(b"invalid JSON")
            with self.assertRaisesRegex(ValueError, "Source version changed"):
                load_split(str(path))

    def test_pinned_dataset(self):
        path = Path(__file__).resolve().parents[1] / "data" / "w2r.json"
        if not path.is_file():
            self.skipTest("The pinned W2RKG dataset is downloaded separately")
        train, dev = load_split(path)
        self.assertEqual((len(train), len(dev)), (991, 700))
        self.assertFalse(train.keys() & dev.keys())
        train_outputs = set().union(*train.values())
        self.assertEqual(sum(bool(outputs & train_outputs) for outputs in dev.values()), 606)


if __name__ == "__main__":
    unittest.main()
