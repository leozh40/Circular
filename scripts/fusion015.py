"""Exploratory equal-weight reciprocal rank fusion of the two stored top tens."""
from collections import Counter

from scripts import ranking007d as rank
from scripts.benchmark015 import LOCAL, REPORT, ref, sha


def fuse(left, right):
    points = Counter()
    for order in (left, right):
        if len(set(order)) != 10 or len(order) != 10:
            raise ValueError('Expected ten unique predictions')
        for position, label in enumerate(order, 1):
            points[label] += 1 / (60 + position)
    return sorted(points, key=lambda a: (-points[a], a))[:10]


def run():
    path = LOCAL / 'predictions.json'
    if sha(path) != ref.read_json(REPORT / 'results.json')['predictions_sha256']:
        raise ValueError('Predictions changed')
    predictions = ref.read_json(path)
    summary = {}
    for mode in ('development', 'grouped_cv'):
        left, right = [predictions[name][mode]['612'] for name in ('minilm', 'mpnet')]
        merged = []
        for a, b in zip(left, right, strict=True):
            if a['id'] != b['id'] or a['material'] != b['material'] or a['activities'] != b['activities']:
                raise ValueError('Misaligned questions')
            order = fuse(a['first_ten'], b['first_ten'])
            merged.append(dict(id=a['id'], component=a['component'], activities=a['activities'],
                               neural=order[:5], first_ten=order))
        summary[mode] = dict(n=len(merged), **rank.score(merged, 'neural'),
                             top_ten=sum(bool(set(r['first_ten']) & set(r['activities'])) for r in merged),
                             vs_minilm=rank.paired(left, merged, 'neural'))
    ref.write_json(REPORT / 'exploratory.json', summary)
    print(summary)


if __name__ == '__main__':
    run()
