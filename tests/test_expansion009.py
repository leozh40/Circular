from pathlib import Path
import json
import tempfile
import unittest

from scripts import expand009 as study, compare009 as comparison


def example(key='a', **changes):
    return {**dict(id=key, project='Lake Mine', material='crushed rock', original='rock',
                   supplier='Granite Works', recipient='Paving Works', other_parties='',
                   locator='7', url='https://example.org/story.pdf#page=7',
                   evidence_type='reported', activity='construction', note='Rock used for paving.'),
            **changes}


class Expansion(unittest.TestCase):
    def test_aliases_multiple_destinations_and_replay(self):
        rows = [example(), example('b', original='rubble', material='Crushed-rock',
                                    project='Lake-Mine', activity='Construction'),
                example('c', activity='asphalt plant')]
        ledger, added = study.review(rows, [])
        self.assertEqual(study.review(rows[::-1] + rows, []), (ledger, added))
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]['activities'], ['asphalt plant', 'construction'])
        self.assertEqual(added[0]['records'], ['a', 'b', 'c'])
        with self.assertRaises(ValueError):
            study.review([example(), example(material='unrelated')], [])

    def test_same_material_distinct_projects_share_source_fold(self):
        a, b = example(), example('b', project='Ridge', supplier='', recipient='Civic Lab')
        _, added = study.review([a, b], [])
        self.assertEqual(len(added), 2)
        self.assertEqual(len({q['component'] for q in added}), 1)

    def test_documents_project_party_and_alias(self):
        prior = dict(id='test', alternate_url='https://www.example.org/story.pdf?sig=x#page=2',
                     project='River-Site', supplier='Private Co', recipient='Saint-Gobain Glass',
                     references=[dict(url='https://example.org/secondary')])
        for change in [dict(url=example()['url']), dict(project='river site'),
                       dict(recipient='Private Ltd'), dict(other_parties='Acme;CSR Gyprock'),
                       dict(url='https://example.org/secondary?utm_source=x')]:
            row = {**example(), 'url': 'https://example.org/another', **change}
            ledger, new = study.review([row], [prior])
            self.assertFalse(new)
            self.assertEqual(ledger[0]['prior_ids'], ['test'])

    def test_transitive_links_through_unconfirmed_row(self):
        rows = [example(), example('b', project='Ridge', supplier='Paving Works Ltd',
                                   recipient='Canal Studio', evidence_type='uncertain'),
                example('c', project='Meadow', supplier='Canal Studio', recipient='Bench Ltd')]
        ledger, new = study.review(rows, [dict(id='old', recipient='Granite Works')])
        self.assertFalse(new)
        self.assertTrue(all(r['status'] == 'overlap' for r in ledger))

    def test_exclusions_and_invalid_evidence(self):
        ledger, added = study.review([example(k, evidence_type=k)
                                      for k in study.TYPES - {'reported'}], [])
        self.assertFalse(added)
        self.assertEqual(sorted(r['status'] for r in ledger), ['excluded'] * 3 + ['review'])
        for change in (dict(note=''), dict(url='https:///'), dict(recipient=''),
                       dict(activity=''), dict(evidence_type='predicted')):
            with self.assertRaises(ValueError):
                study.review([example(**change)], [])

    def test_batch_reproduction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            audit = study.run(path)
            self.assertEqual(audit, study.ref.read_json(study.REPORT / 'results.json'))
            train = [json.loads(line) for line in (path / 'train.jsonl').read_text().splitlines()]
            ledger = [json.loads(line) for line in (path / 'ledger.jsonl').read_text().splitlines()]
            self.assertEqual(audit['evaluation_total'], 180)
            self.assertEqual(len(train), 289)
            self.assertEqual(len({(r['project'], r['material']) for r in train}), 289)
            self.assertEqual({i for q in train for i in q.get('records', [])},
                             {r['id'] for r in ledger if r['status'] == 'accepted'})
            self.assertEqual(audit['raw_rows'], sum(audit['dispositions'].values()) + audit['repeated_ids'])
            self.assertEqual(audit['dispositions']['accepted'], audit['duplicates'] +
                             audit['additional_destinations'] + audit['additions']['examples'])

    def test_scores_and_pairing(self):
        result = study.ref.read_json(study.REPORT / 'comparison.json')
        audit = study.ref.read_json(study.REPORT / 'results.json')
        self.assertEqual(result['train_sha256'], audit['local_sha256']['train'])
        for scores in (result['scores'], result['sensitivity']):
            for method in comparison.base.METHODS:
                totals = scores['all'][method]
                self.assertEqual(totals['top5'][1]-totals['top5'][0], totals['gains']-totals['losses'])
                for metric in ('top5', 'first'):
                    for side in (0, 1):
                        self.assertEqual(totals[metric][side], sum(scores[k][method][metric][side]
                                                                for k in audit['evaluation']))
        with self.assertRaises(ValueError):
            comparison.compare([{'id': 'abc'}], [{'id': 'def'}])
        path = study.LOCAL / 'predictions.json'
        if path.exists():
            self.assertEqual(study.sha(path), result['predictions_sha256'])
            predictions = study.ref.read_json(path)
            for arm, key in [('after', 'scores'), ('sensitivity', 'sensitivity')]:
                self.assertEqual(comparison.compare(predictions['before'], predictions[arm]), result[key])
