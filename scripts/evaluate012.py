"""Test one group-excluded ridge feature on the 612-example neural ranker."""
import torch
from torch import nn

from scripts import review010 as base, ranker008 as model, ranking007d as rank
from scripts import transfer006 as ref, ridge012
from scripts.recipient004 import score_refit, RIDGE_ALPHA
from collections import defaultdict
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/012_ridge_ranking'
LOCAL = ROOT / 'data/012'
PLAN = '4fa478d856261f34e23420135c48c5d6e9adab1bc15992805b2b574089c833c5'


def shortlist(scores, labels):
    if not scores.isfinite().all() or labels != sorted(labels):
        raise ValueError('Invalid scores or label order')
    indices = scores.argsort(dim=1, descending=True, stable=True)[:, :5]
    return [[labels[i] for i in row] for row in indices.tolist()]


def train_predict(train, mask, targets, test, labels):
    x, available, y, centre, scale = model.training_pairs(train, mask, targets)
    query = (test - centre) / scale
    answers, logits = {}, []
    with torch.random.fork_rng(devices=[]):
        for seed in model.SEEDS:
            torch.manual_seed(seed)
            net = nn.Sequential(nn.Linear(x.size(2), 12), nn.Tanh(), nn.Linear(12, 1))
            optimizer = torch.optim.AdamW(net.parameters(), lr=.02, weight_decay=.01)
            for _ in range(100):
                optimizer.zero_grad(set_to_none=True)
                loss = model.loss(net(x).squeeze(-1), available, y)
                if not torch.isfinite(loss):
                    raise ValueError('Nonfinite loss')
                loss.backward()
                optimizer.step()
            with torch.no_grad():
                logits.append(net.eval()(query).squeeze(-1))
                answers[f'neural_{seed}'] = shortlist(logits[-1], labels)
    answers['neural'] = shortlist(torch.stack(logits).mean(0), labels)
    return answers


def augment(values, scores, mask):
    if scores.shape != values.shape[:2] or mask.shape != scores.shape:
        raise ValueError('Misaligned ridge scores')
    return torch.cat([values, scores.masked_fill(~mask, 0).unsqueeze(2)], dim=2)


def predict(bank, groups, activities, names, vectors, saved):
    labels, targets = bank['labels'], bank['semantic_targets']
    texts = [m for _, m in bank['training_keys']]
    x = bank['semantic_train']
    train, mask = model.features(texts, x, bank, activities, groups)
    test, supported = model.features(names, vectors, bank, activities)
    if not supported.all() or len(labels) != 137:
        raise ValueError('Unexpected activity bank')

    control = train_predict(train, mask, targets, test, labels)
    test_ridge = score_refit(vectors, bank)
    for key, orders in {**control, 'ridge': shortlist(test_ridge, labels)}.items():
        if orders != [row[key] for row in saved]:
            raise ValueError('009D replay mismatch for ' + key)

    train_ridge = ridge012.excluded_scores(x, targets, groups)
    return train_predict(augment(train, train_ridge, mask), mask, targets,
                         augment(test, test_ridge, supported), labels)


def summarize(rows, saved):
    comparisons = {}
    for name, source in [('509', 'previous'), ('612', 'full')]:
        before = saved[source]
        comparisons[name] = dict(baseline=rank.score(before, 'neural'),
                                 paired=rank.paired(before, rows, 'neural'))
    def breakdown(key):
        return {v: {name: rank.score([r for r in group if r[key] == v], 'neural')
                    for name, group in [('509', saved['previous']), ('612', saved['full']),
                                        ('ridge_feature', rows)]}
                for v in sorted({r[key] for r in rows})}

    return dict(plan=PLAN, ridge_alpha=RIDGE_ALPHA, questions=len(rows),
                groups=len({r['component'] for r in rows}), overall=rank.score(rows, 'neural'),
                comparisons=comparisons, family=breakdown('family'), study=breakdown('study'),
                seeds={str(s): rank.score(rows, f'neural_{s}') for s in model.SEEDS})


def coverage(records, rows):
    """Post-hoc decomposition. Never use question labels as model inputs."""
    support = defaultdict(set)
    for example in records:
        for label in example['activities']:
            support[label].add(example['component'])
    result = {key: dict(questions=0, hits=0, misses=0) for key in ('absent', 'one_group', 'multiple_groups')}
    missing = set()
    for row in rows:
        count = max(len(support.get(label, ())) for label in row['activities'])
        if not count:
            missing.update(row['activities'])
        bucket = result['absent' if not count else 'one_group' if count == 1 else 'multiple_groups']
        hit = bool(rank.rank(row['neural'], row['activities']))
        bucket['questions'] += 1
        bucket['hits' if hit else 'misses'] += 1
    return dict(by_support=result, missing_activities=sorted(missing))


def run():
    if sha(REPORT / 'protocol.md') != PLAN:
        raise ValueError('Unexpected 012 plan')
    (_, records), rows, saved = base.inputs()
    expected = ref.read_json(ROOT / 'experiments/005_quality/results.json')['encoder']
    if ref.checkpoint_fingerprints(ref.ENCODER) != expected:
        raise ValueError('Unexpected encoder')
    encoder = ref.load_encoder(ref.ENCODER)
    bank, groups = base.prepare(records, encoder)
    names = [r['material'] for r in rows]
    vectors = ref.embed(names + bank['labels'], *encoder)
    orders = predict(bank, groups, torch.stack([vectors[a] for a in bank['labels']]), names,
                     torch.stack([vectors[m] for m in names]), saved['full'])
    results = [{**r, **{k: v[i] for k, v in orders.items()}} for i, r in enumerate(rows)]
    summary = summarize(results, saved)
    summary['exploratory_coverage'] = {key: coverage(records, group) for key, group in
                                       [('612', saved['full']), ('ridge_feature', results)]}
    summary['train'] = dict(examples=len(records), groups=len(set(groups)), labels=len(bank['labels']))
    LOCAL.mkdir(parents=True, exist_ok=True)
    ref.write_json(LOCAL / 'predictions.json', results)
    summary['predictions_sha256'] = sha(LOCAL / 'predictions.json')
    ref.write_json(REPORT / 'results.json', summary)
    print(summary['overall'], summary['comparisons'])


if __name__ == '__main__':
    run()
