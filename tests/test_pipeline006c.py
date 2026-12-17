import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.pipeline006c import digest, glossary, normalise, run, sources, translate


class PipelineTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.inputs = Path(tmp.name)
        self.output = self.inputs / 'local'
        self.source = self.inputs / 'sample.txt'
        self.source.write_text('test', encoding='utf-8')
        self.row = {'source_row': 1, 'material': 'Madera libre de impregnación o pinturas',
                    'code': '170201', 'treatments': ['Reciclaje', '', '']}

    def specs(self, reader):
        return {'cl_sinader_2025': ('sample.txt', digest(self.source), reader, 2, 2)}

    def reader(self, path, emit):
        emit(self.row)
        emit(self.row | {'source_row': 2})
        return {'input_rows': 2, 'emitted_rows': 2}

    def test_snapshot_and_repeats(self):
        specs = self.specs(self.reader)
        report = run(self.inputs, self.output, specs)
        self.assertEqual(run(self.inputs, self.output, specs), report)
        folder, = self.output.iterdir()
        self.assertEqual(digest(folder / 'manifest.json'), folder.name)
        self.assertEqual(report['training_rows'], 0)
        path = folder / 'cl_sinader_2025.jsonl'
        first, second = map(json.loads, path.read_text(encoding='utf-8').splitlines())
        self.assertFalse(first['training_allowed'])
        self.assertEqual(first['material'], self.row['material'])
        self.assertIn('paint', first['material_en'])
        self.assertEqual(first['treatments_en'], ['Recycling', None, None])
        self.assertNotIn('same_fields_as', first)
        self.assertEqual(second['same_fields_as'], 1)
        extra = folder / 'extra'
        extra.write_text('untracked')
        with self.assertRaisesRegex(ValueError, 'modified'):
            run(self.inputs, self.output, specs)
        extra.unlink()
        path.write_text('corrupt')
        with self.assertRaisesRegex(ValueError, 'modified'):
            run(self.inputs, self.output, specs)

    def test_fails_closed_on_release_and_schema_changes(self):
        specs = self.specs(self.reader)
        self.source.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'differs'):
            run(self.inputs, self.output, specs)
        self.assertFalse(self.output.exists())
        self.row['code'] = '999999'
        with self.assertRaises(KeyError):
            run(self.inputs, self.output, self.specs(self.reader))
        self.assertEqual(list(self.output.iterdir()), [])

    def test_translation_caveats(self):
        glossary_data = glossary()
        self.assertEqual(translate(self.row | {'code': '210405'}, *glossary_data)['translation_status'],
                         'needs_review')
        with self.assertRaisesRegex(ValueError, 'cross-reference'):
            translate(self.row | {'material': 'Excepto 02 01 01'}, *glossary_data)
        self.assertEqual(normalise('  A\u0301\t10% PVC  '), 'Á 10% PVC')
        self.assertEqual(set(sources()), {'cl_sinader_2025', 'us_tri_3a_2024', 'feedstock_v1'})

    def test_no_partial_snapshot_on_bad_counts_or_ordinals(self):
        def broken(path, emit):
            emit(self.row)
            return {'input_rows': 2, 'emitted_rows': 1}

        def repeated(path, emit):
            emit(self.row)
            emit(self.row)

        for reader in (broken, repeated):
            with self.assertRaises(ValueError):
                run(self.inputs, self.output, self.specs(reader))
            self.assertEqual(list(self.output.iterdir()), [])
