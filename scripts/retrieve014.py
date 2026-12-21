"""Generate out-of-group top tens, including nested training lists for stage two."""
import json
from itertools import combinations

import torch

from scripts import evaluate013 as prior, support013 as first, ranker008 as model
from scripts import review010, transfer006 as ref
from scripts.lexical014 import lexical_scores
from scripts.recipient004 import fit_refit, score_refit
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/014_reranking'
LOCAL = ROOT / 'data/014'
PLAN = '066e3a0225b8084a4a84d54f6d87751b9165f5d7f2e1994d60e8f87335ad1025'
REFERENCE = 'c638cdee2a820333a67f6952b800fe6a7463e045f27afc5d146388a51419cc38'
FOLDS = range(5)


def inputs():
    if sha(REPORT / 'protocol.md') != PLAN or sha(prior.REPORT / 'results.json') != REFERENCE:
        raise ValueError('Study specification or reference changed')
    path = prior.LOCAL / 'predictions.json'
    if sha(path) != ref.read_json(prior.REPORT / 'results.json')['predictions_sha256']:
        raise ValueError('Changed 013 predictions')
    (_, records), questions, _ = review010.inputs()
    saved = ref.read_json(path)
    fold = first.folds(records)
    indexed = [dict(row, id=i, fold=fold[row['component']]) for i, row in enumerate(records)]
    for key, rows in [('grouped_cv', indexed), ('development', questions)]:
        for arm in ('509', '612'):
            for r, old in zip(rows, saved[key][arm], strict=True):
                if any(old[k] != value for k, value in r.items()):
                    raise ValueError('Misaligned benchmark')
    return indexed, questions, saved


def split(records, excluded):
    train = [r for r in records if r['fold'] not in excluded]
    held = [r for r in records if r['fold'] in excluded]
    if {r['component'] for r in train} & {r['component'] for r in held}:
        raise ValueError('Groups cross fold boundaries')
    return train, held


def retrieve(records, names, vectors):
    bank, groups = prior.material_bank(records, vectors)
    labels = bank['labels']
    texts = [m for _, m in bank['training_keys']]
    train, targets = bank['semantic_train'], bank['semantic_targets']
    activities = torch.stack([vectors[a] for a in labels])
    query = torch.stack([vectors[m] for m in names])
    x, mask = model.features(texts, train, bank, activities, groups)
    test, supported = model.features(names, query, bank, activities)
    if not supported.all() or len(labels) < 10:
        raise ValueError('Insufficient candidate support')
    orders = first.predict(x, mask, targets, test, labels)
    ridge = score_refit(query, fit_refit(train, targets))
    lexical = lexical_scores(texts, targets, names)
    values = torch.cat((test, ridge.unsqueeze(-1), lexical.unsqueeze(-1)), dim=2)
    lookup = {name: j for j, name in enumerate(labels)}
    out = []
    for i, ranking in enumerate(orders['neural']):
        top = ranking[:10]
        scores = values[i, [lookup[a] for a in top]]
        out.append(dict(candidates=top, features=scores.tolist()))
    return out, orders


def check_replay(orders, rows):
    for i, row in enumerate(rows):
        for k, lists in orders.items():
            if lists[i][:5] != row[k]:
                raise ValueError('First-stage shortlist changed')
        pos = next((j for j, a in enumerate(orders['neural'][i], 1) if a in row['activities']), None)
        if pos != row['position']:
            raise ValueError('First-stage rank changed')


def generate():
    records, questions, saved = inputs()
    if {r['component'] for r in records} & {r['component'] for r in questions}:
        raise ValueError('Historical group in training')
    expected = ref.read_json(ROOT / 'experiments/005_quality/results.json')['encoder']
    if ref.checkpoint_fingerprints(ref.ENCODER) != expected:
        raise ValueError('Unexpected encoder')
    encoder = ref.load_encoder(ref.ENCODER)
    strings = [r['material'] for r in records + questions] + [a for r in records for a in r['activities']]
    vectors = ref.embed(strings, *encoder)
    dev, orders = retrieve(records, [q['material'] for q in questions], vectors)
    check_replay(orders, saved['development']['612'])
    lists = {'development': dev}
    for size in (1, 2):
        for excluded in combinations(FOLDS, size):
            train, held = split(records, excluded)
            output, orders = retrieve(train, [r['material'] for r in held], vectors)
            if size == 1:
                check_replay(orders, [saved['grouped_cv']['612'][r['id']] for r in held])
            key = '-'.join(map(str, excluded))
            lists[key] = {str(r['id']): item for r, item in zip(held, output, strict=True)}
            print('Excluded', key, 'training rows', len(train), flush=True)
    LOCAL.mkdir(exist_ok=True, parents=True)
    path = LOCAL / 'lists.json'
    path.write_text(json.dumps(lists, separators=(',', ':')), encoding='utf-8')
    print('Lists', sha(path), flush=True)


if __name__ == '__main__':
    generate()
