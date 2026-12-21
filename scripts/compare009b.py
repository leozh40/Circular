"""Replay the second ledger on the nine original case sets, without saving weights."""
import json

from scripts import compare009 as replay, expand009b as data
from scripts.sources007b import sha

ref = replay.ref


def fit_variants(original, previous, full, rows, routes, encoder):
    if previous[:len(original)] != original or full[:len(previous)] != previous:
        raise ValueError('Expected nested training banks')
    reduced = original + [q for q in previous[len(original):] if q['activities'] != ['construction']]
    if len(previous) - len(reduced) != 27:
        raise ValueError('Changed sensitivity group')
    banks = dict(original=original, previous=previous, full=full, reduced=reduced,
                 reduced_plus_batch=reduced + full[len(previous):])
    predictions = {k: replay.predict(bank, rows, routes, encoder) for k, bank in banks.items()}
    return {k: len(v) for k, v in banks.items()}, predictions


def summarize(predictions, frozen):
    original = predictions['original']
    previous = predictions['previous']
    full = predictions['full']
    if (replay.compare(original, previous) != frozen['scores'] or
            replay.compare(original, predictions['reduced']) != frozen['sensitivity']):
        raise ValueError('Failed to reproduce first experiment')
    return dict(scores=replay.compare(previous, full), cumulative=replay.compare(original, full),
                sensitivity=replay.compare(predictions['reduced'], predictions['reduced_plus_batch']),
                construction_shortlists={k: sum('construction' in r['neural'] for r in rows)
                                         for k, rows in predictions.items()})


def run():
    audit = data.run()
    if audit != ref.read_json(data.REPORT / 'results.json'):
        raise ValueError('Unreviewed batch')
    original, _, _, cohorts = data.first.inventory()
    rows = replay.benchmark(cohorts)
    previous, full = [[json.loads(line) for line in (data.LOCAL / name).read_text().splitlines()]
                      for name in ('previous.jsonl', 'train.jsonl')]
    routes = replay.base.graph.inputs()[0]['006d'][1]
    checkpoint = ref.checkpoint_fingerprints(ref.ENCODER)
    if checkpoint != ref.read_json(data.ROOT / 'experiments/005_quality/results.json')['encoder']:
        raise ValueError('Unexpected encoder')
    sizes, predictions = fit_variants(original, previous, full, rows, routes,
                                      ref.load_encoder(ref.ENCODER))
    frozen = ref.read_json(data.first.REPORT / 'comparison.json')
    result = summarize(predictions, frozen)
    output = data.LOCAL / 'predictions.json'
    ref.write_json(output, predictions)
    return dict(training=sizes, train_sha256=audit['local_sha256']['train'],
                predictions_sha256=sha(output), **result)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
