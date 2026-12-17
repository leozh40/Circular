"""Run the locked 006D activity and transfer experiments without changing 006."""
import csv
import json
import re

import torch

from scripts import routes006d, transfer006 as base
from scripts.guards006 import overlap_flags
from scripts.import006d import LOCAL, MANIFEST, PIN, REPORT
from scripts.pipeline006c import ROOT, digest, read

LOCK = 'e189cb3b48dbb1884279a4c7731b9f79a90688f3bdb14ed178ef67941921a6d1'


def verify():
    if digest(REPORT / 'lock.json') != LOCK:
        raise ValueError('Changed 006D protocol lock')
    for name, expected in read(REPORT / 'lock.json').items():
        if digest(REPORT / name) != expected:
            raise ValueError(f'Changed 006D input {name}')


def split(earlier, later):
    prior = {row[0] for row in earlier}
    returning, new = [], []
    for row in later:
        (returning if row[0] in prior else new).append(row)
    return returning, new


def recycling_rows(staged, projected, origins):
    """Post-hoc audit only. Never pass treatment labels to the model."""
    for item, row in zip(staged, projected, strict=True):
        if (item['origin_id'], item['destination_id'], item['code']) != row[:3]:
            raise ValueError('Recycling audit requires aligned 2025 projection')
        if row[0] in origins and any(re.search(r'\breciclaje\b', t, re.I) for t in item['treatments']):
            yield row


def destinations():
    info = read(REPORT / 'import.json')

    def load(year):
        path = LOCAL / f'{year}.jsonl'
        if digest(path) != info[year]['sha256']:
            raise ValueError('Run the pinned 006D import')
        with path.open(encoding='utf-8') as f:
            return [tuple(json.loads(line)) for line in f]

    earlier = load('2024')
    later = load('2025')
    returning, new = split(earlier, later)
    result = {name: routes006d.run(train, new, LOCAL / f'{name}.npz')
              for name, train in [('forward_2024', earlier), ('concurrent_2025', returning)]}
    staged = ROOT / 'data/006c' / PIN / 'cl_sinader_2025.jsonl'
    if digest(MANIFEST) != PIN or digest(staged) != read(MANIFEST)['sources']['cl_sinader_2025']['output_sha256']:
        raise ValueError('Changed 006C source')
    with staged.open(encoding='utf-8') as stream:
        subset = recycling_rows(map(json.loads, stream), later, {r[0] for r in new})
        result['posthoc_recycling'] = routes006d.run(earlier, subset, LOCAL / 'posthoc.npz')
    return result


def screen(add, fresh, prior):
    for rows, prefix, size in [(add, 'd', 8), (fresh, 't', 5)]:
        if [r['id'] for r in rows] != [f'{prefix}{i:02d}' for i in range(1, size + 1)]:
            raise ValueError('Unexpected case membership')
        for r in rows:
            if r['country'] == 'JP' or not r['url'].startswith('https://') or not all(
                    r[key].strip() for key in ('project', 'recipient', 'material', 'activity', 'output', 'note')):
                raise ValueError('Invalid or held-out case')
        flags = overlap_flags([dict(r, location='') for r in rows], prior)
        if flags:
            raise ValueError(f'Possible overlap: {flags}')
        prior = prior + rows


def activities():
    locked, eu, japan, _ = base.cases()
    previous = read(ROOT / 'experiments/005_quality/results.json')
    fingerprint = base.checkpoint_fingerprints(base.ENCODER)
    if (digest(base.SOURCE) != base.SOURCE_HASH or previous['rules_sha256'] != base.rule_hashes()
            or previous['encoder'] != fingerprint or previous['ridge_alpha'] != base.RIDGE_ALPHA):
        raise ValueError('Reference input or encoder changed')
    add = read(REPORT / 'additions.json')
    fresh = [r for r in read(REPORT / 'fresh.json') if r['id'] != 't06']
    screen(add, fresh, read(ROOT / 'data/005/evidence.json')['records'] + locked)
    with base.SOURCE.open(encoding='utf-8', newline='') as handle:
        old = base.group([base.classify(r) for r in csv.DictReader(handle)])
    original = base.training_sets(old, eu)['expanded']
    expanded = {key: set(labels) for key, labels in original.items()}
    for r in add:
        key = ('006D:' + base.normalize(r['project']), base.canonical(r['material']))
        expanded.setdefault(key, set()).add(base.normalize(r['activity']))
    tokenizer, encoder = base.load_encoder(base.ENCODER)
    fits = {name: base.fit(rows, tokenizer, encoder)
            for name, rows in [('006', original), ('006d', expanded)]}
    report = {'training': {k: {'questions': len(v['training_keys']), 'labels': len(v['labels'])}
                           for k, v in fits.items()}, 'new_projects': len({r['project'] for r in add})}
    for cohort, rows in [('fresh', fresh), ('japan_replay', japan)]:
        test = [dict(r, scope=r.get('scope', 'activity_only')) for r in rows]
        vectors = base.embed((base.canonical(r['material']) for r in test), tokenizer, encoder)
        predictions = {k: base.score(test, vectors, fitted) for k, fitted in fits.items()}
        report[cohort] = {k: base.summary(v) for k, v in predictions.items()}
        report[cohort]['paired'] = base.paired(predictions['006'], predictions['006d'])
        base.write_json(LOCAL / f'{cohort}.json', predictions)
    if report['japan_replay']['006'] != read(base.REPORT / 'results.json')['all']['expanded']:
        raise ValueError('006 replay mismatch')
    torch.save({'model': fits['006d'], 'lock': LOCK, 'base_lock': base.LOCK,
                'encoder': fingerprint, 'rules': base.rule_hashes(), 'ridge_alpha': base.RIDGE_ALPHA},
               LOCAL / 'candidate.pt')
    return report


def run():
    verify()
    result = {'protocol_sha256': LOCK, 'destinations': destinations(), 'activities': activities()}
    base.write_json(REPORT / 'results.json', result)


if __name__ == '__main__':
    run()
