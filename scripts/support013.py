"""Estimate candidate support using one best match per connected group."""
import hashlib

import torch

from scripts import ranker008 as model


def folds(records):
    groups = {r['component'] for r in records}
    if len(groups) < 5:
        raise ValueError('Expected at least five independent groups')
    ordered = sorted(groups, key=lambda g: hashlib.sha256(g.encode()).digest())
    return {group: i % 5 for i, group in enumerate(ordered)}


def grouped(values, available, vectors, bank, groups, training=False):
    """Replace only the mean similarity and log count in the 008 features."""
    train = bank['semantic_train']
    targets = bank['semantic_targets'].bool()
    if len(groups) != len(train) or (training and not torch.equal(vectors, train)):
        raise ValueError('Misaligned group rows')
    similarity = vectors @ train.T
    ids = {g: i for i, g in enumerate(sorted(set(groups)))}
    index = torch.tensor([ids[g] for g in groups])
    if training:
        similarity.masked_fill_(index[:, None] == index[None, :], -torch.inf)

    result = values.clone()
    for j, support in enumerate(targets.T):
        # Compress the groups separately for each activity so one project can
        # support several uses without duplicating its vote for a single use.
        distinct, slots = index[support].unique(return_inverse=True)
        if not len(distinct):
            raise ValueError('Unused candidate in training vocabulary')
        best = vectors.new_full((len(vectors), len(distinct)), -torch.inf)
        best.scatter_reduce_(1, slots.expand(len(vectors), -1), similarity[:, support], 'amax')
        counts = best.isfinite().sum(1)
        if not torch.equal(counts > 0, available[:, j]):
            raise ValueError('Group support differs from eligibility mask')
        leading = best.topk(min(3, len(distinct)), dim=1).values
        result[:, j, 1] = leading.masked_fill(~leading.isfinite(), 0).sum(1) / counts.clamp(1, 3)
        result[:, j, 4] = counts.float().log1p()
    return result


def predict(train, mask, targets, test, labels):
    """Replay the neural branch of 008, retaining full ranks for diagnostics."""
    x, allowed, y, centre, scale = model.training_pairs(train, mask, targets)
    query = (test - centre) / scale
    if labels != sorted(labels) or len(labels) != len(set(labels)):
        raise ValueError('Expected unique, sorted labels')

    def order(scores, depth):
        if not scores.isfinite().all():
            raise ValueError('Nonfinite scores')
        indices = scores.argsort(dim=1, descending=True, stable=True)[:, :depth]
        return [[labels[j] for j in row] for row in indices.tolist()]

    logits, predictions = [], {}
    with torch.random.fork_rng(devices=[]):
        for seed in model.SEEDS:
            torch.manual_seed(seed)
            net = model.network('neural')
            optimizer = torch.optim.AdamW(net.parameters(), lr=.02, weight_decay=.01)
            for _ in range(100):
                optimizer.zero_grad(set_to_none=True)
                loss = model.loss(net(x).squeeze(-1), allowed, y)
                if not torch.isfinite(loss):
                    raise ValueError('Nonfinite loss')
                loss.backward()
                optimizer.step()
            with torch.no_grad():
                logits.append(net.eval()(query).squeeze(-1))
                predictions[f'neural_{seed}'] = order(logits[-1], 5)
    predictions['neural'] = order(torch.stack(logits).mean(0), len(labels))
    return predictions
