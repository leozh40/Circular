import json
import unittest

from scripts.coverage018a import audit


class CoverageTests(unittest.TestCase):
    def test_support_uses_distinct_out_of_fold_groups_with_a_shared_use(self):
        rows = [
            dict(fold=0, component='query', activities=['a', 'b', 'a']),
            dict(fold=0, component='same_fold', activities=['a']),
            dict(fold=1, component='shared_group', activities=['a']),
            dict(fold=1, component='shared_group', activities=['a']),
            dict(fold=1, component='another_use', activities=['b']),
            dict(fold=2, component='unknown', activities=['a']),
            dict(fold=2, component='unused', activities=[]),
        ]
        features = [dict(composition=[str(i)]) for i in range(len(rows))]
        features[5]['composition'] = []
        result = audit(rows, features)
        expected = dict(known_rows=6, supported_rows=5, two_group_rows=2)
        self.assertEqual(result['n_rows'], 7)
        self.assertEqual(result['fields']['composition'], expected)
        self.assertEqual(result['fields']['core'], expected)
        self.assertEqual(result['fields']['family'],
                         dict(known_rows=0, supported_rows=0, two_group_rows=0))
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_core_requires_the_same_field_for_two_group_support(self):
        rows = [
            dict(fold=i, component=str(i), activities=['a']) for i in range(4)
        ]
        features = [
            dict(form=['a'], treatment=['b'], stage=['c']),
            dict(form=['d']),
            dict(treatment=['e']),
            dict(stage=['f']),
        ]
        counts = audit(rows, features)['fields']
        self.assertEqual(counts['core'],
                         dict(known_rows=3, supported_rows=3, two_group_rows=0))
        self.assertEqual(counts['stage'],
                         dict(known_rows=2, supported_rows=2, two_group_rows=0))
        features[2]['form'] = ['g']
        self.assertEqual(audit(rows, features)['fields']['core']['two_group_rows'], 3)

    def test_validation(self):
        row = dict(fold=0, component='group', activities=['a'])
        with self.assertRaisesRegex(ValueError, 'same length'):
            audit([row], [])
        with self.assertRaisesRegex(ValueError, 'multiple folds'):
            audit([row, dict(row, fold=1)], [{}, {}])
