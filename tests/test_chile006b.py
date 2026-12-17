import unittest

from scripts.chile006b import profile, vu_id


class ChileAuditTest(unittest.TestCase):
    def test_normalizes_only_positive_integral_identifiers(self):
        self.assertEqual(vu_id("0042.0"), 42)
        for value in ("", "0", "-1", "NR", "15.2"):
            with self.subTest(value=value):
                self.assertIsNone(vu_id(value))

    def test_profiles_direction_treatment_and_missing_values(self):
        def row(reporter, trace, direction, ler="17 02 01 | Madera",
                treatment="Reciclaje de madera"):
            return {
                "año": "2024", "cantidad_toneladas": "0.5" if direction == "1" else "0",
                "id_vu": reporter,
                "trazabilidad__id_vu": trace,
                "tipo_recepcion": direction,
                "rol_establecimiento": "Destinatario Final",
                "LER": ler,
                "tratamiento_n3_name": treatment,
            }

        result = profile([
            row("10", "20", "1"),
            row("20", "10", "2"),
            row("20", "10", "1", "15 01 02 | Envases", ""),
            row("10", "10", "1"),
            row("10", "0", "1"),
            row("10", "", "1"),
            row("10", "20", ""),
        ])
        self.assertEqual(result["positive_tonnage"]["170201_recycling"],
                         {"rows": 1, "pairs": 1, "origins": 1, "destinations": 1})
        self.assertEqual(result["counts"]["rows"], 7)
        self.assertEqual(result["counts"]["valid_directed_pair_rows"], 3)
        self.assertEqual(result["counts"]["self_pair_rows"], 1)
        self.assertEqual(result["counts"]["missing_or_invalid_endpoint_rows"], 2)
        self.assertEqual(result["counts"]["unknown_direction_rows_with_distinct_endpoints"], 1)
        self.assertEqual(result["distinct_directed_pairs"],
                         {"all": 2, "recycling": 1, "wood": 1, "wood_and_recycling": 1})
        self.assertEqual(result["distinct_ler_codes"], 2)
        self.assertEqual(result["treatment_label_rows_by_level"]["tratamiento_n3_name"]["(missing)"], 1)
        self.assertEqual(result["endpoint_status"]["trace_missing"], 1)
        self.assertEqual(result["endpoint_status"]["trace_sentinel_or_invalid"], 1)


if __name__ == "__main__":
    unittest.main()
