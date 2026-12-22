"""Audit alternatives on the original 018A grouped questions without neural refitting."""
import argparse
from pathlib import Path

import torch

from scripts import evaluate018b, lexical014, recipient004, text018b as text
from scripts.text018b import ROOT, sha, ref, prior

REPORT = ROOT / 'experiments/020_intake'


def order(scores, counts, labels):
    """Use training frequency then alphabetical order to break exact ties."""
    if not scores.isfinite().all() or labels != sorted(labels):
        raise ValueError('Nonfinite score or unsorted vocabulary')
    indices = counts.argsort(descending=True, stable=True)
    by_score = scores[:, indices].argsort(dim=1, descending=True, stable=True)
    return [[labels[j] for j in row] for row in indices[by_score[:, :5]].tolist()]


def compare(folder):
    torch.set_num_threads(2)
    rows, dev, saved = text.inputs(folder)
    reference = saved['grouped_cv']
    cache = evaluate018b.load_cache()
    path = text.LOCAL / 'predictions.json'
    if sha(path) != ref.read_json(text.REPORT / 'results.json')['predictions_sha256']:
        raise ValueError('018B prediction hash changed')
    properties = ref.read_json(path)['grouped_cv']
    vectors = text.vectors(rows, dev)
    results = []
    for fold in text.baseline.FOLDS:
        train, test = text.partition(rows, dev, (fold,))
        batch = cache[(fold,)]
        labels, y = batch['labels'], batch['targets']
        if not torch.equal(y, torch.tensor([[a in r['activities'] for a in labels] for r in train])):
            raise ValueError('Training alignment changed')
        names = [r['material'] for r in train]
        queries = [r['material'] for r in test]
        x = torch.stack([vectors[m] for m in names])
        z = torch.stack([vectors[m] for m in queries])
        counts = y.sum(0)
        cos = batch['similarity']
        if not torch.allclose(z @ x.T, cos, atol=1e-6):
            raise ValueError('Misaligned similarities')
        scores = {
            'frequency': counts.expand(len(test), -1),
            'lexical': lexical014.lexical_scores(names, y, queries),
            'nearest': torch.stack([cos[:, mask].amax(1) for mask in y.T.bool()], dim=1),
            'ridge': recipient004.score_refit(z, recipient004.fit_refit(x, y)),
        }
        lists = {k: order(v, counts, labels) for k, v in scores.items()}
        for i, row in enumerate(test):
            idx = row['id']
            old = reference[idx]
            if old['id'] != idx or old['material'] != queries[i]:
                raise ValueError('Question order changed')
            item = dict(old, **{k: v[i] for k, v in lists.items()})
            for method in ('four_linear', 'four_neural'):
                arm = properties[method][idx]
                if any(arm[k] != old[k] for k in ('id', 'material', 'activities', 'component')):
                    raise ValueError('Property predictions misaligned')
                item[method] = arm['neural']
            results.append(item)
    results.sort(key=lambda r: r['id'])
    if [r['id'] for r in results] != list(range(733)):
        raise ValueError('Incomplete grouped replay')
    methods = [*scores, 'neural', 'four_linear', 'four_neural']
    return {k: dict(**prior.rank.score(results, k),
                    vs_text=prior.rank.paired(results, results, 'neural', k))
            for k in methods}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, default=text.DEFAULT)
    report = compare(parser.parse_args().snapshot)
    ref.write_json(REPORT / 'comparison.json', report)
    for method, metrics in report.items():
        print(method, metrics['hits_at_1'], metrics['hits_at_5'], metrics['vs_text']['interval_95'])
