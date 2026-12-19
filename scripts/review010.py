"""Separate the effects of retrieval and refitting in the 009D development replay."""
from collections import Counter
import csv

import torch

from scripts import expand009d as data, ranker008 as model, ranking007d as rank
from scripts import transfer006 as ref, weight010
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/010_architecture'
LOCAL = ROOT / 'data/010'
LOCK = 'a59f857a5f8d835e91c2e58b4546791554730c54a796662b42461ccdb7329579'
ARMS = ('original', 'bank_only', 'refit_only', 'expanded', 'equal_project')
FIELDS = ('id', 'component', 'study', 'family', 'material', 'activities')


def inputs():
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Study lock changed')
    for name, checksum in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / name) != checksum:
            raise ValueError('Study input changed ' + name)
    checks = ref.read_json(data.REPORT / 'results.json')['local_sha256']
    comparison = ref.read_json(data.REPORT / 'comparison.json')
    banks = []
    for name in ('previous', 'train'):
        path = data.LOCAL / (name + '.jsonl')
        if sha(path) != checks[name]:
            raise ValueError('Training data changed ' + name)
        banks.append(data.read_lines(path))
    if list(map(len, banks)) != [509, 612] or banks[1][:509] != banks[0]:
        raise ValueError('Unexpected training bank')
    path = data.LOCAL / 'predictions.json'
    if sha(path) != comparison['predictions_sha256']:
        raise ValueError('Unexpected 009D replay')
    saved = ref.read_json(path)
    # Strip all historical predictions before inference. Only material enters the encoder.
    rows = [{k: r[k] for k in FIELDS} for r in saved['previous']]
    if len(rows) != 180 or len(set(r['id'] for r in rows)) != len(rows):
        raise ValueError('Invalid question set')
    return banks, rows, saved


def prepare(records, encoder):
    ordered = sorted(records, key=lambda r: (r['project'], r['material']))
    queries = {(r['project'], r['material']): set(r['activities']) for r in ordered}
    if len(queries) != len(records):
        raise ValueError('Duplicate project and input')
    return ref.fit(queries, *encoder), [r['component'] for r in ordered]


def predict(rows, vectors, bank, fitted):
    orders = model.predict([r['material'] for r in rows], vectors, bank, fitted)
    return [{**r, **{k: v[i] for k, v in orders.items()}} for i, r in enumerate(rows)]


def check_replay(rows, saved):
    for actual, expected in zip(rows, saved, strict=True):
        if any(expected[k] != v for k, v in actual.items()):
            raise ValueError('Replay mismatch ' + str(actual['id']))


def evaluate(banks, rows, saved):
    checkpoint = ref.read_json(ROOT / 'experiments/005_quality/results.json')['encoder']
    if ref.checkpoint_fingerprints(ref.ENCODER) != checkpoint:
        raise ValueError('Unexpected encoder')
    encoder = ref.load_encoder(ref.ENCODER)
    (old, g0), (new, g1) = [prepare(t, encoder) for t in banks]
    if old['labels'] != new['labels'] or len(old['labels']) != 137:
        raise ValueError('Cannot cross different activity vocabularies')
    labels = old['labels']
    embeddings = ref.embed(labels, *encoder)
    activities = torch.stack([embeddings[a] for a in labels])
    texts = ref.embed([r['material'] for r in rows], *encoder)
    vectors = torch.stack([texts[r['material']] for r in rows])
    a, b = model.fit(old, activities, g0), model.fit(new, activities, g1)
    original = predict(rows, vectors, old, a)
    expanded = predict(rows, vectors, new, b)
    check_replay(original, saved['previous'])
    check_replay(expanded, saved['full'])
    projects = [p for p, _ in new['training_keys']]
    weighted = weight010.fit(new, activities, g1, projects)
    if not all(torch.equal(b[k], weighted[k]) for k in ('centre', 'scale')):
        raise ValueError('Weighting changed preprocessing')
    return dict(original=original, bank_only=predict(rows, vectors, new, a),
                refit_only=predict(rows, vectors, old, b), expanded=expanded,
                equal_project=predict(rows, vectors, new, weighted))


def trace(predictions):
    """Crossed outcomes for questions whose original and expanded hits differ."""
    changes = {'lost': Counter(), 'gained': Counter()}
    for group in zip(*(predictions[k] for k in ARMS), strict=True):
        if any(any(row[k] != group[0][k] for k in FIELDS) for row in group[1:]):
            raise ValueError('Misaligned questions')
        start, bank, refit, end, _ = [bool(rank.rank(r['neural'], r['activities'])) for r in group]
        if start != end:
            key = {(True, False): 'bank_only', (False, True): 'refit_only',
                   (True, True): 'either', (False, False): 'combined_only'}[bank == end, refit == end]
            changes['lost' if start else 'gained'][key] += 1
    return {k: dict(v) for k, v in changes.items()}


def concentration(predictions):
    """Post-hoc inspection of suggestions entering shortlists on wood losses."""
    original = predictions['original']
    cases = [i for i, r in enumerate(original) if r['family'] == 'wood']
    result = {}
    for arm, group in predictions.items():
        lost = [i for i in cases if rank.rank(original[i]['neural'], original[i]['activities'])
                and not rank.rank(group[i]['neural'], group[i]['activities'])]
        entrants = Counter(label for i in lost for label in group[i]['neural']
                           if label not in original[i]['neural'])
        result[arm] = dict(wood_cases=len(cases), wood_losses=len(lost),
                           entrants_on_losses=dict(entrants),
                           coffin_manufacturing_on_wood=sum('coffin manufacturing' in group[i]['neural'] for i in cases))
    return result


def summarize(predictions):
    transitions = trace(predictions)
    result = {}
    for arm, rows in predictions.items():
        def breakdown(key):
            return {k: rank.score([r for r in rows if r[key] == k], 'neural')
                    for k in sorted({r[key] for r in rows})}

        result[arm] = dict(neural=rank.score(rows, 'neural'), linear=rank.score(rows, 'linear'),
                           seeds=[rank.score(rows, f'neural_{s}')['hits_at_5'] for s in model.SEEDS],
                           family=breakdown('family'), study=breakdown('study'),
                           paired={k: rank.paired(predictions[k], rows, 'neural')
                                   for k in ('original', 'expanded') if k != arm})
    return dict(lock=LOCK, questions=len(predictions['original']),
                groups=len({r['component'] for r in predictions['original']}),
                transitions=transitions, arms=result, exploratory=concentration(predictions))


def run():
    predictions = evaluate(*inputs())
    results = summarize(predictions)
    LOCAL.mkdir(exist_ok=True, parents=True)
    path = LOCAL / 'Circular-010-comparison.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['ID', 'Family', 'Material', 'Recorded uses', *ARMS])
        for group in zip(*(predictions[k] for k in ARMS), strict=True):
            r = group[0]
            writer.writerow([r['id'], r['family'], r['material'], ' | '.join(r['activities']),
                             *(rank.rank(row['neural'], row['activities']) or 'miss' for row in group)])
    results['comparison_sha256'] = sha(path)
    ref.write_json(LOCAL / 'predictions.json', predictions)
    ref.write_json(REPORT / 'results.json', results)
    return results


if __name__ == '__main__':
    run()
