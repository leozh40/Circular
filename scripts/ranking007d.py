"""Weighted ridge and paired project-level evaluation for the 007D comparison."""
from collections import Counter, defaultdict
import math

import numpy as np
import torch

from scripts import compatibility007 as graph
from scripts import transfer006 as ref

METHODS = ('cosine', 'ridge', 'cosine_graph', 'ridge_graph')
ALL = ('frequency', 'exact', *METHODS)


def weighted_ridge(x, y, weight, alpha=ref.RIDGE_ALPHA):
    """Solve weighted ridge with an unpenalised intercept in the dual."""
    w = x.new_tensor(weight)
    if (w.shape != (len(x),) or len(y) != len(x) or not len(x)
            or not math.isfinite(alpha) or alpha <= 0
            or not torch.isfinite(w).all() or (w <= 0).any()):
        raise ValueError('Expected one positive, finite weight per row and positive penalty')
    centre_x = (w @ x) / w.sum()
    centre_y = (w @ y) / w.sum()
    scale = w.sqrt()[:, None]
    a = (x - centre_x) * scale
    rhs = (y - centre_y) * scale
    gram = a @ a.T
    gram.diagonal().add_(alpha)
    coef = a.T @ torch.cholesky_solve(rhs, torch.linalg.cholesky(gram))
    return dict(weights=coef, x_mean=centre_x, target_mean=centre_y)


def validate(train, test, views):
    for key in ('component', 'project', 'records', 'groups'):
        def values(rows):
            return [v for r in rows for v in (r[key] if isinstance(r[key], list) else [r[key]])]
        if set(values(train)) & set(values(test)):
            raise ValueError('Split overlap in ' + key)
    expected = {tuple(r['groups']): r for r in train}
    by_key = defaultdict(list)
    for row in views:
        key = tuple(row['groups'])
        if key not in expected or any(row[k] != v for k, v in expected[key].items()):
            raise ValueError('Mismatched training view')
        by_key[key].append(row)
    if len(expected) != len(train) or set(expected) != set(by_key):
        raise ValueError('Incomplete or repeated training group')
    forbidden = {r['material'] for r in test + train}
    for group in by_key.values():
        if (sum(not v['synthetic'] for v in group) != 1
                or len({v['text'] for v in group}) != len(group)
                or any(not math.isclose(v['weight'], 1 / len(group)) for v in group)):
            raise ValueError('Each question must have one original and equal shares')
        for v in group:
            if (v['synthetic'] and v['text'] in forbidden) or (
                    not v['synthetic'] and v['text'] != v['material']):
                raise ValueError('Invalid training text')


def extended_fit(original, train, views, tokenizer, encoder):
    """Use canonical rows for frequency controls, expanded texts for the two semantic methods."""
    canonical = dict(original)
    for r in train:
        key = ('007C:' + r['project'], r['material'])
        if key in canonical:
            raise ValueError('Duplicated project and material')
        canonical[key] = set(r['activities'])
    plain = ref.fit(canonical, tokenizer, encoder)
    samples = [(p, name, name, 1.0) for p, name in sorted(original)]
    samples.extend(('007C:' + r['project'], r['material'], r['text'], r['weight']) for r in views)
    vectors = ref.embed((text for _, _, text, _ in samples), tokenizer, encoder)
    labels = plain['labels']
    x = torch.stack([vectors[text] for _, _, text, _ in samples])
    y = x.new_tensor([[float(a in canonical[p, name]) for a in labels] for p, name, _, _ in samples])
    weights = [w for _, _, _, w in samples]
    if not math.isclose(math.fsum(weights), len(canonical)):
        raise ValueError('Effective training size changed')
    augmented = dict(plain, training_keys=[(p, text) for p, _, text, _ in samples],
                     semantic_train=x, semantic_targets=y, sample_weights=weights,
                     **weighted_ridge(x, y, weights))
    return plain, augmented


def predict(text, vector, model, routes):
    counts = model['counts']
    ranked = {'frequency': ref.exact_rank(Counter(), counts),
              'exact': ref.exact_rank(Counter(model['lookup'].get(text, {})), counts)}
    orders = graph.rankings(vector, model)
    for key, order in zip(('cosine', 'ridge'), graph.METHODS, strict=True):
        full = orders[order]
        ranked[key] = full[:5]
        ranked[key + '_graph'] = [r['activity'] for r in routes.shortlist(text, full)]
    return ranked


def rank(labels, targets):
    return next((i for i, label in enumerate(labels[:5], 1) if label in targets), 0)


def score(rows, method):
    ranks = [rank(r[method], r['activities']) for r in rows]
    n = len(ranks)
    hits = sum(bool(r) for r in ranks)
    return dict(hits_at_1=ranks.count(1), hits_at_5=hits, hit_at_5=hits / n,
                mrr_at_5=sum(1 / r for r in ranks if r) / n)


def paired(left, right, method, other=None):
    """Resample connected components, retaining all questions within each draw."""
    other = other or method
    delta, shared, same = defaultdict(list), [], 0
    seen = set()
    for a, b in zip(left, right, strict=True):
        if a['id'] in seen or any(a[k] != b[k] for k in ('id', 'activities', 'component')):
            raise ValueError('Misaligned paired questions')
        seen.add(a['id'])
        p, q = a[method], b[other]
        before = bool(rank(p, a['activities']))
        after = bool(rank(q, b['activities']))
        delta[a['component']].append(int(after) - int(before))
        same += p[0] == q[0]
        shared.append(len(set(p[:5]) & set(q[:5])))
    if not seen:
        raise ValueError('Empty comparison')
    blocks = [delta[k] for k in sorted(delta)]
    sums = np.array(list(map(sum, blocks)))
    sizes = np.array(list(map(len, blocks)))
    sample = np.random.default_rng(7).integers(len(blocks), size=(10000, len(blocks)))
    estimates = sums[sample].sum(1) / sizes[sample].sum(1)
    return dict(wins=sum(v.count(1) for v in blocks), losses=sum(v.count(-1) for v in blocks),
                delta_hit_at_5=float(sums.sum() / sizes.sum()),
                interval_95=np.quantile(estimates, [.025, .975]).tolist(),
                same_first=same, mean_shared_at_5=sum(shared) / len(shared))
