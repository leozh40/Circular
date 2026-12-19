"""Small neural residual scorer for lists of ten candidate activities."""
import torch
from torch import nn

from scripts.ranker008 import SEEDS


def features(lists):
    if any(len(row['candidates']) != 10 or len(set(row['candidates'])) != 10 for row in lists):
        raise ValueError('Each list must contain ten distinct activities')
    x = torch.tensor([row['features'] for row in lists], dtype=torch.float32)
    if x.shape != (len(lists), 10, 8) or not x.isfinite().all():
        raise ValueError('Expected eight finite features per activity')
    return x


def training_pairs(lists, answers):
    x = features(lists)
    y = torch.tensor([[a in accepted for a in row['candidates']]
                      for row, accepted in zip(lists, answers, strict=True)], dtype=x.dtype)
    keep = y.sum(1) > 0
    if not keep.any():
        raise ValueError('No list contains a recorded use')
    x, y = x[keep], y[keep]
    scale, centre = torch.std_mean(x, dim=(0, 1), correction=0)
    scale = scale.clamp_min(1e-6)
    return (x - centre) / scale, y / y.sum(1, keepdim=True), centre, scale


def order(lists, logits):
    if logits.shape != (len(lists), 10) or not logits.isfinite().all():
        raise ValueError('Invalid reranking scores')
    indices = logits.argsort(dim=1, descending=True, stable=True).tolist()
    return [[row['candidates'][j] for j in idx] for row, idx in zip(lists, indices, strict=True)]


def predict(lists, answers, test):
    x, targets, centre, scale = training_pairs(lists, answers)
    query = (features(test) - centre) / scale
    prior = -torch.arange(1, 11, dtype=x.dtype).log()
    scores, output = [], {}
    with torch.random.fork_rng(devices=[]):
        for seed in SEEDS:
            torch.manual_seed(seed)
            net = nn.Sequential(nn.Linear(8, 12), nn.Tanh(), nn.Linear(12, 1))
            nn.init.zeros_(net[-1].weight)
            nn.init.zeros_(net[-1].bias)
            optimizer = torch.optim.AdamW(net.parameters(), lr=.01, weight_decay=.01)
            for _ in range(50):
                optimizer.zero_grad(set_to_none=True)
                logits = prior + net(x).squeeze(-1)
                loss = -(targets * logits.log_softmax(1)).sum(1).mean()
                if not torch.isfinite(loss):
                    raise ValueError('Nonfinite loss')
                loss.backward()
                optimizer.step()
            with torch.no_grad():
                scores.append(prior + net.eval()(query).squeeze(-1))
                output[f'neural_{seed}'] = order(test, scores[-1])
    output['neural'] = order(test, torch.stack(scores).mean(0))
    return output, len(targets)
