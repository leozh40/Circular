"""Verify bilingual lookup and workbook provenance without private source files."""
from html import escape
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from scripts.evidence004 import HEADERS, RESOURCES, read_disclosures, read_workbook, search


class EvidenceTests(unittest.TestCase):
    def test_bilingual_lookup_joins_only_equal_supplied_english_names(self):
        illustrations = [
            {"id": "prototype", "material_ja": "コーヒー抽出残渣", "material_en": "Spent coffee grounds"},
            {"id": "feed", "material_ja": "コーヒーかす", "material_en": "Spent coffee grounds"},
            {"id": "mushrooms", "material_ja": "コーヒーかす", "material_en": "Spent coffee grounds"},
            {"id": "other", "material_ja": "廃木材", "material_en": "Reclaimed wood"},
        ]
        for row in illustrations:
            row.update(dict.fromkeys(("output", "participants", "process", "origin"), ""))
        index = {"illustration": illustrations, "symba": []}
        expected = {"illustration": illustrations[:3], "symba": []}
        self.assertEqual(search(index, "コーヒーかす"), expected)
        self.assertEqual(search(index, " SPENT  COFFEE GROUNDS "), expected)
        self.assertEqual(search(index, "coffee waste"), {"illustration": [], "symba": []})
        with self.assertRaisesRegex(ValueError, "non-empty"):
            search(index, " ")

    def test_workbook_keeps_row_provenance_and_reference_links(self):
        with tempfile.TemporaryDirectory() as directory:
            workbook = Path(directory) / "sample.xlsx"
            self.write_workbook(workbook, 165)
            records = read_workbook(workbook)
        self.assertEqual(len(records), 165)
        first = records[0]
        self.assertEqual(first["evidence"], "Context-only initiative")
        self.assertEqual(first["provenance"], {
            "file": "sample.xlsx", "sheet": "Database IS Solutions", "row": 2,
        })
        self.assertEqual(first["resources"], {"Resource H": "Sawdust"})
        self.assertEqual(first["references"], [{
            "name": "Named report https://example.org/report",
            "urls": ["https://example.org/report", "https://example.org/catalogue"],
        }])
        index = {"illustration": [], "symba": records}
        self.assertEqual(search(index, "sawdust", "symba"), {"symba": [first]})
        self.assertEqual(search(index, "dust", "symba"), {"symba": []})

    def test_partial_workbook_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workbook = Path(directory) / "sample.xlsx"
            self.write_workbook(workbook, 2)
            with self.assertRaisesRegex(ValueError, "165 SYMBA rows"):
                read_workbook(workbook)

    def test_company_disclosures_are_separate_and_source_linked(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "disclosures.json"
            path.write_text(json.dumps([{
                "company": "Example Ltd",
                "material_en": "Spent coffee grounds",
                "report": "2025 impact report",
                "limitation": "Historical quantity only",
                "url": "https://example.org/impact",
            }]), encoding="utf-8")
            records = read_disclosures(path)
        legacy = {"illustration": [], "symba": []}
        self.assertEqual(search(legacy, "coffee"), legacy)
        self.assertEqual(search(legacy, "coffee", "disclosure"), {"disclosure": []})
        index = {**legacy, "disclosure": records}
        self.assertEqual(search(index, "coffee"), index)
        self.assertEqual(search(index, "Example Ltd", "disclosure"), {"disclosure": records})
        self.assertEqual(records[0]["evidence"], "Public company disclosure")
        self.assertEqual(records[0]["limitation"], "Historical quantity only")
        self.assertEqual(records[0]["references"], [{
            "name": "2025 impact report", "url": "https://example.org/impact",
        }])

    def test_company_disclosure_requires_public_url(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "disclosures.json"
            path.write_text(json.dumps([{
                "company": "Example Ltd",
                "material_en": "Paper",
                "report": "2025 impact report",
                "limitation": "Historical quantity only",
                "url": "file:///tmp/report.pdf",
            }]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid source URL"):
                read_disclosures(path)

    @staticmethod
    def write_workbook(path, count):
        def row(number, cells):
            contents = "".join(
                f'<c r="{column}{number}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'
                for column, value in cells.items()
            )
            return f'<row r="{number}">{contents}</row>'

        headers = HEADERS | {key: f"Resource {key}" for key in RESOURCES}
        rows = [row(1, headers)]
        for number in range(2, count + 2):
            rows.append(row(number, {
                "A": "Approach", "B": f"Initiative {number}", "E": "Example country",
                "H": "Sawdust" if number == 2 else "NA", "I": "N/A",
                "U": "Example description", "V": "Named report https://example.org/report",
            }))
        with ZipFile(path, "w") as archive:
            xmlns = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
            archive.writestr("xl/workbook.xml", (
                f'<workbook {xmlns}><sheets>'
                '<sheet name="Database IS Solutions" r:id="sheet"/>'
                '</sheets></workbook>'
            ))
            archive.writestr("xl/_rels/workbook.xml.rels", (
                '<Relationships><Relationship Id="sheet" Target="worksheets/context.xml"/>'
                '</Relationships>'
            ))
            archive.writestr("xl/worksheets/context.xml", (
                f'<worksheet {xmlns}><sheetData>{"".join(rows)}</sheetData>'
                '<hyperlinks><hyperlink ref="V2" r:id="report"/></hyperlinks></worksheet>'
            ))
            archive.writestr("xl/worksheets/_rels/context.xml.rels", (
                '<Relationships><Relationship Id="report" Target="https://example.org/catalogue"/>'
                '</Relationships>'
            ))


if __name__ == "__main__":
    unittest.main()
