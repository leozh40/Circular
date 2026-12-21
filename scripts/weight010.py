"""Ranker 008 trained with an equal loss contribution per eligible project."""
from collections import Counter

import torch

from scripts import ranker008


def project_weights(projects, keep, reference):
    """Return inverse query counts in the order of the trainable rows."""
    eligible = [project for project, trainable in zip(projects, keep.tolist(), strict=True)
                if trainable]
    counts = Counter(eligible)
    return reference.new_tensor([1 / counts[project] for project in eligible])


def loss(scores, mask, targets, weights):
    logp = scores.masked_fill(~mask, -torch.inf).log_softmax(dim=1)
    query_losses = -(targets * logp.masked_fill(~mask, 0)).sum(1)
    return (query_losses * weights).sum() / weights.sum()


def fit(bank, activity_vectors, groups, projects):
    names = [name for _, name in bank['training_keys']]
    if len(projects) != len(names):
        raise ValueError('Misaligned project rows')
    targets = bank['semantic_targets']
    values, allowed = ranker008.features(names, bank['semantic_train'], bank, activity_vectors, groups)
    x, mask, y, centre, scale = ranker008.training_pairs(values, allowed, targets)
    # Match the row filter in ranker008.training_pairs before counting projects.
    keep = (targets * allowed).sum(1) > 0
    weights = project_weights(projects, keep, y)
    models = {kind: [] for kind in ranker008.MODELS}
    with torch.random.fork_rng(devices=[]):
        for kind, states in models.items():
            for seed in ranker008.SEEDS:
                torch.manual_seed(seed)
                net = ranker008.network(kind)
                optimizer = torch.optim.AdamW(net.parameters(), lr=.02, weight_decay=.01)
                for _ in range(100):
                    optimizer.zero_grad(set_to_none=True)
                    objective = loss(net(x).squeeze(-1), mask, y, weights)
                    if not torch.isfinite(objective):
                        raise ValueError('Nonfinite training loss')
                    objective.backward()
                    optimizer.step()
                states.append(net.state_dict())
    return dict(centre=centre, scale=scale, models=models, activity_vectors=activity_vectors,
                features=ranker008.FEATURES, seeds=ranker008.SEEDS, groups=len(set(groups)),
                trainable=len(y), candidate_pairs=int(mask.sum()))
