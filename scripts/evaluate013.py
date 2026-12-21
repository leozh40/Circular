"""Paired development replay and grouped cross-validation for experiment 013."""
from collections import Counter, defaultdict
from statistics import mean

import torch

from scripts import review010 as base, ranker008 as model, ranking007d as rank
from scripts import support013 as support, transfer006 as ref
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/013_group_support'
LOCAL = ROOT / 'data/013'
PLAN = '5e0181f3ad99ee5c1ae61fe26121da191e013328aa2dd1e413c14bc0c1e5a9ea'
ARMS = ('509', '612', 'grouped')


def material_bank(records, vectors):
    ordered = sorted(records, key=lambda r: (r['project'], r['material']))
    keys = [(r['project'], r['material']) for r in ordered]
    queries = {key: set(row['activities']) for key, row in zip(keys, ordered, strict=True)}
    if len(keys) != len(queries):
        raise ValueError('Duplicate training row')
    labels, train, targets = ref.training_data(keys, queries, vectors)
    return dict(labels=labels, training_keys=keys, semantic_train=train,
                semantic_targets=targets), [r['component'] for r in ordered]


def infer(records, names, vectors, arm):
    bank, groups = material_bank(records, vectors)
    labels, x = bank['labels'], bank['semantic_train']
    activities = torch.stack([vectors[a] for a in labels])
    query = torch.stack([vectors[m] for m in names])
    train, mask = model.features([m for _, m in bank['training_keys']], x, bank, activities, groups)
    test, valid = model.features(names, query, bank, activities)
    if not valid.all():
        raise ValueError('Unsupported candidate')
    predictions = {arm: support.predict(train, mask, bank['semantic_targets'], test, labels)}
    if arm == '612':
        gt = support.grouped(train, mask, x, bank, groups, training=True)
        gq = support.grouped(test, valid, query, bank, groups)
        predictions['grouped'] = support.predict(gt, mask, bank['semantic_targets'], gq, labels)
    return predictions


def compare(banks, questions, vectors, saved=None):
    names = [q['material'] for q in questions]
    output = {}
    for arm, records in zip(ARMS[:2], banks, strict=True):
        if {r['component'] for r in records} & {r['component'] for r in questions}:
            raise ValueError('Evaluation group in training')
        output.update(infer(records, names, vectors, arm))
    if saved is not None:
        for arm, key in [('509', 'previous'), ('612', 'full')]:
            for method, rankings in output[arm].items():
                if [p[:5] for p in rankings] != [r[method] for r in saved[key]]:
                    raise ValueError(f'Control mismatch for {arm} {method}')
    result = {}
    for arm, orders in output.items():
        result[arm] = []
        for i, row in enumerate(questions):
            position = next((j for j, a in enumerate(orders['neural'][i], 1)
                             if a in row['activities']), None)
            result[arm].append(dict(row, position=position,
                                    **{k: v[i][:5] for k, v in orders.items()}))
    return result


def describe(predictions):
    result = {}
    for arm, rows in predictions.items():
        positions = [r['position'] for r in rows]
        result[arm] = dict(**rank.score(rows, 'neural'), n=len(rows),
                           absent=positions.count(None),
                           ranks_6_10=sum(p is not None and 6 <= p <= 10 for p in positions),
                           below_10=sum(p is not None and p > 10 for p in positions),
                           seeds=[rank.score(rows, f'neural_{s}')['hits_at_5'] for s in model.SEEDS])
    result['paired'] = {a + '_vs_' + b: rank.paired(predictions[b], predictions[a], 'neural')
                        for a, b in [('grouped', '509'), ('grouped', '612'), ('612', '509')]}
    return result


def cross_validate(banks, vectors):
    full = banks[1]
    fold = support.folds(full)
    outputs = {arm: [] for arm in ARMS}
    for i in range(5):
        train = [[r for r in bank if fold[r['component']] != i] for bank in banks]
        questions = [dict(r, id=j, fold=i) for j, r in enumerate(full) if fold[r['component']] == i]
        print('Fold', i, 'train', list(map(len, train)), 'test', len(questions), flush=True)
        for arm, rows in compare(train, questions, vectors).items():
            outputs[arm].extend(rows)
    for rows in outputs.values():
        rows.sort(key=lambda r: r['id'])
        if [r['id'] for r in rows] != list(range(len(full))):
            raise ValueError('Missing or repeated cross-validation questions')
    return outputs


def expansion_effect(predictions):
    """After scoring, separate newly covered answers from changes in rank."""
    changes = defaultdict(list)
    losses = Counter()
    extra = new_hits = previously_covered_delta = 0
    for x, y in zip(predictions['509'], predictions['612'], strict=True):
        if any(x[k] != y[k] for k in ('id', 'activities', 'component')):
            raise ValueError('Misaligned results')
        a, b = x['position'], y['position']
        if a is not None and b is None:
            raise ValueError('Expansion removed an available answer')
        before, after = int(a is not None and a <= 5), int(b is not None and b <= 5)
        changes[x['component']].append((before, after))
        if a is None and b is not None:
            extra += 1
            new_hits += after
        if a is not None:
            previously_covered_delta += after - before
        if before and not after:
            losses[b] += 1
    net = [sum(b - a for a, b in rows) for rows in changes.values()]
    return dict(newly_reachable=extra, newly_reachable_hits=new_hits,
                net_on_previously_reachable=previously_covered_delta,
                lost_hit_positions={str(k): v for k, v in sorted(losses.items())},
                groups=len(changes), groups_up=sum(n > 0 for n in net),
                groups_down=sum(n < 0 for n in net), largest_group_gain=max(net),
                mean_group_hit_rate={arm: mean(mean(pair[i] for pair in group)
                                               for group in changes.values())
                                     for i, arm in enumerate(ARMS[:2])})


def diagnostics(dev, cv):
    return {name: expansion_effect(data) for name, data in
            [('development', dev), ('grouped_cv', cv),
             ('earlier', {k: v[:509] for k, v in cv.items()}),
             ('added', {k: v[509:] for k, v in cv.items()})]}


def run():
    if sha(REPORT / 'protocol.md') != PLAN:
        raise ValueError('Study plan changed')
    banks, questions, saved = base.inputs()
    expected = ref.read_json(ROOT / 'experiments/005_quality/results.json')['encoder']
    if ref.checkpoint_fingerprints(ref.ENCODER) != expected:
        raise ValueError('Unexpected MiniLM checkpoint')
    encoder = ref.load_encoder(ref.ENCODER)
    records = banks[1]
    counts = Counter((r['component'], a) for r in records for a in r['activities'])
    repeated = sum(any(counts[r['component'], a] > 1 for a in r['activities']) for r in records)
    # The encoder is frozen. Only training labels and material strings are embedded.
    vectors = ref.embed([r['material'] for r in records + questions] + [a for _, a in counts], *encoder)
    dev = compare(banks, questions, vectors, saved)
    print('Control replay passed', flush=True)
    cv = cross_validate(banks, vectors)
    summary = dict(protocol=PLAN, links=sum(counts.values()), distinct_pairs=len(counts),
                   rows_sharing_support=repeated, development=describe(dev),
                   family={f: {arm: rank.score([r for r in rows if r['family'] == f], 'neural')
                               for arm, rows in dev.items()} for f in sorted({r['family'] for r in questions})},
                   grouped_cv=describe(cv), earlier=describe({k: v[:509] for k, v in cv.items()}),
                   added=describe({k: v[509:] for k, v in cv.items()}))
    summary['exploratory_expansion_effect'] = diagnostics(dev, cv)
    LOCAL.mkdir(parents=True, exist_ok=True)
    path = LOCAL / 'predictions.json'
    ref.write_json(path, dict(development=dev, grouped_cv=cv))
    summary['predictions_sha256'] = sha(path)
    ref.write_json(REPORT / 'results.json', summary)
    for key in ('development', 'grouped_cv', 'earlier', 'added'):
        print(key, [(a, summary[key][a]['hits_at_1'], summary[key][a]['hits_at_5']) for a in ARMS])


if __name__ == '__main__':
    run()
