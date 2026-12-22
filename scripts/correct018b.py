"""Fit shared property adjustments without giving the model query identities."""
import torch
from torch import nn
from torch.nn.functional import pad

from scripts import ranker008 as model

# Feature source, field pairs retained, type of adjustment.
ARMS = {
    'family_stage': ('derived', 4, 'linear'),
    'four_linear': ('derived', 8, 'linear'),
    'four_neural': ('derived', 8, 'neural'),
    'availability': ('derived', 8, 'neural'),
    'shuffled': ('shuffled', 8, 'neural'),
    'reviewed': ('reviewed', 8, 'neural'),
}


def select(batch, arm):
    source, width, _ = ARMS[arm]
    x = batch[source][:, :, :width]
    if arm == 'availability':
        x = x.clone()
        x[:, :, ::2] = 0
    return x


def practice(batches, outer):
    """Select practice rows only from folds other than the outer test fold."""
    parts = []
    for fold in range(5):
        if fold == outer:
            continue
        key = (fold,) if outer is None else tuple(sorted((fold, outer)))
        batch = batches[key]
        take = batch['folds'] == fold
        if not take.any():
            raise ValueError('Missing practice fold')
        parts.append({k: batch[k][take] for k in ('derived', 'reviewed', 'shuffled', 'base', 'y')})
    # An activity missing from one fit's vocabulary is never scored in its loss.
    width = max(p['base'].shape[1] for p in parts)
    output = {}
    for key in parts[0]:
        tensors = [p[key] for p in parts]
        output[key] = torch.cat([pad(t, (0, width - t.shape[1]) if t.ndim == 2
                                      else (0, 0, 0, width - t.shape[1])) for t in tensors])
    mask = torch.cat([torch.arange(width)[None, :].expand(len(p['base']), -1) < p['base'].shape[1]
                      for p in parts])
    keep = output['y'].sum(1) > 0
    if not keep.any():
        raise ValueError('No supported practice answers')
    output = {k: v[keep] for k, v in output.items()}
    output['mask'] = mask[keep]
    output['y'] = output['y'] / output['y'].sum(1, keepdim=True)
    return output


def network(width, kind):
    final = nn.Linear(8 if kind == 'neural' else width, 1)
    nn.init.zeros_(final.weight)
    nn.init.zeros_(final.bias)
    if kind == 'neural':
        return nn.Sequential(nn.Linear(width, 8), nn.Tanh(), final)
    return final


def adjust(net, x, base):
    comparable = x[:, :, 1::2].sum(-1) > 0
    return base + net(x).squeeze(-1).masked_fill(~comparable, 0)


def fit_predict(train, test, arm):
    x, query = select(train, arm), select(test, arm)
    kind = ARMS[arm][2]
    predictions = []
    with torch.random.fork_rng(devices=[]):
        for seed in model.SEEDS:
            torch.manual_seed(seed)
            net = network(x.size(2), kind)
            optimizer = torch.optim.AdamW(net.parameters(), lr=.01, weight_decay=.01)
            for _ in range(50):
                optimizer.zero_grad(set_to_none=True)
                scores = adjust(net, x, train['base'])
                loss = model.loss(scores, train['mask'], train['y'])
                if not torch.isfinite(loss):
                    raise ValueError('Nonfinite correction loss')
                loss.backward()
                optimizer.step()
            with torch.no_grad():
                predictions.append(adjust(net.eval(), query, test['base']))
    return torch.stack(predictions)
