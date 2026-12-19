"""Explore concentration of newly added project and activity combinations."""
import hashlib
import json

from scripts import compare009d as comparison
from scripts.sources007b import sha

data, ref, replay = comparison.data, comparison.ref, comparison.replay


def sample(questions, order):
    def key(q):
        return hashlib.sha256(f"{order}|{q['project']}|{q['material']}".encode()).digest()
    result, seen = [], set()
    for q in sorted(questions, key=key):
        labels = {(q['project'], a) for a in q['activities']}
        if labels - seen:
            seen.update(labels)
            result.append(q)
    return result


def run():
    audit = ref.read_json(data.REPORT / 'results.json')
    frozen = ref.read_json(data.REPORT / 'comparison.json')
    for key in ('accepted', 'previous'):
        if sha(data.LOCAL / (key+'.jsonl')) != audit['local_sha256'][key]:
            raise ValueError('Different training inputs')
    path = data.LOCAL / 'predictions.json'
    if sha(path) != frozen['predictions_sha256']:
        raise ValueError('Run compare009d first')
    previous = data.read_lines(data.LOCAL / 'previous.jsonl')
    extra = data.read_lines(data.LOCAL / 'accepted.jsonl')
    baseline = ref.read_json(path)['previous']
    rows = replay.benchmark(data.first.inventory()[3])
    routes = replay.base.graph.inputs()[0]['006d'][1]
    if ref.checkpoint_fingerprints(ref.ENCODER) != ref.read_json(
            data.ROOT / 'experiments/005_quality/results.json')['encoder']:
        raise ValueError('Unexpected encoder')
    encoder = ref.load_encoder(ref.ENCODER)
    results = []
    for order in range(3):
        chosen = sample(extra, order)
        bank = previous + chosen
        scores = replay.compare(baseline, replay.predict(bank, rows, routes, encoder))
        results.append(dict(order=order, training=len(bank), selected=[q['records'] for q in chosen],
                            all=scores['all'], wood=scores['wood']))
    return dict(plan=sha(data.REPORT / 'sensitivity.md'), runs=results)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
