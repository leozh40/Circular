"""Check the 509 baseline and next snapshot without scoring the fresh reserve."""
import json

from scripts import compare009 as replay, expand009d as data
from scripts.sources007b import sha

ref = replay.ref


def summarize(predictions):
    scores = replay.compare(predictions['previous'], predictions['full'])
    frozen = ref.read_json(data.third.REPORT / 'comparison.json')['scores']
    for name, group in frozen.items():
        for method in replay.base.METHODS:
            for key in ('first', 'top5'):
                if scores[name][method][key][0] != group[method][key][1]:
                    raise ValueError('Previous result changed ' + name + ' ' + method)
    return dict(scores=scores, cumulative=replay.compare(predictions['original'], predictions['full']))


def run():
    audit = data.run()
    if audit != ref.read_json(data.REPORT / 'results.json'):
        raise ValueError('Unreviewed inputs')
    original, _, _, cohorts = data.first.inventory()
    rows = replay.benchmark(cohorts)
    banks = dict(original=original)
    for name, key in [('previous', 'previous'), ('full', 'train')]:
        path = data.LOCAL / (key + '.jsonl')
        if sha(path) != audit['local_sha256'][key]:
            raise ValueError('Training bank changed')
        banks[name] = data.read_lines(path)
    if banks['full'][:len(banks['previous'])] != banks['previous']:
        raise ValueError('Prior examples changed')
    checkpoint = ref.checkpoint_fingerprints(ref.ENCODER)
    if checkpoint != ref.read_json(data.ROOT / 'experiments/005_quality/results.json')['encoder']:
        raise ValueError('Unexpected encoder')
    routes = replay.base.graph.inputs()[0]['006d'][1]
    encoder = ref.load_encoder(ref.ENCODER)
    predictions = {k: replay.predict(bank, rows, routes, encoder) for k, bank in banks.items()}
    results = summarize(predictions)
    output = data.LOCAL / 'predictions.json'
    ref.write_json(output, predictions)
    return dict(training={k: len(v) for k, v in banks.items()},
                train_sha256=audit['local_sha256']['train'],
                predictions_sha256=sha(output), **results)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
