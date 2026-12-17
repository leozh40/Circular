import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "tri006b", Path(__file__).resolve().parents[1] / "scripts/tri006b.py"
)
tri = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tri)


def header():
    return [
        f"{i}. {tri.HEADERS.get(i, 'OTHER')}" for i in range(1, 199)
    ] + ["20261021"]


def row(reporter, receiver, identifier, unit):
    fields = [""] * 199
    fields[1], fields[11], fields[40] = reporter, unit, "2024"
    fields[104], fields[106] = identifier, receiver
    return fields


class TriAuditTests(unittest.TestCase):
    def test_counts_rows_pairs_and_units_without_exporting_identifiers(self):
        result = tri.profile(iter([
            header(),
            row("source-1", "receiver A", "CAH123456789", "Pounds"),
            row("SOURCE-1", "receiver A", "cah123456789", "POUNDS"),
            row("source-2", "N/A", "N/A", "Grams"),
            row("source-2", "unknown", "CAH000000000", "other"),
            row("", "", "CAH123456788", "Grams"),
        ]))
        self.assertEqual(result["rows"], 5)
        self.assertEqual(result["rows_with_reported_receiver_name"], 2)
        self.assertEqual(result["distinct_reporting_trifids"], 2)
        self.assertEqual(result["rows_with_plausible_rcra_receiver_id"], 3)
        self.assertEqual(result["distinct_plausible_rcra_receiver_ids"], 2)
        self.assertEqual(result["distinct_trifid_to_plausible_rcra_receiver_id_pairs"], 1)
        self.assertEqual(result["rows_by_reported_unit"], {
            "POUNDS": 2, "GRAMS": 2, "OTHER_OR_MISSING": 1,
        })
        for raw in ("source-1", "receiver A", "CAH123456789"):
            self.assertNotIn(raw, str(result))

    def test_rejects_schema_drift_and_malformed_records(self):
        shifted = header()
        shifted[104], shifted[106] = shifted[106], shifted[104]
        with self.assertRaisesRegex(ValueError, "header"):
            tri.profile(iter([shifted]))
        with self.assertRaisesRegex(ValueError, "line 2"):
            tri.profile(iter([header(), ["unexpected value"]]))
