import unittest

from scripts.material016 import RULES, classify


class MaterialTests(unittest.TestCase):
    def test_composition(self):
        for name, value in [('PET bottles', 'PET'), ('PVC pipe', 'PVC'),
                            ('HDPE offcuts', 'HDPE'), ('nylon 6', 'nylon_6'),
                            ('stainless steel', 'stainless_steel')]:
            self.assertEqual(classify(name)[0]['composition'], [value])
        for name in ['carpet', 'nylon 66', 'PETG sheets', 'coffee silver skin', 'wood ash']:
            self.assertEqual(classify(name)[0]['composition'], [])

    def test_stream(self):
        for name, family in [('wood ash', 'process_residue'), ('steel slag', 'process_residue'),
                             ('plastic lumber', 'polymer'), ('stone wool', 'mineral'),
                             ('spent lead acid batteries', 'electrical'),
                             ('plastic from discarded electronics', 'polymer')]:
            self.assertEqual(classify(name)[0]['family'], [family])
        self.assertEqual(classify('timber for paper production'), classify('timber'))

    def test_conflicts_and_unknowns(self):
        self.assertFalse(any(classify('miscellaneous')[0].values()))
        for text in ['used timber', 'untreated wood', 'not clean', 'contamination unknown',
                     'possibly contaminated', 'clean and contaminated wood', 'non-contaminated']:
            self.assertEqual(classify(text)[0]['contamination'], [])
        self.assertTrue(classify('treated and untreated wood')[2])
        self.assertEqual(classify('untreated wood')[0]['treatment'], ['untreated'])
        self.assertEqual(classify('clean wood')[0]['contamination'], ['reported_clean'])
        with self.assertRaises(ValueError):
            classify({'material': 'wood', 'activity': 'paper mill'})

    def test_evidence(self):
        text = 'Crushed PET and glass'
        features, spans, issues = classify(text)
        self.assertFalse(issues)
        self.assertEqual(set(features), set(RULES))
        self.assertEqual(len(spans), sum(map(len, features.values())))
        for item in spans:
            self.assertEqual(text[item['start']:item['end']], item['span'])
            self.assertIn(item['value'], features[item['field']])
