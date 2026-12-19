import unittest

from scripts import collect016 as collect, survey016 as survey


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.row = next(collect.preview())

    def test_survey_is_only_a_queue(self):
        source = 'Company: Factory\nContent: 50% Post Consumer\nComments: PET sheet\n'
        candidates = list(survey.extract(source + source.replace('50%', '0-50%')))
        self.assertEqual([x['state'] for x in candidates], ['check_source', 'unclear_minimum'])
        self.assertTrue(all('activity' not in x for x in candidates))

    def test_review(self):
        a = {r['id']: r for r in collect.preview()}
        self.assertEqual(len(a), 83)
        self.assertEqual(a['a067']['activity'], 'fertilizer production')
        self.assertEqual(a['a006']['evidence_type'], 'uncertain')
        self.assertEqual(a['a071']['evidence_type'], 'shipment')
        self.assertTrue(a['a083']['url'].endswith('#page=3'))

    def test_overlap_with_reserved_or_rejected(self):
        for state in ['reserved', 'excluded']:
            prior = dict(self.row, id='old', status=state)
            for record in [dict(self.row, project='unrelated', recipient='X', other_parties=''),
                           dict(self.row, project='elsewhere', recipient='X', supplier='Eurotex',
                                url='https://example.org/other', other_parties='')]:
                rows, new, held = collect.screen([record], [prior], set())
                self.assertEqual(rows[0]['status'], 'overlap')
                self.assertFalse(new or held)

    def test_multi_use(self):
        a, b = list(collect.preview())[:2]
        _, new, held = collect.screen([b, a, a], [], set())
        self.assertEqual(len(new + held), 1)
        self.assertEqual(len((new + held)[0]['activities']), 2)
        with self.assertRaises(ValueError):
            collect.screen([a, dict(a, activity='other')], [], set())
        with self.assertRaises(ValueError):
            collect.screen([dict(a, material='textile sent to mill')], [], set())
