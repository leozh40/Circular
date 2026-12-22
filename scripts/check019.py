"""Verify serving parity and report the cost of conservative display filtering."""
from statistics import median
from time import perf_counter

from scripts.predict019 import ROOT, Predictor, explain, ref, file_sha256


def run():
    path = ROOT / 'data/018a/predictions.json'
    if file_sha256(path) != ref.read_json(
            ROOT / 'experiments/018a_baseline/results.json')['predictions_sha256']:
        raise ValueError('Expected original 018A predictions')
    rows = ref.read_json(path)['development']['733']
    predictor = Predictor()
    timings = []
    raw_hits = shown_hits = shown_total = abstained = 0
    for row in rows:
        start = perf_counter()
        name, vector, top = predictor.rank(row['material'])
        result = explain(predictor.bank, name, vector, top)
        timings.append(1000 * (perf_counter() - start))
        combined = sorted(result['suggestions'] + result['speculative'],
                          key=lambda item: item['model_rank'])
        if top != row['neural'] or [r['activity'] for r in combined] != top:
            raise ValueError('Serving ranks differ from 018A')
        shown = [r['activity'] for r in result['suggestions']]
        raw_hits += bool(set(top).intersection(row['activities']))
        shown_hits += bool(set(shown).intersection(row['activities']))
        shown_total += len(shown)
        abstained += not shown
    print(dict(replayed=len(rows), raw_hits=raw_hits, visible_hits=shown_hits,
               visible_suggestions=shown_total, no_suggestions=abstained,
               median_ms=round(median(timings), 2)))


if __name__ == '__main__':
    run()
