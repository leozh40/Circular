"""Exercise evidence validation and overlap screening with small fixtures."""
import unittest

from scripts.guards006 import overlap_flags, validate


def case(**changes):
    return {
        "id": "ef01", "country": "AT", "project": "Brindle Loop",
        "supplier": "Aster Mills", "recipient": "Violet Works", "location": "Styria",
        "year": None, "scope": "unspecified_or_external", "original": "Wollreste", "material": "Wool offcuts",
        "activity": "Novel process", "output": "Panels", "evidence": "company",
        "url": "https://example.com/aster", "note": "Historical conversion",
        **changes,
    }


class GuardTests(unittest.TestCase):
    def test_preserves_novel_activity_and_allows_generic_recipient(self):
        rows = [
            case(recipient="Local recycler"),
            case(id="jf01", country="JP", project="Orchid Park", location="Mie",
                 recipient="Local recycler", url="https://example.com/orchid"),
        ]
        validate(rows)
        self.assertEqual(rows[0]["activity"], "Novel process")
        self.assertEqual(len(rows), 2)

    def test_rejects_invalid_records(self):
        for changes, reason in [
            ({"id": "eu01"}, "invalid case ID"),
            ({"country": "JP"}, "country"),
            ({"year": True}, "year"), ({"scope": "missing"}, "scope"),
            ({"note": "   "}, "note"),
            ({"evidence": "blog"}, "evidence type"),
            ({"url": "missing"}, "evidence URL"),
        ]:
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, reason):
                validate([case(**changes)])

    def test_rejects_duplicate_ids_and_normalized_claims(self):
        with self.assertRaisesRegex(ValueError, "duplicate ID"):
            validate([case(), case()])
        with self.assertRaisesRegex(ValueError, "duplicate claim"):
            validate([case(), case(id="ei01", recipient="Violet  WORKS",
                                   url="https://example.com/other")])

    def test_rejects_cross_cohort_overlap(self):
        japan = case(id="ji01", country="JP", project="Orchid Park",
                     recipient="Indigo Works", url="https://example.com/orchid")
        for field, value in [
            ("url", "http://www.example.com/aster/#section"),
            ("project", "BRINDLE LOOP"),
            ("recipient", "violet works"),
        ]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                validate([case(), {**japan, field: value}])

    def test_reports_shared_doi_and_named_park_but_ignores_material(self):
        rows = [case(url="https://dx.doi.org/10.1234/EXAMPLE#page=2")]
        prior = [
            {"id": "ref-1", "references": [{"name": "Paper doi:10.1234/example."}]},
            {"id": "ref-2", "name": "Brindle Loop Industrial Park"},
            {"id": "ref-3", "material_en": "Wool offcuts"},
        ]
        flags = overlap_flags(rows, prior)
        self.assertEqual(flags, [
            {"id": "ef01", "prior_id": "ref-1", "reasons": ["doi: 10.1234/example"]},
            {"id": "ef01", "prior_id": "ref-2",
             "reasons": ["project / name: brindle loop / brindle loop industrial park"]},
        ])


if __name__ == "__main__":
    unittest.main()
