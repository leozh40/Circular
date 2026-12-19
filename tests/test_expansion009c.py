from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

from scripts import expand009c as data, compare009c as comparison


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


class BatchThree(unittest.TestCase):
    def test_milestone_and_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            audit = data.run(path)
            self.assertEqual(audit, data.first.ref.read_json(data.REPORT / 'results.json'))
            prior = data.first.ref.read_json(data.second.REPORT / 'results.json')
            self.assertEqual(data.sha(path / 'previous.jsonl'), prior['local_sha256']['train'])
            added = rows(path / 'accepted.jsonl')
            train = rows(path / 'train.jsonl')
            self.assertEqual(rows(path / 'previous.jsonl') + added, train)
            self.assertEqual(len(train), 509)
            self.assertEqual(len({(q['project'], q['material']) for q in train}), len(train))
            self.assertEqual(audit['evaluation_total'], 180)
            decisions = rows(path / 'batch03.jsonl')
            self.assertEqual(Counter(r['status'] for r in decisions), audit['dispositions'])
            self.assertEqual(len(decisions) + audit['repeated_ids'], audit['raw_rows'])
            kept = Counter(r['id'] for r in decisions if r['status'] == 'accepted')
            self.assertEqual(kept, Counter(i for q in added for i in q['records']))
            self.assertEqual(sum(kept.values()), len(added) + audit['duplicate_links']
                             + audit['additional_destinations'])
            self.assertEqual(set(kept).intersection(r['id'] for r in rows(path / 'excluded.jsonl')
                                                    + rows(path / 'review.jsonl')), set())
            aquafil = next(r for r in decisions if r['id'] == 'b3108')
            self.assertEqual((aquafil['status'], aquafil['prior_ids']), ('overlap', ['ei06']))
            grouped = [q for q in added if 'b3041' in q['records']]
            self.assertEqual(len(grouped), 1)
            self.assertEqual(grouped[0]['activities'], ['lead recycling', 'plastic recycling'])
            favini = [q for q in added if q['project'].startswith('009:favini')]
            self.assertEqual(len(favini), 12)
            self.assertEqual(len({q['component'] for q in favini}), 1)
            self.assertEqual(data.second.support(train), {a: s['after']
                                                          for a, s in audit['coverage'].items()})

    def test_historical_scores(self):
        result = data.first.ref.read_json(data.REPORT / 'comparison.json')
        previous = data.first.ref.read_json(data.second.REPORT / 'comparison.json')
        audit = data.first.ref.read_json(data.REPORT / 'results.json')
        self.assertEqual(result['train_sha256'], audit['local_sha256']['train'])
        self.assertEqual(result['training'], dict(original=232, previous=398, full=509,
                                                  reduced=371, reduced_plus_batch=482))
        for arm in ('scores', 'cumulative', 'sensitivity'):
            scores = result[arm]
            for method in comparison.replay.base.METHODS:
                overall = scores['all'][method]
                self.assertEqual(overall['gains'] - overall['losses'],
                                 overall['top5'][1]-overall['top5'][0])
                for metric in ('first', 'top5'):
                    start = 0 if arm == 'cumulative' else 1
                    self.assertEqual(overall[metric][0], previous[arm]['all'][method][metric][start])
                    for parts in (audit['evaluation'], scores.keys() - audit['evaluation'].keys() - {'all'}):
                        self.assertEqual(overall[metric], [sum(scores[k][method][metric][i]
                                                              for k in parts) for i in (0, 1)])
        path = data.LOCAL / 'predictions.json'
        if path.exists():
            self.assertEqual(data.sha(path), result['predictions_sha256'])
            for key, val in comparison.summarize(data.first.ref.read_json(path)).items():
                self.assertEqual(result[key], val)
