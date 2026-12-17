from collections import Counter
import unittest

from scripts.import006d import REPORT, project, read, records
from scripts.retrain006d import recycling_rows, screen, split, verify
from scripts.routes006d import _fill


class RetrainingTest(unittest.TestCase):
    def setUp(self):
        self.row = {'año': '2025', 'tipo_recepcion': '2', 'rol_establecimiento': 'Generador Industrial',
                    'cantidad_toneladas': '1', 'id_vu': '1', 'trazabilidad__id_vu': '2',
                    'LER': '17 02 01 | Madera', 'region': ' Metro ', 'codigo_unico_territorial': '1234'}
        self.item = dict(source='cl_sinader_2025', source_row=1, training_allowed=False,
                         origin_id=1, destination_id=2, code='170201', treatments=['Reciclaje'])
        self.row5 = (1, 2, '170201', '01234', 'metro')

    def test_import_only_selected_fields(self):
        row = dict(self.row, name='ignore', address='ignore', tratamiento_n1_name='Reciclaje')
        self.assertEqual(list(records([row], 2025, Counter(), [self.item])), [self.row5])
        for invalid in [dict(self.row, cantidad_toneladas='NaN'), dict(self.row, tipo_recepcion='1'),
                        dict(self.row, id_vu='2'), dict(self.row, LER='bad')]:
            self.assertIsNone(project(invalid, 2025))
        self.assertIsNone(project(row, 2024))

    def test_misaligned_projection_fails(self):
        for staged in [[], [self.item, self.item], [dict(self.item, destination_id=9)],
                       [dict(self.item, training_allowed=True)], [dict(self.item, source_row=4)]]:
            with self.assertRaises(ValueError):
                list(records([self.row], 2025, Counter(), staged))

    def test_origin_split_and_fill(self):
        other = (3, 1, '170201', '01234', 'metro')
        self.assertEqual(split([self.row5], [self.row5, other, other]), ([self.row5], [other, other]))
        self.assertEqual(_fill((1, 5), (5, 2, 3, 4, 6)), (1, 5, 2, 3, 4))

    def test_recycling_subset(self):
        self.assertEqual(list(recycling_rows([self.item], [self.row5], {1})), [self.row5])
        for item, ids in [(self.item, {2}), (dict(self.item, treatments=['Valorización']), {1})]:
            self.assertEqual(list(recycling_rows([item], [self.row5], ids)), [])
        with self.assertRaises(ValueError):
            list(recycling_rows([self.item], [], {1}))

    def test_locked_membership_and_overlaps(self):
        verify()
        add = read(REPORT / 'additions.json')
        test = read(REPORT / 'fresh.json')[:5]
        screen(add, test, [])
        for key, value in [('recipient', add[0]['recipient']), ('url', add[0]['url']), ('country', 'JP')]:
            with self.assertRaises(ValueError):
                screen(add, [test[0] | {key: value}, *test[1:]], [])
