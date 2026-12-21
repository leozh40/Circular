"""Candidate-only replay on the original question in each of nine studies."""
from collections import defaultdict
import json

import torch

from scripts import expand009 as data, evaluate008 as base, transfer006 as ref


def benchmark(cohorts):
    rows = []
    for study, cases in cohorts.items():
        for r in cases:
            if study == '007D':
                key = 'q' + str(r['groups'][0])
                targets = r['activities']
            else:
                key = r['id']
                targets = [ref.normalize(r['activity'])]
            text = r['material']
            if study in ('006', '006D', '007'):
                text = ref.canonical(text)
            rows.append(dict(study=study, id=study + ':' + key, material=text,
                             activities=targets, component=r.get('component', r['project']),
                             family=r.get('family', 'wood' if study == '008D' else 'unclassified')))
    if len(rows) != 180 or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Unexpected historical benchmark')
    return rows


def predict(training, rows, routes, encoder):
    ordered = sorted(training, key=lambda r: (r['project'], r['material']))
    queries = {(r['project'], r['material']): set(r['activities']) for r in ordered}
    if len(queries) != len(ordered):
        raise ValueError('Duplicate training question')
    bank = ref.fit(queries, *encoder)
    vectors = ref.embed(bank['labels'], *encoder)
    fitted = base.model.fit(bank, torch.stack([vectors[a] for a in bank['labels']]),
                            [r['component'] for r in ordered])
    return base.evaluate(rows, bank, routes, fitted, encoder)


def compare(before, after):
    groups = defaultdict(list)
    for old, new in zip(before, after, strict=True):
        if any(old[k] != new[k] for k in ('id', 'activities', 'material', 'study', 'family')):
            raise ValueError('Different benchmark questions')
        for name in ('all', old['study'], old['family']):
            groups[name].append((old, new))
    results = {}
    for name, pairs in groups.items():
        scores = {}
        for method in base.METHODS:
            ranks = [(base.ranking.rank(a[method], a['activities']),
                      base.ranking.rank(b[method], b['activities'])) for a, b in pairs]
            scores[method] = dict(first=[sum(r[i] == 1 for r in ranks) for i in (0, 1)],
                                  top5=[sum(bool(r[i]) for r in ranks) for i in (0, 1)],
                                  gains=sum(not a and bool(b) for a, b in ranks),
                                  losses=sum(bool(a) and not b for a, b in ranks))
        results[name] = dict(n=len(pairs), **scores)
    return results


def run():
    audit = data.run()
    if audit != ref.read_json(data.REPORT / 'results.json'):
        raise ValueError('Review and pin the current collection before comparison')
    original, _, _, cohorts = data.inventory()
    rows = benchmark(cohorts)
    path = data.LOCAL / 'train.jsonl'
    if data.sha(path) != audit['local_sha256']['train']:
        raise ValueError('Unexpected candidate training data')
    combined = [json.loads(line) for line in path.read_text().splitlines()]
    if combined[:len(original)] != original:
        raise ValueError('Historical bank changed')
    routes = base.graph.inputs()[0]['006d'][1]
    checkpoint = ref.checkpoint_fingerprints(ref.ENCODER)
    if checkpoint != ref.read_json(data.ROOT / 'experiments/005_quality/results.json')['encoder']:
        raise ValueError('Unexpected encoder')
    encoder = ref.load_encoder(ref.ENCODER)
    before, after = [predict(training, rows, routes, encoder) for training in (original, combined)]
    results = compare(before, after)
    old_scores = ref.read_json(data.MIXED.with_name('results.json'))['variants']['material']['scores']['expanded']
    for method in base.METHODS:
        score = results['008E'][method]
        if (score['first'][0], score['top5'][0]) != tuple(old_scores[method][f'hits_at_{i}'] for i in (1, 5)):
            raise ValueError('008E baseline mismatch ' + method)
    # Exploratory sensitivity check chosen after inspecting the primary replay.
    # Keep every historical example and leave out only new construction-only labels.
    reduced = original + [r for r in combined[len(original):] if r['activities'] != ['construction']]
    probe = predict(reduced, rows, routes, encoder)
    variants = dict(before=before, after=after, sensitivity=probe)
    output = data.LOCAL / 'predictions.json'
    ref.write_json(output, variants)
    return dict(training=[len(original), len(combined)], train_sha256=data.sha(path),
                predictions_sha256=data.sha(output), scores=results,
                construction_shortlists={k: sum('construction' in r['neural'] for r in v)
                                         for k, v in variants.items()},
                sensitivity_training=len(reduced), sensitivity=compare(before, probe))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
