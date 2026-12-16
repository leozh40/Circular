import unittest

from scripts.quality005 import classify, coverage_audit, group
from scripts.recipient004 import METHODS
from scripts.recipient005 import matched_questions, paired_comparison


def observation(park, material, label, recipient=''):
    return classify({'location': park, 'source_row': '1', 'Transaction': material,
                     'Transaction_word_vector_term': '', 'Accepter_word_vector_term': label,
                     'Accepter': recipient})


class QualityTests(unittest.TestCase):
    def test_same_park_years_do_not_create_coverage(self):
        rows = [observation('Kwinana1990', 'ash', 'cement mill'),
                observation('Kwinana2005', 'ash', 'cement plant')]
        self.assertEqual(group(rows), {('Kwinana', 'ash'): {'cement production'}})
        self.assertEqual(coverage_audit(rows)[0]['previously_uncovered'], {'still_absent': 1})

    def test_coverage_is_vocabulary_only_and_unresolved_is_separate(self):
        rows = [observation('A', 'ash', 'cement mill'),
                observation('B', 'sand', 'cement plant'),
                observation('A', 'wood', 'e.on'),
                observation('A', 'glass', 'textile company')]
        counts, _ = coverage_audit(rows)
        self.assertEqual(counts['previously_uncovered'], {
            'covered_by_reviewed_terms': 2, 'no_retained_activity': 1, 'still_absent': 1})

    def test_unchanged_paired_truth_excludes_splits_merges_and_extra_targets(self):
        rows = [observation('A', 'ash', 'cement mill'),
                observation('A', 'ash', '', 'salt farm'),
                observation('B', 'co2', 'cement plant'),
                observation('B', 'carbon dioxide', 'cement plant'),
                observation('C', 'cold water', 'farm'),
                observation('C', 'hot sea water', 'farm'),
                observation('D', 'sludge', 'water purification agent')]
        rows[5]['old_material'] = 'cold water'
        self.assertEqual(matched_questions(rows), [
            (('D', 'sludge'), ('D', 'sludge'), {'water purification agent production'})])

    def test_old_answer_scored_in_new_vocabulary_without_extra_slots(self):
        rows = [observation('A', 'ash', 'cement mill'), observation('B', 'sand', 'agriculture')]

        def results(park, material, labels):
            return {'park': park, 'material': material, 'top5': {m: labels for m in METHODS}}

        old = [results('A', 'ash', ['cement plant']), results('B', 'sand', ['e.on'])]
        new = [results('A', 'ash', ['cement production']), results('B', 'sand', ['agriculture'])]
        summary, _ = paired_comparison(rows, old, new)
        for values in summary['methods'].values():
            self.assertEqual((values['old_hits'], values['new_hits']), (1, 2))
            self.assertEqual((values['wins'], values['losses']), (1, 0))
            self.assertEqual(values['park_mean_change'], 0.5)
