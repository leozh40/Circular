"""Refit the earlier variants and evaluate the 500-example milestone."""
import json

from scripts import compare009b as second, expand009c as data
from scripts.sources007b import sha

ref, replay = second.ref, second.replay


def summarize(predictions):
    return dict(scores=replay.compare(predictions['previous'], predictions['full']),
                cumulative=replay.compare(predictions['original'], predictions['full']),
                sensitivity=replay.compare(predictions['reduced'], predictions['reduced_plus_batch']),
                construction_shortlists={k: sum('construction' in r['neural'] for r in rows)
                                         for k, rows in predictions.items()})


def run():
    audit = data.run()
    if audit != ref.read_json(data.REPORT / 'results.json'):
        raise ValueError('Unreviewed batch')
    original, _, _, cohorts = data.first.inventory()
    rows = replay.benchmark(cohorts)
    path = data.LOCAL / 'train.jsonl'
    if sha(path) != audit['local_sha256']['train']:
        raise ValueError('Training data changed')
    full = [json.loads(line) for line in path.read_text().splitlines()]
    frozen = ref.read_json(data.second.REPORT / 'comparison.json')
    previous = full[:frozen['training']['full']]
    first_batch = previous[:frozen['training']['previous']]
    routes = replay.base.graph.inputs()[0]['006d'][1]
    checkpoint = ref.checkpoint_fingerprints(ref.ENCODER)
    if checkpoint != ref.read_json(data.ROOT / 'experiments/005_quality/results.json')['encoder']:
        raise ValueError('Unexpected encoder')
    encoder = ref.load_encoder(ref.ENCODER)
    sizes, prior = second.fit_variants(original, first_batch, previous, rows, routes, encoder)
    old = second.summarize(prior, ref.read_json(data.first.REPORT / 'comparison.json'))
    if sizes != frozen['training'] or any(frozen[k] != v for k, v in old.items()):
        raise ValueError('Failed to reproduce second experiment')
    reduced = original + [q for q in first_batch[len(original):]
                          if q['activities'] != ['construction']] + full[len(first_batch):]
    predictions = dict(original=prior['original'], previous=prior['full'],
                       full=replay.predict(full, rows, routes, encoder),
                       reduced=prior['reduced_plus_batch'],
                       reduced_plus_batch=replay.predict(reduced, rows, routes, encoder))
    training = dict(original=len(original), previous=len(previous), full=len(full),
                    reduced=sizes['reduced_plus_batch'], reduced_plus_batch=len(reduced))
    output = data.LOCAL / 'predictions.json'
    ref.write_json(output, predictions)
    return dict(training=training, train_sha256=sha(path), predictions_sha256=sha(output),
                **summarize(predictions))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
