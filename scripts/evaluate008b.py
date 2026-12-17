"""Compare original and normalized queries, keeping the 008 rankers fixed."""
from collections import Counter
import csv
import json

import numpy as np
import torch

from scripts import evaluate008 as base, prepare007c as prep, ranking007d as rank
from scripts import transfer006 as ref
from scripts.names008b import Normalizer
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/008b_material_names'
LOCAL = ROOT / 'data/008b'
LOCK = '1c28fd0b05a67ae659bb2af6d2f988f96357f5167f903a38973c23238ac583b7'
FIELDS = ('material', 'probe')
MODES = ('raw', 'normalized')


def verify():
    base.verify()
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Changed study lock')
    for name, checksum in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / name) != checksum:
            raise ValueError('Changed study input ' + name)


def screen(rows, prior):
    # Check both documents, including URL fragments and role swaps.
    keys = set()
    for r in prior:
        if {'project', 'supplier', 'recipient', 'url'} <= r.keys():
            keys.update(prep.identifiers(r))
    alternates = []
    first_keys = keys.copy()
    for r in rows:
        other = r['alternate_url']
        doc = ('document', prep.document(other))
        if (not other.startswith('https://') or doc in keys or doc in prep.identifiers(r)
                or r['material'] == r['probe']):
            raise ValueError('Invalid alternate evidence ' + r['id'])
        keys.add(doc)
        alternates.append(dict(r, url=other))
    # Include all alternate URLs as protected keys for the first URL pass.
    base.screen(rows, prior, keys)
    base.screen(alternates, prior, first_keys)


def cases(earlier):
    rows = ref.read_json(REPORT / 'cases.json')
    if (len({r['id'] for r in rows}) != 16 or
            Counter(r['family'] for r in rows) != {k: 4 for k in base.FAMILIES}):
        raise ValueError('Unexpected case membership')
    # base.cases() already verified the local 007B hashes.
    prior = prep.source.previous() + earlier
    for name in ('annotations', 'maestri'):
        prior.extend(json.loads(line) for line in (prep.PARENT / (name + '.jsonl')).read_text().splitlines())
    screen(rows, prior)
    return rows, len(prior)


def prepare(old, routes):
    train, _, views = base.previous.prepared()
    if old != prep.reference():
        raise ValueError('Changed historical bank')
    queries, groups = base.training(old, train)
    encoder = ref.load_encoder(ref.ENCODER)
    bank = ref.fit(queries, *encoder)
    labels = bank['labels']
    vectors = ref.embed(labels, *encoder)
    fitted = base.model.fit(bank, torch.stack([vectors[a] for a in labels]), groups)
    normalize = Normalizer(bank['lookup'], views)
    return normalize, (bank, routes, fitted, encoder)


def predict(sources, normalize, fit):
    # Encode identical strings once across all four conditions.
    queries = []
    for mode in MODES:
        for field in FIELDS:
            for r in sources:
                text = r[field] if mode == 'raw' else normalize(r[field])
                queries.append(dict(id=r['id'], component=r['id'], family=r['family'],
                                    material=text, activities=[r['activity']]))
    predictions = iter(base.evaluate(queries, *fit))
    return {m: {f: [next(predictions) for _ in sources] for f in FIELDS} for m in MODES}


def matched(data):
    conditions = [data[m][f] for m in MODES for f in FIELDS]
    seen = set()
    for a, *rest in zip(*conditions, strict=True):
        if a['id'] in seen or any(r[k] != a[k] for r in rest for k in ('id', 'activities', 'family')):
            raise ValueError('Unpaired predictions')
        seen.add(a['id'])
    if not seen:
        raise ValueError('Empty evaluation')


def compare(before, after):
    if not len(before) or len(before) != len(after):
        raise ValueError('Unpaired outcomes')
    delta = np.array(after, dtype=int) - np.array(before, dtype=int)
    draws = np.random.default_rng(7).integers(len(delta), size=(10000, len(delta)))
    return dict(wins=int((delta > 0).sum()), losses=int((delta < 0).sum()),
                change=float(delta.mean()), interval_95=np.quantile(delta[draws].mean(1), [.025, .975]).tolist())


def summarize(data, labels):
    matched(data)
    rows = data['raw']['material']
    covered = [bool(set(r['activities']) & set(labels)) for r in rows]
    results = {}
    for method in base.METHODS:
        both = {}
        stats = {}
        for mode, pair in data.items():
            first, second = pair['material'], pair['probe']
            both[mode] = [all(rank.rank(r[method], r['activities']) for r in (a, b))
                          for a, b in zip(first, second, strict=True)]
            stats[mode] = dict(both=sum(both[mode]), first=rank.score(first, method),
                               second=rank.score(second, method),
                               same_first=sum(a[method][0] == b[method][0] for a, b in zip(first, second)),
                               mean_shared_at_5=sum(len(set(a[method]) & set(b[method]))
                                                    for a, b in zip(first, second)) / len(rows))
        results[method] = dict(**stats, **compare(both['raw'], both['normalized']))
        subsets = {f: [r['family'] == f for r in rows] for f in base.FAMILIES}
        subsets['covered'] = covered
        results[method]['subsets'] = {
            key: dict(questions=sum(mask), **{m: sum(hit and keep for hit, keep in zip(both[m], mask))
                                              for m in MODES}) for key, mask in subsets.items()}
    changed = {f: sum(a['material'] != b['material'] for a, b in zip(data['raw'][f], data['normalized'][f]))
               for f in FIELDS}
    merged = sum(a['material'] == b['material'] for a, b in zip(data['normalized']['material'],
                                                               data['normalized']['probe']))
    return dict(questions=len(rows), covered=sum(covered), changed=changed, collapsed=merged, methods=results)


def export(data, sources):
    path = LOCAL / 'Circular-008B-comparison.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['ID', 'Project', 'Family', 'Documented activity', 'Method', 'Input',
                         'First description', 'First rank', 'Second description', 'Second rank',
                         'Hit on both', 'First shortlist', 'Second shortlist', 'Source A', 'Source B'])
        for i, r in enumerate(sources):
            for method in base.METHODS:
                for mode in MODES:
                    a, b = (data[mode][field][i] for field in FIELDS)
                    x, y = (rank.rank(q[method], q['activities']) for q in (a, b))
                    writer.writerow([r['id'], r['project'], r['family'], r['activity'], method, mode,
                                     a['material'], x or 'miss', b['material'], y or 'miss',
                                     int(bool(x and y)), ' | '.join(a[method]), ' | '.join(b[method]),
                                     r['url'], r['alternate_url']])
    return sha(path)


def score_cases(earlier, sources, old, routes):
    """Refit and score fixed cases. Only run() performs the full evidence audit."""
    normalize, fit = prepare(old, routes)
    replay = predict(earlier, normalize, fit)
    previous = ref.read_json(base.REPORT / 'results.json')
    for field, key in zip(FIELDS, ('full', 'probes'), strict=True):
        if base.scores(replay['raw'][field]) != previous[key]:
            raise ValueError('008 baseline mismatch')
    for key, expected in previous['seeds'].items():
        if rank.score(replay['raw']['material'], key) != expected:
            raise ValueError('008 seed mismatch')
    data = predict(sources, normalize, fit)
    labels = fit[0]['labels']
    result = dict(lock=LOCK, names=len(normalize.names),
                  training_aliases=len(normalize.aliases), terms=len(normalize.rules), whole=len(normalize.whole),
                  fresh=summarize(data, labels), replay=summarize(replay, labels))
    LOCAL.mkdir(parents=True, exist_ok=True)
    result['comparison_sha256'] = export(data, sources)
    ref.write_json(LOCAL / 'predictions.json', dict(fresh=data, replay=replay))
    return result


def run():
    verify()
    earlier = base.cases()
    sources, prior_count = cases(earlier)
    baselines, _ = base.graph.inputs()
    result = score_cases(earlier, sources, *baselines['006d'])
    ref.write_json(LOCAL / 'screening.json', dict(lock=LOCK, prior_records=prior_count))
    ref.write_json(REPORT / 'results.json', result)
    return result


if __name__ == '__main__':
    run()
