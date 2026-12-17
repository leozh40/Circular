"""Replay historical rankings with a source-linked compatibility graph."""
import argparse
import csv
import json

import torch

from scripts import retrain006d as d, transfer006 as b
from scripts.graph007 import Graph, profile
from scripts.guards006 import overlap_flags
from scripts.recipient004 import score_refit

REPORT = b.ROOT / 'experiments/007_compatibility'
LOCAL = b.ROOT / 'data/007'
LOCK = 'db93304f6b882688361e17d33f28ab0d92977b81ae86ac707f6dee2c3cb9b00b'
METHODS = ('semantic_max_cosine', 'minilm_ridge')


def check_inputs():
    d.verify()
    if b.digest(REPORT / 'lock.json') != LOCK:
        raise ValueError('Changed 007 study lock')
    for name, checksum in b.read_json(REPORT / 'lock.json').items():
        if b.digest(b.ROOT / name) != checksum:
            raise ValueError(f'Changed study file {name}')
    old = b.read_json(b.ROOT / 'experiments/005_quality/results.json')
    if (b.digest(b.SOURCE) != b.SOURCE_HASH or b.rule_hashes() != old['rules_sha256']
            or b.checkpoint_fingerprints(b.ENCODER) != old['encoder']
            or b.RIDGE_ALPHA != old['ridge_alpha']):
        raise ValueError('Check 005 data, encoder and rules')


def screen(rows, prior):
    if not rows or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Missing or duplicate case')
    history = list(prior)
    for row in rows:
        if (not row['id'].startswith('n') or row['country'] == 'JP'
                or not row['url'].startswith('https://') or not all(row[key].strip() for key in
                    ('material', 'activity', 'supplier', 'recipient', 'project', 'note', 'output'))):
            raise ValueError('Invalid project')
        flags = overlap_flags([dict(row, location=row.get('location', ''))], history)
        if flags:
            raise ValueError(f'Check overlap before evaluation: {flags}')
        history.append(row)


def inputs():
    check_inputs()
    locked, eu, japan, _ = b.cases()
    add = b.read_json(d.REPORT / 'additions.json')
    earlier = b.read_json(d.REPORT / 'fresh.json')
    replay = [r for r in earlier if r['id'] != 't06']
    prior = b.read_json(b.ROOT / 'data/005/evidence.json')['records'] + locked
    d.screen(add, replay, prior)
    new = b.read_json(REPORT / 'new.json')
    screen(new, prior + add + earlier)
    with b.SOURCE.open(encoding='utf-8', newline='') as handle:
        old = b.group([b.classify(r) for r in csv.DictReader(handle)])
    reference = b.training_sets(old, eu)['expanded']
    candidate = {key: set(labels) for key, labels in reference.items()}
    for r in add:
        key = ('006D:' + b.normalize(r['project']), b.canonical(r['material']))
        candidate.setdefault(key, set()).add(b.normalize(r['activity']))
    return ({'006': (reference, Graph(eu)), '006d': (candidate, Graph(eu + add))},
            {'japan_replay': japan, '006d_replay': replay, 'new': new})


def rankings(vector, fitted):
    labels = fitted['labels']
    similarities = fitted['semantic_train'] @ vector
    values = similarities[:, None].masked_fill(~fitted['semantic_targets'].bool(), -torch.inf)
    cosine = dict(zip(labels, values.amax(dim=0).tolist(), strict=True))
    ridge = dict(zip(labels, score_refit(vector, fitted).tolist(), strict=True))
    return {
        'semantic_max_cosine': sorted(labels, key=lambda x: (-cosine[x], -fitted['counts'][x], x)),
        'minilm_ridge': sorted(labels, key=lambda x: (-ridge[x], x)),
    }


def predict(name, vector, model, graph):
    result = {}
    for method, order in rankings(vector, model).items():
        before = [graph.explain(name, label) for label in order[:5]]
        after = graph.shortlist(name, order)
        result[method] = {'before': before, 'after': after}
    return result


def rank(target, options):
    return next((i for i, row in enumerate(options, 1) if row['activity'] == target), 0)


def metrics(rows, method):
    def scores(key):
        positions = [rank(r['target'], r[method][key]) for r in rows]
        return {'hits_at_1': positions.count(1), 'hits_at_5': sum(bool(i) for i in positions),
                'hit_at_5': sum(bool(i) for i in positions) / len(rows),
                'mrr_at_5': sum(1 / i for i in positions if i) / len(rows)}

    summary = {key: scores(key) for key in ('before', 'after')}
    wins = losses = displaced = remaining = changed = supported = 0
    for row in rows:
        before, after = row[method]['before'], row[method]['after']
        a, z = rank(row['target'], before), rank(row['target'], after)
        wins += bool(z and not a)
        losses += bool(a and not z)
        changed += before != after
        supported += any(r['status'] == 'supported' for r in after)
        displaced += sum(r['status'] == 'conflict' and r not in after for r in before)
        remaining += sum(r['status'] == 'conflict' for r in after)
    return dict(summary, wins=wins, losses=losses, changed_lists=changed,
                lists_with_support=supported, conflicts_displaced=displaced,
                conflicts_remaining=remaining)


def evaluate(test, vectors, model, graph):
    rows = []
    for case in test:
        name = b.canonical(case['material'])
        suggestions = predict(name, vectors[name], model, graph)
        target = b.normalize(case['activity'])
        rows.append(dict(id=case['id'], material=name, target=target, **suggestions))
    report = {'questions': len(rows), 'covered': sum(r['target'] in model['labels'] for r in rows),
              'target_conflicts': sum(graph.explain(r['material'], r['target'])['status'] == 'conflict'
                                      for r in rows)}
    report.update({method: metrics(rows, method) for method in METHODS})
    return report, rows


def run(text=None):
    training, cohorts = inputs()
    tokenizer, encoder = b.load_encoder(b.ENCODER)
    reference = b.read_json(d.REPORT / 'results.json')['activities']
    models = {k: (b.fit(q, tokenizer, encoder), g) for k, (q, g) in training.items()}
    if text is not None:
        name = b.canonical(text)
        if not name:
            raise ValueError('Enter a material')
        vector = b.embed([name], tokenizer, encoder)[name]
        return {'material': name, 'profile': profile(name),
                'warning': 'Rules compare examples only. Check specifications and actual demand.',
                'status_key': {'supported': 'Similar input to a cited example',
                               'conflict': 'Mismatch with the cited route only',
                               'unknown': 'No applicable rule'},
                **{k: predict(name, vector, *pair) for k, pair in models.items()}}

    result = {'lock_sha256': LOCK}
    predictions = {}
    for cohort, cases in cohorts.items():
        vectors = b.embed((b.canonical(r['material']) for r in cases), tokenizer, encoder)
        result[cohort], predictions[cohort] = {}, {}
        for key, (model, graph) in models.items():
            report, rows = evaluate(cases, vectors, model, graph)
            if cohort != 'new':
                previous = reference['fresh' if cohort == '006d_replay' else cohort][key]
                if (report['covered'] != previous['covered'] or any(
                        report[m]['before'] != previous[m] for m in METHODS)):
                    raise ValueError(f'Baseline mismatch for {cohort}, {key}')
            result[cohort][key], predictions[cohort][key] = report, rows
    LOCAL.mkdir(exist_ok=True)
    b.write_json(LOCAL / 'predictions.json', predictions)
    b.write_json(REPORT / 'results.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--material')
    print(json.dumps(run(parser.parse_args().material), indent=2))
