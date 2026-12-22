"""Matched text baselines on frozen 009D and 017B training snapshots."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from scripts import evaluate015 as encoder, retrieve014 as baseline, transfer006 as ref
from scripts import ranking007d as rank, support013, coverage018a
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/018a_baseline'
LOCAL = ROOT / 'data/018a'
LOCK = 'b10c019821e76bbbabc7ffbe8752dc9ef989ed9a8e9979366e1a4309c851bc6e'
OLD = 612


def attach_folds(original, rows, assignment):
    if len(assignment) != len(rows):
        raise ValueError('Fold count differs from row count')
    n = len(original)
    if rows[:n] != [{k: v for k, v in r.items() if k not in ('id', 'fold')} for r in original]:
        raise ValueError('Changed original prefix')
    if len({(r['project'], r['material']) for r in rows}) != len(rows):
        raise ValueError('Duplicate training key')
    old = {r['component']: r['fold'] for r in original}
    added = support013.folds(rows[n:])
    if old.keys() & added.keys():
        raise ValueError('New records share original groups')
    groups = old | added
    if assignment != [groups[r['component']] for r in rows]:
        raise ValueError('Fold assignment changed')
    return [dict(row, id=i, fold=assignment[i]) for i, row in enumerate(rows)]


def inputs(folder):
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Study lock changed')
    for path, digest in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / path) != digest:
            raise ValueError('Changed study input ' + path)
    original, questions, saved = baseline.inputs()
    expected = ref.read_json(ROOT / 'experiments/017b_growth/results.json')
    path = folder / 'train.jsonl'
    if sha(path) != expected['local_sha256']['train']:
        raise ValueError('Unexpected 017B training export')
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    return attach_folds(original, rows, ref.read_json(REPORT / 'folds.json')), questions, saved


def check_control(actual, expected):
    for row, control in zip(actual, expected, strict=True):
        if any(row[k] != value for k, value in control.items()):
            raise ValueError('Original replay changed for row ' + str(row['id']))


def predict(records, questions, saved):
    checkpoint = ref.read_json(ROOT / 'experiments/005_quality/results.json')['encoder']
    if ref.checkpoint_fingerprints(ref.ENCODER) != checkpoint:
        raise ValueError('Unexpected MiniLM checkpoint')
    tokenizer, net = ref.load_encoder(ref.ENCODER)
    # Preserve the original encoder batches, then share identical vectors across both arms.
    names = [r['material'] for r in records[:OLD] + questions]
    vectors = ref.embed(names + [a for r in records[:OLD] for a in r['activities']], tokenizer, net)
    extra = {r['material'] for r in records[OLD:]} | {a for r in records[OLD:] for a in r['activities']}
    vectors.update(ref.embed(extra - vectors.keys(), tokenizer, net))
    results = {'development': {}, 'grouped_cv': {}}
    for size in (OLD, len(records)):
        bank = records[:size]
        dev = encoder.evaluate_bank(bank, questions, vectors)
        grouped = []
        for fold in baseline.FOLDS:
            train, _ = baseline.split(bank, (fold,))
            _, test = baseline.split(records, (fold,))
            grouped.extend(encoder.evaluate_bank(train, test, vectors))
            print(size, fold, len(train), len(test), flush=True)
        grouped.sort(key=lambda r: r['id'])
        if [r['id'] for r in grouped] != list(range(len(records))):
            raise ValueError('Missing or repeated questions')
        if size == OLD:
            check_control(dev, saved['development']['612'])
            check_control(grouped[:OLD], saved['grouped_cv']['612'])
            print('Both original controls reproduced', flush=True)
        results['development'][str(size)] = dev
        results['grouped_cv'][str(size)] = grouped
    return results


def compare(left, right):
    delta = rank.paired(left, right, 'neural')
    by_group = defaultdict(list)
    new = new_hits = 0
    for a, b in zip(left, right, strict=True):
        if a.get('fold') != b.get('fold'):
            raise ValueError('Mismatched evaluation folds')
        before, after = a['position'], b['position']
        if before is not None and after is None:
            raise ValueError('An available answer disappeared')
        if before is None and after is not None:
            new += 1
            new_hits += int(after <= 5)
        by_group[a['component']].append(int(after is not None and after <= 5)
                                        - int(before is not None and before <= 5))
    return {'612': encoder.describe(left), '733': encoder.describe(right),
            'paired': delta, 'newly_available': new, 'newly_available_hits': new_hits,
            'net_previously_available': delta['wins'] - delta['losses'] - new_hits,
            'groups': len(by_group),
            'mean_group_delta': sum(sum(g) / len(g) for g in by_group.values()) / len(by_group)}


def summarize(predictions):
    output = {}
    for key, group in predictions.items():
        a, b = group['612'], group['733']
        output[key] = compare(a, b)
        if key == 'grouped_cv':
            output['original'] = compare(a[:OLD], b[:OLD])
            output['added'] = compare(a[OLD:], b[OLD:])
        else:
            output['family'] = {f: {size: rank.score([r for r in rows if r['family'] == f], 'neural')
                                    for size, rows in group.items()}
                                for f in sorted({r['family'] for r in a})}
    return output


def evidence(folder, records):
    path = folder / 'features.jsonl'
    expected = ref.read_json(ROOT / 'experiments/017b_growth/results.json')['profile']
    if sha(path) != expected['features_sha256']:
        raise ValueError('Unexpected 017B feature export')
    features = [json.loads(line) for line in path.read_text().splitlines()]
    return coverage018a.audit(records, features)


def run(folder):
    records, questions, saved = inputs(folder)
    predictions = predict(records, questions, saved)
    report = summarize(predictions)
    report["property_audit"] = evidence(folder, records)
    LOCAL.mkdir(exist_ok=True, parents=True)
    ref.write_json(LOCAL / 'predictions.json', predictions)
    report.update(lock=LOCK, predictions_sha256=sha(LOCAL / 'predictions.json'))
    for key in ('development', 'grouped_cv', 'original', 'added'):
        print(key, report[key], flush=True)
    ref.write_json(REPORT / 'results.json', report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, default=ROOT / 'data/replay/017b')
    run(parser.parse_args().snapshot)
