import unittest
from scripts.materials005 import material


def row(raw, vector=''):
    return {'Transaction': raw, 'Transaction_word_vector_term': vector}


class MaterialTests(unittest.TestCase):
    def test_aliases_and_distinct_forms(self):
        self.assertEqual(material(row('CO2', 'co2'))[0], material(row('Carbon dioxide', 'carbon_dioxide'))[0])
        self.assertEqual(material(row('NaOH', 'naoh'))[0], material(row('Sodium hydroxide', 'sodium_hydroxide'))[0])
        self.assertNotEqual(material(row('Hot Sea water', 'sea_water'))[0], material(row('Sea water', 'sea_water'))[0])
        self.assertNotEqual(material(row('Phosphogypsum (Wet)', 'phosphogypsum'))[0], material(row('Phosphogypsum', 'phosphogypsum'))[0])
        self.assertNotEqual(material(row('Wood dust', 'wood_dust'))[0], material(row('Sawdust', 'sawdust'))[0])

    def test_fallbacks_and_corruption(self):
        self.assertEqual(material(row('Bagasse pitch'))[0], 'bagasse pitch')
        self.assertEqual(material(row('Rubble scraps', 'rubber_scraps'))[0], 'rubble scraps')
        self.assertEqual(material(row('', '')), ('', 'other', 'missing material'))
        self.assertEqual(material(row('Wood chips', 'wood_chips'))[1], 'biomass')

    def test_wood_family_preserves_grade(self):
        name, family, _ = material(row('Clean hardwood offcuts'))
        self.assertEqual((name, family), ('clean hardwood offcuts', 'biomass'))
        self.assertNotEqual(name, material(row('Treated softwood offcuts'))[0])

    def test_family_precedence(self):
        for value, family in [('spent lead acid batteries', 'batteries'), ('effluent sludge', 'sludge'), ('lead slag', 'mineral'), ('flue gas', 'process gas'), ('hydrochloric acid', 'chemicals')]:
            self.assertEqual(material(row(value))[1], family)
