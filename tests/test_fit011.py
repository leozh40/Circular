import json
import unittest

from scripts.fit011 import assess


class FitAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.need = dict(species=['oak'], size_mm=[100, 50, 10], count=2, kerf_mm=3, area='North', resaw=False)
        self.lot = dict(species='Oak', hardwood=True, solid=True, untreated=True, clean=True,
                        area='North', pieces=[dict(size_mm=[203, 50, 10], count=1)])

    def test_exact_kerf_and_equivalent_case_of_species(self):
        result = assess(self.need, self.lot)
        self.assertEqual((result['status'], result['confirmed'], result['possible']), ('fit', 2, 2))
        self.assertEqual(result['questions'], [])
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_decimal_kerf_boundary_on_both_axes(self):
        self.need.update(size_mm=[0.1, 0.1, 0.1], count=9, kerf_mm=0.1)
        self.lot['pieces'] = [dict(size_mm=[0.5, 0.5, 0.1], count=1)]
        self.assertEqual(assess(self.need, self.lot)['confirmed'], 9)
        self.lot['pieces'][0]['size_mm'][1] = 0.4999999999999999
        self.assertEqual(assess(self.need, self.lot)['possible'], 6)

    def test_sum_across_groups_and_repeat_in_width_only_one_thickness(self):
        self.need['count'] = 7
        self.lot['pieces'] = [dict(size_mm=[203, 103, 100], count=1),
                              dict(size_mm=[100, 50, 30], count=3)]
        self.assertEqual(assess(self.need, self.lot)['confirmed'], 7)

    def test_no_rotation_or_joining(self):
        self.lot['pieces'] = [dict(size_mm=[50, 203, 10], count=4),
                              dict(size_mm=[100, 25, 10], count=4),
                              dict(size_mm=[100, 50, 5], count=4)]
        result = assess(self.need, self.lot)
        self.assertEqual((result['status'], result['possible']), ('reject', 0))

    def test_known_hard_conflicts_override_missing_data(self):
        for field, value in [('area', 'north'), ('species', 'ash'), ('solid', False),
                             ('hardwood', False), ('untreated', False), ('clean', False)]:
            with self.subTest(field=field):
                result = assess(self.need, dict(self.lot, pieces=None, **{field: value}))
                self.assertEqual((result['status'], result['confirmed'], result['possible']), ('reject', 0, 0))
                self.assertEqual(result['questions'], [])

    def test_unknown_geometry_has_a_finite_upper_bound_when_only_thickness_is_unknown(self):
        self.lot['pieces'] = [dict(size_mm=[203, 50, None], count=1)]
        result = assess(self.need, self.lot)
        self.assertEqual((result['status'], result['confirmed'], result['possible']), ('check', 0, 2))
        self.assertEqual(len(result['questions']), 1)
        self.assertIn('thickness', result['questions'][0])
        self.need['count'] = 3
        self.assertEqual(assess(self.need, self.lot)['status'], 'reject')

    def test_unknown_group_does_not_hide_an_undersized_known_axis(self):
        self.lot['pieces'] = [dict(size_mm=[None, 49, None], count=None)]
        result = assess(self.need, self.lot)
        self.assertEqual((result['status'], result['possible']), ('reject', 0))
        self.assertEqual(result['questions'], [])

    def test_confirmed_supply_is_sufficient_even_with_an_unknown_group(self):
        self.lot['pieces'].append(dict(size_mm=[100, None, 10], count=None))
        result = assess(self.need, self.lot)
        self.assertEqual((result['status'], result['confirmed'], result['possible']), ('fit', 2, None))
        self.assertEqual(result['questions'], [])

    def test_unknown_required_properties_need_questions_even_with_known_capacity(self):
        self.lot.update(clean=None, species=None, area=None)
        result = assess(self.need, self.lot)
        self.assertEqual((result['status'], result['confirmed'], result['possible']), ('check', 0, 2))
        for term in ('clean', 'oak', 'North'):
            self.assertTrue(any(term in question for question in result['questions']), term)

    def test_any_hardwood_any_zone_with_metadata(self):
        self.need.pop('area')
        self.need.update(species=[], extra='ignored')
        self.lot.update(species=None, area=None, extra='ignored')
        self.assertEqual(assess(self.need, self.lot)['status'], 'fit')

    def test_missing_pieces_and_explicitly_empty_lots(self):
        self.lot.pop('pieces')
        result = assess(self.need, self.lot)
        self.assertEqual((result['status'], result['possible']), ('check', None))
        for pieces in ([], [dict(count=0)]):
            result = assess(self.need, dict(self.lot, pieces=pieces))
            self.assertEqual((result['status'], result['possible']), ('reject', 0))

    def test_invalid_need_fields(self):
        for field, value in [('species', 'oak'), ('species', ['Oak']), ('size_mm', [10, 20]),
                             ('size_mm', [True, 10, 5]), ('size_mm', [0, 10, 5]),
                             ('size_mm', [float('nan'), 10, 5]), ('count', True), ('count', 0),
                             ('kerf_mm', -1), ('kerf_mm', float('inf')), ('area', None)]:
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, f'need.{field}'):
                assess(dict(self.need, **{field: value}), self.lot)

    def test_invalid_lot_fields(self):
        for field, value in [('species', []), ('area', 6), ('clean', 'yes'), ('solid', 1),
                             ('untreated', []), ('hardwood', 0), ('pieces', {}),
                             ('pieces', [None]), ('pieces', [dict(count=-1)]),
                             ('pieces', [dict(count=True)]), ('pieces', [dict(count=1.0)]),
                             ('pieces', [dict(size_mm=[1, 2, -1])]),
                             ('pieces', [dict(size_mm=[1, 2, float('nan')])])]:
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, f'lot.{field}'):
                assess(self.need, dict(self.lot, **{field: value}))
