"""Shared candidate scores learned from project-excluded examples."""
import re

import torch
from torch import nn

SEEDS = (7, 17, 27, 37, 47)
FEATURES = ('best', 'top_three_mean', 'jaccard', 'exact', 'log_count', 'activity_cosine')
MODELS = ('linear', 'neural')


def tokens(text):
    return set(re.findall(r'[^\W_]+', text.casefold()))


def features(names, vectors, bank, activity_vectors, groups=None):
    """A query by activity by feature tensor, with a separate support mask.

    For training only, query i is bank row i. Exclude every row in its group
    before computing counts, similarities, exact matches or lexical features.
    """
    train = bank['semantic_train']
    targets = bank['semantic_targets'].bool()
    texts = [material for _, material in bank['training_keys']]
    if vectors.shape[0] != len(names) or (groups is not None and
            (len(groups) != len(texts) or list(names) != texts or not torch.equal(vectors, train))):
        raise ValueError('Misaligned feature rows')
    eligible = torch.ones(len(names), len(texts), dtype=torch.bool)
    if groups is not None:
        eligible = torch.tensor([[x != y for y in groups] for x in groups])
    support = eligible[:, :, None] & targets[None, :, :]
    counts = support.sum(1)
    available = counts > 0
    cosine = vectors @ train.T
    ranked = cosine[:, :, None].masked_fill(~support, -torch.inf).topk(min(3, len(texts)), dim=1).values
    mean = ranked.masked_fill(~ranked.isfinite(), 0).sum(1) / counts.clamp(1, 3)
    train_words = list(map(tokens, texts))
    overlaps = vectors.new_tensor([[len(a & b) / max(1, len(a | b)) for b in train_words]
                                   for a in map(tokens, names)])
    exact = torch.tensor([[a == b for b in texts] for a in names])
    values = torch.stack((ranked[:, 0], mean, (support * overlaps[:, :, None]).amax(1),
                          (support & exact[:, :, None]).any(1).float(), counts.float().log1p(),
                          vectors @ activity_vectors.T), dim=2)
    return values.masked_fill(~available[:, :, None], 0), available


def training_pairs(values, available, targets):
    reachable = targets * available
    keep = reachable.sum(1) > 0
    if not keep.any():
        raise ValueError('No reachable training activities')
    mask = available[keep]
    x = values[keep]
    y = reachable[keep]
    scale, centre = torch.std_mean(x[mask], dim=0, correction=0)
    scale = scale.clamp_min(1e-6)
    return (x - centre) / scale, mask, y / y.sum(1, keepdim=True), centre, scale


def network(kind):
    if kind == 'neural':
        return nn.Sequential(nn.Linear(len(FEATURES), 12), nn.Tanh(), nn.Linear(12, 1))
    if kind == 'linear':
        return nn.Linear(len(FEATURES), 1)
    raise ValueError('Unknown ranker')


def loss(scores, mask, targets):
    # Remove unsupported activities from the denominator without multiplying 0 by -inf.
    logp = scores.masked_fill(~mask, -torch.inf).log_softmax(dim=1)
    return -(targets * logp.masked_fill(~mask, 0)).sum(1).mean()


def fit(bank, activity_vectors, groups):
    names = [name for _, name in bank['training_keys']]
    values, allowed = features(names, bank['semantic_train'], bank, activity_vectors, groups)
    x, mask, y, centre, scale = training_pairs(values, allowed, bank['semantic_targets'])
    models = {kind: [] for kind in MODELS}
    with torch.random.fork_rng(devices=[]):
        for kind, states in models.items():
            for seed in SEEDS:
                torch.manual_seed(seed)
                net = network(kind)
                optimizer = torch.optim.AdamW(net.parameters(), lr=.02, weight_decay=.01)
                for _ in range(100):
                    optimizer.zero_grad(set_to_none=True)
                    objective = loss(net(x).squeeze(-1), mask, y)
                    if not torch.isfinite(objective):
                        raise ValueError('Nonfinite training loss')
                    objective.backward()
                    optimizer.step()
                states.append(net.state_dict())
    return dict(centre=centre, scale=scale, models=models, activity_vectors=activity_vectors,
                features=FEATURES, seeds=SEEDS, groups=len(set(groups)), trainable=len(y),
                candidate_pairs=int(mask.sum()))


@torch.inference_mode()
def predict(names, vectors, bank, fitted):
    values, available = features(names, vectors, bank, fitted['activity_vectors'])
    if not available.all() or fitted['features'] != FEATURES:
        raise ValueError('Unexpected candidate bank or feature schema')
    x = (values - fitted['centre']) / fitted['scale']
    labels = bank['labels']
    if labels != sorted(labels):
        raise ValueError('Alphabetical tie order required')

    def top(scores):
        if not scores.isfinite().all():
            raise ValueError('Nonfinite prediction')
        indices = scores.argsort(dim=1, descending=True, stable=True)[:, :5]
        return [[labels[i] for i in row] for row in indices.tolist()]

    output = {}
    with torch.random.fork_rng(devices=[]):
        for kind, states in fitted['models'].items():
            net = network(kind).eval()
            scores = []
            for seed, state in zip(fitted['seeds'], states, strict=True):
                net.load_state_dict(state)
                scores.append(net(x).squeeze(-1))
                output[f'{kind}_{seed}'] = top(scores[-1])
            output[kind] = top(torch.stack(scores).mean(0))
    return output
