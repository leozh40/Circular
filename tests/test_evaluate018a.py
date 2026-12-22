import unittest

from scripts import evaluate018a as study, support013


def inputs():
    old = [dict(project='old', component='a', material='wood', activities=['reuse'], fold=3, id=0)]
    rows = [dict(project='old', component='a', material='wood', activities=['reuse'])]
    rows.extend(dict(project=str(i), component=c, material='oak', activities=['use'])
                for i, c in enumerate('bbcdef'))
    mapping = support013.folds(rows[1:])
    return old, rows, [3] + [mapping[r['component']] for r in rows[1:]]


def questions(positions):
    rows = []
    for i, p in enumerate(positions):
        order = [str(n) for n in range(1, 6)]
        if p is not None and p <= 5:
            order[p - 1] = 'hit'
        r = dict(id=i, component=i, activities=['hit'], position=p, neural=order)
        r.update({f'neural_{s}': order for s in support013.model.SEEDS})
        rows.append(r)
    return rows


class BaselineTests(unittest.TestCase):
    def test_existing_folds_and_new_groups_are_preserved(self):
        old, rows, assigned = inputs()
        result = study.attach_folds(old, rows, assigned)
        self.assertEqual(result[:1], old)
        self.assertEqual(result[1]['fold'], result[2]['fold'])
        for fold in range(5):
            train, test = study.baseline.split(result, (fold,))
            self.assertFalse({r['component'] for r in train} & {r['component'] for r in test})
        assigned[0] = 4
        with self.assertRaisesRegex(ValueError, 'Fold assignment'):
            study.attach_folds(old, rows, assigned)

    def test_prefix_and_component_collisions_rejected(self):
        old, rows, assigned = inputs()
        rows[0]['material'] = 'stone'
        with self.assertRaisesRegex(ValueError, 'prefix'):
            study.attach_folds(old, rows, assigned)
        old, rows, assigned = inputs()
        rows[1]['component'] = 'a'
        with self.assertRaisesRegex(ValueError, 'share'):
            study.attach_folds(old, rows, assigned)

    def test_coverage_and_rank_changes_are_separate(self):
        result = study.compare(questions([None, 3, 10, 4, None]), questions([5, 6, 2, 1, 11]))
        self.assertEqual(result['newly_available'], 2)
        self.assertEqual(result['newly_available_hits'], 1)
        self.assertEqual(result['net_previously_available'], 0)
        self.assertEqual(result['612']['n'], 5)
        self.assertEqual(result['733']['hits_at_5'], 3)
        with self.assertRaisesRegex(ValueError, 'disappeared'):
            study.compare(questions([10]), questions([None]))

    def test_seed_and_rank_changes_fail_replay(self):
        for key in ('neural_7', 'position'):
            original = questions([2])
            changed = questions([2])
            changed[0][key] = None
            with self.assertRaisesRegex(ValueError, 'replay'):
                study.check_control(changed, original)
