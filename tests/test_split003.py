import json
from pathlib import Path
import tempfile
import unittest

from scripts.split import SOURCE_SHA256, load_split as load_original_split
from scripts.split003 import family, load_split, split_rows


class Split003Tests(unittest.TestCase):
    def test_family_keeps_material_qualifiers_and_nonword_names(self):
        self.assertEqual(family("ＷＯＯＤ—Scraps"), family("wood scrap"))
        self.assertEqual(
            family("Titanium dioxide production residues"),
            family(" titanium-dioxide production WASTE "),
        )
        self.assertNotEqual(family("metal residues"), family("wood residues"))
        self.assertNotEqual(family("coal fly ash"), family("fly ash"))
        self.assertNotEqual(family("!!!"), family("???"))

    def test_purges_original_papers_and_families(self):
        rows = [
            ("a", "reserved output", "10.1/test_chunk1"),
            ("wood-scrap", "reserved wood output", "10.1/wood"),
            ("wood-scraps", "dev alias", "10.1/dev-alias"),
            ("wood scraps", "train alias of test", "10.1/train-alias1"),
            ("f", "removed edge", "10.1/clean, 10.1/test_chunk2"),
            ("f", "removed edge", "10.1/another-clean"),
            ("f", "Retained DEV\tOutput", "10.1/dev"),
            ("rice husk", "fully filtered dev input", "10.1/test_chunk3"),
            ("rice husks", "train alias of discarded dev", "10.1/train-alias2"),
            ("b", "filtered by test DOI", "10.1/test_chunk4"),
            ("b", "filtered by retained dev DOI", "10.1/dev_chunk1"),
            ("b", "filtered by excluded dev alias DOI", "10.1/dev-alias_chunk2"),
            ("b", "filtered by another occurrence on removed edge", "10.1/another-clean"),
            (" B ", "Retained  Train", "10.1/train"),
        ]
        train, dev, audit = split_rows(
            dict(waste=waste, transformed_resource=product, reference=ref)
            for waste, product, ref in rows
        )
        self.assertEqual(train, {"b": {"retained train"}})
        self.assertEqual(dev, {"f": {"retained dev output"}})
        self.assertEqual(audit["overlap_before"]["dev_test"], {"paper_ids": 1, "families": 1})
        self.assertEqual(audit["attrition"]["dev_paper_purge"]["rows"], 3)
        self.assertEqual(audit["attrition"]["dev_paper_purge"]["edges"], 2)
        self.assertTrue(all(count == 0 for pair in audit["overlap_after"].values() for count in pair.values()))
        self.assertNotIn("reserved output", json.dumps(audit))

    def test_checksum_is_validated_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "w2r.json"
            path.write_bytes(b"invalid JSON")
            with self.assertRaisesRegex(ValueError, "Source version changed"):
                load_split(path)

    def test_pinned_dataset_matches_saved_audit(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "data" / "w2r.json"
        if not path.is_file():
            self.skipTest("The pinned W2RKG dataset is downloaded separately")
        train, dev = load_split(path)
        audit = json.loads((root / "experiments" / "003_semantic" / "split.json").read_text())
        self.assertEqual((len(train), len(dev)), (974, 430))
        self.assertEqual(len({family(name) for name in dev}), 426)
        original_train, original_dev = load_original_split(path)
        self.assertIn("titanium dioxide production residues", original_dev.keys())
        self.assertIn("titanium dioxide production waste", original_train.keys())
        self.assertNotIn("titanium dioxide production residues", dev.keys())
        self.assertNotIn("titanium dioxide production waste", train.keys())
        self.assertEqual(audit.pop("source_sha256"), SOURCE_SHA256)
        self.assertEqual(split_rows(json.loads(path.read_text()))[2], audit)


if __name__ == "__main__":
    unittest.main()
