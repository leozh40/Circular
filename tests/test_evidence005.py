"""Exercise evidence auditing with small source fixtures."""
import unittest

from scripts.evidence005 import audit, reference_keys


class EvidenceAuditTests(unittest.TestCase):
    def test_document_identifiers_keep_urls_and_normalize_doi(self):
        keys = set(reference_keys({
            "name": "Published as doi:10.1234/EXAMPLE.",
            "urls": ["https://dx.doi.org/10.1234/Example#page=2"],
        }))
        self.assertEqual(keys, {
            ("doi", "10.1234/example"), ("url", "doi.org/10.1234/example"),
        })

    def test_shared_reference_is_distinct_from_repeated_claim(self):
        context = {"illustration": [], "symba": [{
            "id": "symba-10", "collection": "symba", "category": "Approach",
            "name": "Styria Network", "country": "Austria", "description": "Regional network",
            "resources": {}, "references": [], "provenance": {"row": 10},
        }], "disclosure": []}
        base = {
            "Supplier": "Factory", "Accepter": "Farm", "Transaction": "Ash",
            "Attribute": "By-product", "location": "Styria", "source_url": "https://example.org/catalog",
        }
        candidates = [
            {**base, "source_row": "10", "source_line": "2"},
            {**base, "source_row": "11", "source_line": "3", "Transaction": "  ASH "},
            {**base, "source_row": "12", "source_line": "4", "Transaction": "Gypsum"},
        ]
        summary, detail = audit(context, candidates, "sample.csv")

        self.assertEqual(summary["cross_collection_project_groups"], 1)
        self.assertEqual(detail["duplicate_claims"], [
            {"collection": "isdata", "record_ids": ["isdata-10", "isdata-11"]},
        ])
        self.assertEqual(detail["shared_references"][0]["record_ids"],
                         ["isdata-10", "isdata-11", "isdata-12"])
        self.assertEqual(detail["records"][1]["provenance"],
                         {"file": "sample.csv", "row": 10, "line": 2})
        self.assertTrue(all(record["current_status"] == "unknown" for record in detail["records"]))
        self.assertEqual(summary["process_families"], {"unknown": 4})
        self.assertEqual(summary["output_families"], {"unknown": 4})

    def test_illustration_families_preserve_raw_details(self):
        record = {
            "id": "illustration-1", "collection": "illustration", "country": "JP",
            "participants": "Research team", "origin": "Coffee extraction",
            "material_en": "Spent coffee grounds", "process": "Wet extrusion",
            "output": "Flat and hollow moulded parts", "evidence": "Research demonstration",
            "references": [],
        }
        _, detail = audit({"illustration": [record], "symba": [], "disclosure": []}, [], "unused.csv")
        result = detail["records"][0]
        self.assertEqual(result["process_family"], "material_forming")
        self.assertEqual(result["output_family"], "moulded_components")
        self.assertEqual(result["process"], record["process"])
        self.assertEqual(result["output"], record["output"])


if __name__ == "__main__":
    unittest.main()
