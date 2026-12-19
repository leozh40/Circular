import unittest

from scripts.evaluate011 import REPORT, compare, ref
from scripts.fit011 import assess


class BookendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.need = ref.read_json(REPORT / 'request.json')
        cls.lots = ref.read_json(REPORT / 'lots.json')
        cls.saved = ref.read_json(REPORT / 'results.json')

    def test_capacities_against_hand_counts(self):
        expected = [10, 4, 9, 2, 6, 6, 4, 9, 2, 4, 2, None, 15, 1, 12, 5, 6, 5, None]
        results = [assess(self.need, lot) for lot in self.lots]
        self.assertEqual([r['possible'] for r in results], expected)
        self.assertTrue(all(r['confirmed'] == 0 for r in results))

    def test_envelope_is_not_a_usable_rectangle(self):
        lot = dict(self.lots[0], clean=True, untreated=True)
        result = assess(self.need, lot)
        self.assertEqual(result['status'], 'check')
        self.assertIn('120 × 105 × 16', result['questions'][0])
        self.assertEqual(assess(self.need, dict(lot, envelope_only=False))['status'], 'fit')
        with self.assertRaises(ValueError):
            assess(self.need, dict(lot, envelope_only='false'))

    def test_resaw_requires_known_thickness_and_room_for_kerf(self):
        need = dict(self.need, resaw=True)
        for thickness, capacity in [(None, None), (34, 2), (35, 4)]:
            lot = dict(self.lots[8], pieces=[dict(size_mm=[262, 155, thickness], count=1)])
            self.assertEqual(assess(need, lot)['possible'], capacity)
        with self.assertRaises(ValueError):
            assess(dict(self.need, resaw=1), self.lots[0])

    def test_unknown_workshop_capability_only_matters_for_borderline_lots(self):
        need = dict(self.need)
        del need['resaw']
        lot = dict(self.lots[8], clean=True, untreated=True, envelope_only=False)
        result = assess(need, lot)
        self.assertEqual((result['status'], result['possible']), ('check', 4))
        self.assertIn('resaw', result['questions'][0])
        self.assertEqual(assess(need, self.lots[13])['status'], 'reject')
        self.assertEqual(assess(need, dict(lot, pieces=self.lots[0]['pieces']))['status'], 'fit')

    def test_frozen_comparison_and_sensitivity(self):
        scores = {r['id']: r['cosine'] for r in self.saved['rows']}
        report = compare(self.need, self.lots[::-1], scores)
        self.assertEqual(report['rows'], self.saved['rows'])
        self.assertEqual(report['overall'], dict(fit=0, check=13, measure=2, reject=4))
        self.assertEqual(report['first_five_titles']['reject'], 2)
        self.assertEqual(report['first_five_screened']['check'], 5)
        alternate = compare(dict(self.need, resaw=True), self.lots, scores)
        self.assertEqual(alternate['overall']['reject'], 1)
        self.assertEqual(alternate['first_five_titles']['reject'], 0)
        self.assertEqual(self.saved['allow_resaw']['reopened'], ['sw04', 'sw09', 'sw11'])

    def test_fit_precedes_unresolved_and_duplicate_ids_fail(self):
        lot = dict(self.lots[0], clean=True, untreated=True, envelope_only=False)
        report = compare(self.need, [lot, self.lots[1]], {'sw01': 0, 'sw02': 1})
        self.assertEqual(report['rows'][0]['id'], 'sw01')
        with self.assertRaises(ValueError):
            compare(self.need, [lot, lot], {'sw01': 0})
