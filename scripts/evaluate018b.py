"""Measure correction models on the same connected folds as 018A."""
import argparse
import hashlib
import json
from pathlib import Path

import torch

from scripts import correct018b as correction, material016, signals018b, text018b as text
from scripts.text018b import LOCAL, REPORT, ROOT, prior, ref, sha

EXPECTED = '9d131104f2ebc72959987fa301ee64454443b45890e4e1b6153c32c9e5bc673a'


def load_cache():
    cache = torch.load(LOCAL / 'text.pt', map_location='cpu', weights_only=True)
    h = hashlib.sha256()
    for key, batch in sorted(cache.items()):
        h.update(repr((key, batch['labels'])).encode())
        for field in ('base', 'similarity', 'targets'):
            h.update(batch[field].numpy().tobytes())
    if h.hexdigest() != EXPECTED:
        raise ValueError('Unexpected text scores or support matrices')
    return cache


def attributes(rows, folder):
    path = folder / 'features.jsonl'
    if sha(path) != ref.read_json(ROOT / 'experiments/017b_growth/results.json')['profile']['features_sha256']:
        raise ValueError('Unexpected 017B properties')
    if sha(ROOT / 'scripts/material016.py') != ref.read_json(
            ROOT / 'experiments/016b_enrichment/results.json')['inputs']['material016.py']:
        raise ValueError('Unexpected extractor')
    reviewed = [json.loads(line) for line in path.read_text().splitlines()]
    derived = [material016.classify(row['material'])[0] for row in rows]
    changes = sum(any(set(a[k]) != set(b[k]) for k in signals018b.FIELDS)
                  for a, b in zip(derived, reviewed, strict=True))
    return derived, reviewed, changes


def prepare(rows, dev, cache, derived, reviewed):
    batches = {}
    for key in text.exclusion_sets():
        train, test = text.partition(rows, dev, key)
        data = cache[key]
        groups = [r['component'] for r in train]
        training = [derived[r['id']] for r in train]
        query = [derived[r['id']] for r in test] if key else [
            material016.classify(r['material'])[0] for r in test]
        generator = torch.Generator().manual_seed(7)
        permuted = [training[i] for i in torch.randperm(len(training), generator=generator).tolist()]

        def features(x, q):
            return signals018b.signals(data['similarity'], data['targets'], groups, x, q)

        batches[key] = dict(base=data['base'], labels=data['labels'],
                            derived=features(training, query), shuffled=features(permuted, query),
                            reviewed=features([reviewed[r['id']] for r in train],
                                              [reviewed[r['id']] for r in test] if key else query))
        if key:
            batches[key].update(folds=torch.tensor([r['fold'] for r in test]),
                                y=torch.tensor([[a in r['activities'] for a in data['labels']]
                                                for r in test], dtype=torch.float32))
    return batches


def ranked(rows, labels, logits):
    orders = text.order(logits.mean(0), labels)
    seeds = {f'neural_{seed}': text.order(scores, labels)
             for seed, scores in zip(text.model.SEEDS, logits, strict=True)}
    return [dict(row, position=next((j for j, a in enumerate(order, 1) if a in row['activities']), None),
                 neural=order[:5], first_ten=order[:10], **{k: v[i][:5] for k, v in seeds.items()})
            for i, (row, order) in enumerate(zip(rows, orders, strict=True))]


def evaluate(rows, dev, batches):
    output = {k: {arm: [] for arm in correction.ARMS} for k in ('development', 'grouped_cv')}
    counts = []
    for outer in (None, *text.baseline.FOLDS):
        key = () if outer is None else (outer,)
        train = correction.practice(batches, outer)
        test = batches[key]
        _, queries = text.partition(rows, dev, key)
        mode = 'grouped_cv' if key else 'development'
        counts.append(dict(outer_fold=outer, eligible=len(train['y'])))
        for arm in correction.ARMS:
            scores = correction.fit_predict(train, test, arm)
            output[mode][arm].extend(ranked(queries, test['labels'], scores))
        print('Completed', counts[-1], flush=True)
    for result in output['grouped_cv'].values():
        result.sort(key=lambda r: r['id'])
        if [r['id'] for r in result] != list(range(len(rows))):
            raise ValueError('Incomplete outer evaluation')
    return output, counts


def summarize(output, saved):
    report = {}
    for mode, arms in output.items():
        control = saved[mode]
        report[mode] = {'text': prior.encoder.describe(control)}
        for name, rows in arms.items():
            # The 015 comparison helper calls its right-hand metrics 'mpnet'.
            # Both sides of this experiment use the same frozen MiniLM scores.
            paired = prior.encoder.compare(control, rows)
            report[mode][name] = dict(**paired['mpnet'], paired=paired['top_five_change'],
                                      top_ten_gains=paired['top_ten_gains'],
                                      top_ten_losses=paired['top_ten_losses'])
        report[mode]['steps'] = {right + '_vs_' + left: prior.rank.paired(arms[left], arms[right], 'neural')
                                 for left, right in [('family_stage', 'four_linear'),
                                                     ('four_linear', 'four_neural'),
                                                     ('four_neural', 'reviewed')]}
    return report


def run(folder):
    torch.set_num_threads(2)
    rows, dev, saved = text.inputs(folder)
    derived, reviewed, changes = attributes(rows, folder)
    batches = prepare(rows, dev, load_cache(), derived, reviewed)
    output, counts = evaluate(rows, dev, batches)
    report = summarize(output, saved)
    ref.write_json(LOCAL / 'predictions.json', output)
    report.update(plan=text.PLAN, text_cache=EXPECTED, training=counts, changed_profiles=changes,
                  predictions_sha256=sha(LOCAL / 'predictions.json'))
    ref.write_json(REPORT / 'results.json', report)
    for mode in output:
        for name in ('text', *correction.ARMS):
            r = report[mode][name]
            print(mode, name, r['hits_at_1'], r['hits_at_5'], r['top_ten'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, default=text.DEFAULT)
    run(parser.parse_args().snapshot)
