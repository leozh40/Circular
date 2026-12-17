import tempfile
import unittest
from pathlib import Path

from scripts.resources006b import brazil, labelled


class ResourcesAuditTests(unittest.TestCase):
    def test_repeated_mentions_are_not_new_sources(self):
        result = labelled([
            {'record_id': 'a', 'curated_material_status': 'waste'},
            {'record_id': 'a', 'curated_material_status': 'renewable_by_product'},
            {'record_id': 'b', 'curated_material_status': 'primary_biomass'},
        ])
        self.assertEqual(result['source_ids'], 2)
        self.assertEqual(result['item_rows'], 3)
        self.assertEqual(result['waste_or_byproduct_rows'], 2)

    def test_recheck_brazil_if_resource_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'mtr.csv'
            contents = 'NOME DA BASE DE DADOS;access\nMTR Nacional;somente mediante solicitação\n'
            path.write_text(contents, encoding='latin1')
            self.assertEqual(brazil(path)['access'], 'API by request')
            path.write_text(contents + 'shipment;123\n', encoding='latin1')
            with self.assertRaises(ValueError):
                brazil(path)
