"""Compare 004 and reviewed activity rankings on the same held-out parks."""
import argparse
from collections import defaultdict
import json

import numpy as np
import torch

from scripts.encode003 import checkpoint_fingerprints, encode_names, load_encoder
from scripts.labels005 import LABELS
from scripts.materials005 import material
from scripts.quality005 import PRIVATE, REPORT, ROOT, audit, group, rule_hashes
from scripts.recipient004 import (
    METHODS, RIDGE_ALPHA, aggregate, evaluate, fit_refit, park_summary,
    rank_refit, training_data, write_json,
)

ENCODER = ROOT / 'data/003_encoder'
REFIT = PRIVATE / 'recipient_refit.pt'


def matched_questions(rows):
    """Keep only unambiguous one-to-one questions with identical reviewed truth."""
    before = group(rows, old=True)
    after = group(rows)
    links, reverse = defaultdict(set), defaultdict(set)
    for row in rows:
        if row['old_label'] and row['label']:
            old = row['park'], row['old_material']
            new = row['park'], row['material']
            links[old].add(new)
            reverse[new].add(old)
    pairs = []
    for old, new_keys in sorted(links.items()):
        if len(new_keys) != 1:
            continue
        new = next(iter(new_keys))
        truth = {LABELS[label][0] for label in before[old]} - {None}
        if len(reverse[new]) == 1 and truth and truth == after[new]:
            pairs.append((old, new, truth))
    return pairs


def paired_summary(details):
    """Paired changes with equal park weights and resampling of entire parks."""
    parks = sorted({d['park'] for d in details})
    if not parks:
        raise ValueError('No aligned questions')
    draws = np.random.default_rng(5).integers(len(parks), size=(10000, len(parks)))
    results = {}
    for method in METHODS:
        change = np.array([row[method]['new_hit'] - row[method]['old_hit'] for row in details])
        per_park = np.array([np.mean([v for d, v in zip(details, change) if d['park'] == p])
                             for p in parks])
        results[method] = {
            'old_hits': sum(row[method]['old_hit'] for row in details),
            'new_hits': sum(row[method]['new_hit'] for row in details),
            'wins': int(sum(change > 0)), 'losses': int(sum(change < 0)),
            'park_mean_change': float(per_park.mean()),
            'park_bootstrap_95': np.quantile(per_park[draws].mean(axis=1), [0.025, 0.975]).tolist(),
        }
    return {'questions': len(details), 'parks': len(parks), 'methods': results}


def paired_comparison(rows, original, cleaned):
    """Score the original five positions as delivered. No backfilling invalid slots."""
    old = {(r['park'], r['material']): r['top5'] for r in original}
    new = {(r['park'], r['material']): r['top5'] for r in cleaned}
    details = []
    for a, b, truth in matched_questions(rows):
        detail = {'park': a[0], 'before': a[1], 'after': b[1], 'truth': sorted(truth)}
        for method in METHODS:
            mapped = {LABELS[label][0] for label in old[a][method]} - {None}
            detail[method] = {'old_hit': int(bool(truth & mapped)),
                              'new_hit': int(bool(truth.intersection(new[b][method])))}
        details.append(detail)
    return paired_summary(details), details


def run_experiment():
    rows, audit_info = audit()
    old, clean = group(rows, old=True), group(rows)
    if {p for p, _ in old} != {p for p, _ in clean}:
        raise ValueError('The set of evaluation parks has changed')
    previous = json.loads((ROOT / 'experiments/004_evidence/recipient.json').read_text())
    fingerprint = checkpoint_fingerprints(ENCODER)
    if any(previous['encoder'][k] != v for k, v in fingerprint.items()) or RIDGE_ALPHA != previous['ridge_alpha']:
        raise ValueError('The comparison requires the 004 encoder and ridge penalty')
    tokenizer, encoder = load_encoder(ENCODER)

    def score(queries):
        names = sorted({name for _, name in queries})
        vectors = dict(zip(names, torch.from_numpy(encode_names(names, tokenizer, encoder, 32))))
        folds, predictions = evaluate(queries, vectors)
        return vectors, folds, predictions

    _, original_folds, original = score(old)
    if original_folds != previous['folds']:
        raise ValueError('004 fold replay mismatch. Check inputs and environment.')
    vectors, folds, predictions = score(clean)
    matched, details = paired_comparison(rows, original, predictions)
    summary = {
        'rules_sha256': audit_info['rules_sha256'], 'encoder': fingerprint,
        'ridge_alpha': RIDGE_ALPHA, 'original_folds_reproduced': True,
        'original_pooled': aggregate(original), 'clean_pooled': aggregate(predictions),
        'clean_park_macro': park_summary(folds), 'matched': matched,
        'clean_queries_by_park': {park: f['queries'] for park, f in folds.items()},
        'unseen_material': aggregate([r for r in predictions if not r['material_seen_in_training']]),
    }
    write_json(PRIVATE / 'predictions.json', predictions)
    write_json(PRIVATE / 'matched.json', details)
    write_json(REPORT / 'results.json', summary)
    # The all-park refit is used only after scoring, for local demonstrations.
    labels, train, targets = training_data(sorted(clean), clean, vectors)
    support = defaultdict(list)
    for row in rows:
        if row['label']:
            support[row['material']].append({
                'activity': row['label'], 'park': row['park'],
                'source_row': int(row['source']['source_row']), 'source_url': row['source']['source_url'],
            })
    torch.save({'support': dict(support), 'encoder': fingerprint, 'ridge_alpha': RIDGE_ALPHA,
                'rules_sha256': audit_info['rules_sha256'], 'labels': labels,
                'semantic_train': train, 'semantic_targets': targets,
                **fit_refit(train, targets)}, REFIT)
    return summary


def predict(query):
    name, family, _ = material({'Transaction': query})
    if not name:
        raise ValueError('Provide a material name')
    fitted = torch.load(REFIT, map_location='cpu', weights_only=True)
    if fitted['rules_sha256'] != rule_hashes():
        raise ValueError('Refit the model after changing material or recipient rules')
    if (fitted['encoder'] != checkpoint_fingerprints(ENCODER)
            or fitted['ridge_alpha'] != RIDGE_ALPHA):
        raise ValueError('Refit the model with the current encoder and ridge penalty')
    tokenizer, encoder = load_encoder(ENCODER)
    vector = torch.from_numpy(encode_names([name], tokenizer, encoder, 32))[0]
    support = fitted['support'].get(name, [])
    return {'material': name, 'family': family, 'exact_material_records': support,
            'evidence': ('Historical occurrences of this material. Demand unknown.' if support else
                         'No exact material in training. Suggestions are extrapolations. Demand unknown.'),
            **rank_refit(vector, fitted)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--material')
    args = parser.parse_args()
    print(json.dumps(predict(args.material) if args.material is not None else run_experiment(), indent=2))
