"""Measure property support from nearby materials in distinct groups."""

import torch


FIELDS = ('family', 'stage', 'form', 'composition')
DEPTH = 3


def _neighbors(similarities, targets, groups):
    n_queries, n_train = similarities.shape
    neighbors = torch.full((n_queries, targets.shape[1], DEPTH), n_train,
                           dtype=torch.long)
    group_names = {group: index for index, group in enumerate(dict.fromkeys(groups))}
    group_ids = torch.tensor([group_names[group] for group in groups], dtype=torch.long)
    for label, supporters in enumerate(targets.T):
        rows = supporters.nonzero(as_tuple=True)[0]
        if len(rows) == 0:
            continue
        row_groups = group_ids[rows]
        depth = min(DEPTH, row_groups.unique().numel())
        remaining = similarities.index_select(1, rows)
        for rank in range(depth):
            # Argmax takes the first maximum, and rows are in training order.
            best = remaining.argmax(dim=1)
            neighbors[:, label, rank] = rows[best]
            if rank + 1 < depth:
                chosen_groups = row_groups[best]
                remaining.masked_fill_(row_groups == chosen_groups[:, None], -torch.inf)
    return neighbors


def _field_ids(field, train_props, query_props):
    values = {frozenset(): 0}

    def encode(props):
        ids = []
        for record in props:
            value = frozenset(record.get(field, ()))
            ids.append(values.setdefault(value, len(values)))
        return torch.tensor(ids, dtype=torch.long)

    # The extra training row represents a vacant neighbor slot.
    train = encode([*train_props, {}])
    query = encode(query_props)
    return train, query, tuple(values)


@torch.no_grad()
def signals(similarities, targets, groups, train_props, query_props):
    """Return CPU float32 agreement and coverage pairs in FIELDS order."""
    similarities = similarities.cpu()
    targets = targets.cpu().bool()
    n_queries, n_train = similarities.shape
    if (targets.shape[0] != n_train or len(groups) != n_train
            or len(train_props) != n_train or len(query_props) != n_queries):
        raise ValueError('Misaligned training or query rows')

    neighbors = _neighbors(similarities, targets, groups)
    selected_count = (neighbors != n_train).sum(dim=-1).clamp_min(1)
    result = torch.zeros((*neighbors.shape[:2], len(FIELDS) * 2), dtype=torch.float32)
    for i, field in enumerate(FIELDS):
        train_ids, query_ids, values = _field_ids(field, train_props, query_props)
        selected = train_ids[neighbors]
        query = query_ids[:, None, None]
        comparable = (selected != 0) & (query != 0)
        known_count = comparable.sum(dim=-1)
        if field == 'composition':
            # Score only observed property pairs and reuse each score across labels.
            pairs = len(values) * query + selected
            pair_ids, inverse = pairs[comparable].unique(return_inverse=True)
            scores = []
            for pair_id in pair_ids.tolist():
                left, right = divmod(pair_id, len(values))
                a, b = values[left], values[right]
                scores.append(len(a & b) / len(a | b))
            matches = torch.zeros_like(selected, dtype=torch.float32)
            matches[comparable] = torch.tensor(scores, dtype=torch.float32)[inverse]
        else:
            matches = (selected == query) & comparable
        result[:, :, 2 * i] = matches.sum(dim=-1) / known_count.clamp_min(1)
        result[:, :, 2 * i + 1] = known_count / selected_count
    return result
