"""Cross two frozen encoders with the two original Circular training banks."""
import torch

from scripts import benchmark015 as bench, evaluate013 as prior, retrieve014 as baseline
from scripts import ranker008 as model, ranking007d as rank, support013 as first
from scripts.benchmark015 import LOCAL, REPORT, ref, sha


def evaluate_bank(records, questions, vectors, control=None):
    if {r['component'] for r in records} & {q['component'] for q in questions}:
        raise ValueError('Group leakage')
    bank, groups = prior.material_bank(records, vectors)
    labels = bank['labels']
    names = [q['material'] for q in questions]
    activities = torch.stack([vectors[a] for a in labels])
    query = torch.stack([vectors[m] for m in names])
    train, mask = model.features([m for _, m in bank['training_keys']], bank['semantic_train'],
                                 bank, activities, groups)
    test, supported = model.features(names, query, bank, activities)
    if not supported.all():
        raise ValueError('Unsupported candidates')
    orders = first.predict(train, mask, bank['semantic_targets'], test, labels)
    if control is not None:
        baseline.check_replay(orders, control)
    output = []
    for i, row in enumerate(questions):
        order = orders['neural'][i]
        position = next((j for j, a in enumerate(order, 1) if a in row['activities']), None)
        output.append(dict(row, position=position, first_ten=order[:10],
                           **{key: values[i][:5] for key, values in orders.items()}))
    return output


def evaluate(records, questions, saved, name, vectors):
    result = {'development': {}, 'grouped_cv': {}}
    for size in ('509', '612'):
        bank = records[:int(size)]
        check = saved['development'][size] if name == 'minilm' else None
        result['development'][size] = evaluate_bank(bank, questions, vectors, check)
        grouped = []
        for fold in baseline.FOLDS:
            train, _ = baseline.split(bank, (fold,))
            _, test = baseline.split(records, (fold,))
            check = [saved['grouped_cv'][size][r['id']] for r in test] if name == 'minilm' else None
            grouped.extend(evaluate_bank(train, test, vectors, check))
        grouped.sort(key=lambda r: r['id'])
        if [r['id'] for r in grouped] != list(range(len(records))):
            raise ValueError('Incomplete grouped evaluation')
        result['grouped_cv'][size] = grouped
        print(name, size, 'historical and grouped predictions complete', flush=True)
    return result


def describe(rows):
    return dict(n=len(rows), **rank.score(rows, 'neural'),
                top_ten=sum(r['position'] is not None and r['position'] <= 10 for r in rows),
                absent=sum(r['position'] is None for r in rows),
                seeds=[rank.score(rows, f'neural_{s}')['hits_at_5'] for s in model.SEEDS])


def compare(left, right):
    delta = rank.paired(left, right, 'neural')
    gained, lost = 0, 0
    for a, b in zip(left, right, strict=True):
        p, q = a['position'], b['position']
        if (p is None) != (q is None):
            raise ValueError('Different activity coverage')
        if p is not None:
            gained += int(p > 10 >= q)
            lost += int(q > 10 >= p)
    return dict(minilm=describe(left), mpnet=describe(right), top_five_change=delta,
                top_ten_gains=gained, top_ten_losses=lost)


def summary(predictions):
    output = {}
    for mode in ('development', 'grouped_cv'):
        for size in ('509', '612'):
            a, b = [predictions[k][mode][size] for k in ('minilm', 'mpnet')]
            output.setdefault(mode, {})[size] = compare(a, b)
            if mode == 'grouped_cv':
                output.setdefault('earlier', {})[size] = compare(a[:509], b[:509])
                output.setdefault('added', {})[size] = compare(a[509:], b[509:])
            else:
                output.setdefault('family', {})[size] = {
                    family: compare([r for r in a if r['family'] == family],
                                    [r for r in b if r['family'] == family])
                    for family in sorted({r['family'] for r in a})}
    return output


def run():
    if sha(REPORT / 'protocol.md') != bench.PLAN:
        raise ValueError('Study plan changed')
    records, questions, saved = baseline.inputs()
    texts = sorted({r['material'] for r in records + questions}
                   | {a for r in records for a in r['activities']})
    LOCAL.mkdir(exist_ok=True, parents=True)
    costs, predictions = {}, {}
    for name in ('minilm', 'mpnet'):
        vectors, costs[name] = bench.benchmark(name, texts)
        print(name, costs[name], flush=True)
        predictions[name] = evaluate(records, questions, saved, name, vectors)
    metrics = summary(predictions)
    path = LOCAL / 'predictions.json'
    ref.write_json(path, predictions)
    metrics.update(costs=costs, plan=bench.PLAN, predictions_sha256=sha(path))
    ref.write_json(REPORT / 'results.json', metrics)
    for mode in ('development', 'grouped_cv'):
        print(mode, metrics[mode]['612'])


if __name__ == '__main__':
    run()
