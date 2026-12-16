import unittest

from scripts.labels005 import LABELS, recipient


def classify(term="", raw="", **other):
    return recipient({"Accepter_word_vector_term": term, "Accepter": raw, **other})


class RecipientLabelTests(unittest.TestCase):
    def test_reviewed_terms_have_normalized_keys_and_consistent_statuses(self):
        self.assertEqual(len(LABELS), 82)
        for term, (canonical, status, reason) in LABELS.items():
            with self.subTest(term=term):
                self.assertEqual(classify(f"  {term.upper().replace(' ', '_')}  "),
                                 (canonical, status, reason))
                self.assertTrue(reason)
                self.assertEqual(canonical is None, status == "unresolved")
                self.assertEqual(canonical == term, status == "kept")

    def test_equivalent_activity_labels_merge_without_flattening_specialties(self):
        self.assertEqual(classify("CEMENT_MILL")[0], classify("Cement Plant")[0])
        self.assertNotEqual(classify("Cement Plant")[0], classify("Clinker Production")[0])
        self.assertEqual(classify("Petroleum Refinery")[0], classify("Oil Refinery")[0])
        self.assertNotEqual(classify("Fertilizer Production")[0], classify("Compound Fertilizer")[0])
        self.assertEqual(classify("Waste Paper Recycling")[0], "waste paper trading")

    def test_missing_proxy_recovers_explicit_activity_only(self):
        self.assertEqual(classify(" ", "  HARDWARE_RECYCLE PLANT  "),
                         ("hardware recycling", "recovered", "explicit_raw_activity"))
        self.assertEqual(classify("", "Recovery of nickel and vanadium")[:2],
                         ("nickel and vanadium recovery", "recovered"))
        self.assertEqual(classify("", "Hardware Recycle Holdings")[:2], (None, "unresolved"))

    def test_other_fields_provide_no_basis_for_recovery(self):
        other = {"Transaction": "Scrap Metal", "Supplier": "Mine", "location": "Steel Park"}
        self.assertEqual(classify("", "Example Industries Ltd.", **other)[:2],
                         (None, "unresolved"))
        self.assertEqual(classify("Gypsum Board", "Example Products Ltd.", **other)[:2],
                         (None, "unresolved"))
        self.assertEqual(classify("Unreviewed term", "Salt Farm")[:2], (None, "unresolved"))


if __name__ == "__main__":
    unittest.main()
