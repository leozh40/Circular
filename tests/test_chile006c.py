import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.chile006c import extract


class ChileExtractionTest(unittest.TestCase):
    def run_extraction(self, *overrides):
        row = {
            "año": "2025", "rol_establecimiento": "Generador Industrial",
            "tipo_recepcion": "2", "cantidad_toneladas": "0.1250",
            "id_vu": "0042.0", "trazabilidad__id_vu": "82",
            "LER": "17 02 01 | Madera", "tratamiento_n2_name": "Reciclaje",
        }
        path = Path("generators.xlsx")
        emitted = []
        with patch("scripts.chile006c.workbook_rows", return_value=(
            row | fields for fields in overrides
        )) as reader:
            counts = extract(path, emitted.append)
        reader.assert_called_once_with(path)
        return emitted, counts

    def test_preserves_repeated_reports_and_counts_pair_intersection(self):
        label = "Reciclaje de madera que no contiene sustancias peligrosas"
        emitted, counts = self.run_extraction({}, {}, {
            "LER": "15 01 03 * | Envases de madera", "tratamiento_n3_name": label,
        }, {"id_vu": "43", "tratamiento_n3_name": label})
        self.assertEqual(emitted[0], {
            "source_row": 1, "origin_id": 42, "destination_id": 82,
            "tonnes": "0.1250", "code": "170201", "material": "Madera",
            "treatments": ["", "Reciclaje", ""],
        })
        self.assertEqual(emitted[1], emitted[0] | {"source_row": 2})
        self.assertEqual(emitted[2]["code"], "150103*")
        self.assertEqual(counts["emitted_rows"], 4)
        self.assertEqual(counts["wood_and_recycling_pairs"], 2)
        self.assertEqual(counts["wood_recycling_treatment_pairs"], 2)
        self.assertEqual(counts["170201_recycling_pairs"], 2)
        self.assertEqual(counts["wood_treatment_and_170201_recycling_pairs"], 2)
        self.assertEqual(counts["wood_treatment_and_170201_recycling_destinations"], 1)

    def test_exclusion_counts_and_source_ordinals(self):
        emitted, counts = self.run_extraction(
            {"año": "2024"}, {"rol_establecimiento": "Destinatario Final"},
            {"tipo_recepcion": "1"}, {"cantidad_toneladas": "NaN"},
            {"cantidad_toneladas": "Infinity"}, {"cantidad_toneladas": "bad"},
            {"cantidad_toneladas": "0"}, {"cantidad_toneladas": "-1"},
            {"trazabilidad__id_vu": "0"}, {"trazabilidad__id_vu": "42"},
            {"LER": "17 02 01 | "}, {"LER": "malformed"}, {},
        )
        self.assertEqual(emitted[0]["source_row"], 13)
        self.assertEqual(counts["input_rows"], 13)
        self.assertEqual(counts["emitted_rows"], 1)
        self.assertEqual({key: value for key, value in counts.items() if key.startswith("excluded_")}, {
            "excluded_year": 1, "excluded_role": 1, "excluded_direction": 1,
            "excluded_invalid_tonnes": 3, "excluded_nonpositive_tonnes": 2,
            "excluded_invalid_endpoint": 1, "excluded_self_pair": 1, "excluded_invalid_ler": 2,
        })


if __name__ == "__main__":
    unittest.main()
