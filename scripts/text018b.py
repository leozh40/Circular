"""Reproduce the 018A logits and build nested training lists for property learning."""
import argparse
from itertools import combinations
from pathlib import Path

import torch

from scripts import evaluate018a as prior, evaluate013, ranker008 as model
from scripts.evaluate018a import ROOT, sha, ref, baseline

REPORT = ROOT / 'experiments/018b_properties'
LOCAL = ROOT / 'data/018b'
PLAN = 'f77156fb678e863e8e19879dd751fcb01b9a4712722842150ac262b2495f8a13'
DEFAULT = ROOT / 'data/replay/017b'


def inputs(folder):
    if sha(REPORT / 'protocol.md') != PLAN:
        raise ValueError('018B plan changed')
    if sha(prior.REPORT / 'results.json') != 'b85df3cbb6bf17efce03c25defc0ded9a04102107ab8b260ca8277a0dcb2480d':
        raise ValueError('Expected the original 018A results')
    path = prior.LOCAL / 'predictions.json'
    if sha(path) != ref.read_json(prior.REPORT / 'results.json')['predictions_sha256']:
        raise ValueError('018A predictions changed')
    rows, dev, _ = prior.inputs(folder)
    return rows, dev, {k: v['733'] for k, v in ref.read_json(path).items()}


def vectors(rows, dev):
    if ref.checkpoint_fingerprints(ref.ENCODER) != ref.read_json(ROOT / 'experiments/005_quality/results.json')['encoder']:
        raise ValueError('Unexpected MiniLM checkpoint')
    encoder = ref.load_encoder(ref.ENCODER)
    original, added = rows[:prior.OLD], rows[prior.OLD:]
    names = [r['material'] for r in original + dev] + [a for r in original for a in r['activities']]
    result = ref.embed(names, *encoder)
    extra = {r['material'] for r in added} | {a for r in added for a in r['activities']}
    result.update(ref.embed(extra - result.keys(), *encoder))
    return result


def exclusion_sets():
    return [s for n in (0, 1, 2) for s in combinations(baseline.FOLDS, n)]


def partition(rows, dev, excluded):
    train, held = baseline.split(rows, excluded)
    test = held if excluded else dev
    if {r['component'] for r in train} & {r['component'] for r in test}:
        raise ValueError('Group leakage')
    return sorted(train, key=lambda r: (r['project'], r['material'])), test


def score(train, queries, vectors):
    """Same network and optimiser as support013.predict, retaining logits."""
    bank, groups = evaluate013.material_bank(train, vectors)
    labels = bank['labels']
    z, targets = bank['semantic_train'], bank['semantic_targets']
    activities = torch.stack([vectors[a] for a in labels])
    query = torch.stack([vectors[m] for m in queries])
    values, mask = model.features([m for _, m in bank['training_keys']], z, bank, activities, groups)
    test, supported = model.features(queries, query, bank, activities)
    if not supported.all():
        raise ValueError('Unsupported candidate')
    x, valid, y, centre, scale = model.training_pairs(values, mask, targets)
    scores = []
    with torch.random.fork_rng(devices=[]):
        for seed in model.SEEDS:
            torch.manual_seed(seed)
            net = model.network('neural')
            optimizer = torch.optim.AdamW(net.parameters(), lr=.02, weight_decay=.01)
            for _ in range(100):
                optimizer.zero_grad(set_to_none=True)
                objective = model.loss(net(x).squeeze(-1), valid, y)
                if not torch.isfinite(objective):
                    raise ValueError('Invalid text objective')
                objective.backward()
                optimizer.step()
            with torch.no_grad():
                scores.append(net.eval()((test - centre) / scale).squeeze(-1))
    return dict(logits=torch.stack(scores), similarity=query @ z.T, targets=targets, labels=labels)


def order(scores, labels):
    if not scores.isfinite().all() or labels != sorted(labels):
        raise ValueError('Unexpected scores or labels')
    indices = scores.argsort(dim=1, descending=True, stable=True).tolist()
    return [[labels[j] for j in row] for row in indices]


def run(folder):
    rows, dev, saved = inputs(folder)
    embeddings = vectors(rows, dev)
    cache = {}
    for excluded in exclusion_sets():
        train, test = partition(rows, dev, excluded)
        batch = score(train, [q['material'] for q in test], embeddings)
        labels, logits = batch['labels'], batch.pop('logits')
        batch['base'] = logits.mean(0)
        if len(excluded) < 2:
            control = [saved['grouped_cv'][q['id']] for q in test] if excluded else saved['development']
            orders = {f'neural_{seed}': order(x, labels) for seed, x in zip(model.SEEDS, logits, strict=True)}
            orders['neural'] = order(batch['base'], labels)
            baseline.check_replay(orders, control)
            if [r[:10] for r in orders['neural']] != [r['first_ten'] for r in control]:
                raise ValueError('Top ten drift')
        cache[excluded] = batch
        print('Excluded folds', excluded, 'train', len(train), 'test', len(test), flush=True)
    LOCAL.mkdir(exist_ok=True, parents=True)
    torch.save(cache, LOCAL / 'text.pt')
    print(sha(LOCAL / 'text.pt'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, default=DEFAULT)
    run(parser.parse_args().snapshot)
