"""Measure transfer from additional EU cases to a locked Japanese case set."""
import argparse
from collections import Counter, defaultdict
import csv
import json

import numpy as np
import torch

from scripts.encode003 import checkpoint_fingerprints, encode_names, load_encoder
from scripts.guards006 import overlap_flags, validate
from scripts.materials005 import material
from scripts.quality005 import ROOT, SOURCE, SOURCE_HASH, classify, digest, group, rule_hashes
from scripts.recipient004 import (
    METHODS, RIDGE_ALPHA, exact_rank, fit_refit, normalize, rank_refit, training_data, write_json,
)

REPORT = ROOT / 'experiments/006_transfer'
LOCAL = ROOT / 'data/006'
ENCODER = ROOT / 'data/003_encoder'
LOCK = 'fc8c34a85d5dd281a9e4b1ef67545e2e0f36964e35ec65deed3395d79cb2605d'
FILES = ('eu_food.json', 'eu_industry.json', 'jp_food.json', 'jp_industry.json')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def locked_cases():
    if digest(REPORT / 'lock.json') != LOCK:
        raise ValueError('Unexpected protocol lock')
    locked = read_json(REPORT / 'lock.json')
    for filename in (*FILES, 'protocol.md'):
        if digest(REPORT / filename) != locked[filename]:
            raise ValueError(f'Changed study input: {filename}')
    rows = []
    for filename in FILES:
        prefix = filename[0] + filename[3]
        batch = read_json(REPORT / filename)
        if not batch or any(not r['id'].startswith(prefix) for r in batch):
            raise ValueError(f'Case IDs do not match {filename}')
        rows.extend(batch)
    validate(rows)
    excluded = set(locked['excluded_eu_ids'])
    eu = [r for r in rows if r['country'] != 'JP' and r['id'] not in excluded]
    jp = [r for r in rows if r['country'] == 'JP']
    if sorted(r['id'] for r in jp) != locked['japan_test_ids']:
        raise ValueError('Unrecognised test membership')
    return rows, eu, jp, excluded


def cases():
    rows, eu, jp, excluded = locked_cases()
    path = ROOT / 'data/005/evidence.json'
    if digest(path) != '1a05ec5ee6a3d1ecfac4efaebf3fde7ea078aedad302ccc63f84af34d5de3b70':
        raise ValueError('Unexpected prior evidence snapshot')
    prior = read_json(path)
    if prior['summary'] != read_json(ROOT / 'experiments/005_quality/evidence.json'):
        raise ValueError('Regenerate the 005 evidence index')
    flags = overlap_flags(rows, prior['records'])
    unresolved = {f['id'] for f in flags} - excluded
    if unresolved:
        raise ValueError(f'Unresolved possible overlaps: {sorted(unresolved)}')
    return rows, eu, jp, flags


def canonical(text):
    return material({'Transaction': text})[0]


def training_sets(original, eu):
    original_labels = set().union(*original.values())
    variants = {'original': original}
    for name in ('known_only', 'expanded'):
        queries = {key: set(targets) for key, targets in original.items()}
        for row in eu:
            if row['country'] == 'JP' or not row['id'].startswith('e'):
                raise ValueError('Test case in training set')
            label = normalize(row['activity'])
            if name == 'known_only' and label not in original_labels:
                continue
            key = ('EU:' + normalize(row['project']), canonical(row['material']))
            queries.setdefault(key, set()).add(label)
        variants[name] = queries
    return variants


def embed(names, tokenizer, encoder):
    names = sorted(set(names))
    return dict(zip(names, torch.from_numpy(encode_names(names, tokenizer, encoder, 32))))


def fit(queries, tokenizer, encoder):
    vectors = embed((m for _, m in queries), tokenizer, encoder)
    labels, x, y = training_data(sorted(queries), queries, vectors)
    counts = Counter()
    by_material = defaultdict(Counter)
    for (_, name), targets in queries.items():
        counts.update(targets)
        by_material[name].update(targets)
    return {'labels': labels, 'training_keys': sorted(queries), 'semantic_train': x, 'semantic_targets': y,
            'counts': dict(counts), 'lookup': {k: dict(v) for k, v in by_material.items()},
            **fit_refit(x, y)}


def rankings(name, vector, fitted):
    result = rank_refit(vector, fitted)
    counts = fitted['counts']
    return {'frequency': exact_rank(Counter(), counts),
            'exact_material': exact_rank(Counter(fitted['lookup'].get(name, {})), counts),
            'semantic_max_cosine': result['semantic_max_cosine_top5'],
            'minilm_ridge': result['recipient_proxy_top5']}


def score(test, vectors, fitted):
    predictions = []
    for r in test:
        name = canonical(r['material'])
        answers = rankings(name, vectors[name], fitted)
        target = normalize(r['activity'])
        positions = {method: top.index(target) + 1 if target in top else 0
                     for method, top in answers.items()}
        predictions.append({'id': r['id'], 'project': r['project'], 'scope': r['scope'],
                            'covered': target in fitted['labels'], 'target': target,
                            'known_material': name in fitted['lookup'], 'material': name,
                            'ranks': positions, 'top5': answers})
    return predictions


def summary(rows):
    n = len(rows)
    out = {'questions': n, 'covered': sum(r['covered'] for r in rows),
           'known_material': sum(r['known_material'] for r in rows)}
    if n:
        for method in METHODS:
            ranks = [r['ranks'][method] for r in rows]
            hits = sum(v > 0 for v in ranks)
            out[method] = {'hits_at_1': ranks.count(1), 'hits_at_5': hits,
                           'hit_at_5': hits / n,
                           'mrr_at_5': sum(1.0 / v for v in ranks if v) / n}
    return out


def paired(before, after):
    def index(rows):
        indexed = {r['id']: r for r in rows}
        if not indexed or len(indexed) != len(rows):
            raise ValueError('Require unique test questions')
        return indexed
    left, right = index(before), index(after)
    if left.keys() != right.keys():
        raise ValueError('Cannot compare different questions')
    groups = defaultdict(list)
    for key in sorted(left):
        if any(left[key][k] != right[key][k] for k in ('project', 'material', 'target', 'scope')):
            raise ValueError('Test question changed')
        groups[left[key]['project']].append(key)
    rng = np.random.default_rng(6)
    draws = rng.integers(len(groups), size=(10000, len(groups)))
    result = {}
    for method in METHODS:
        delta = {k: int(bool(right[k]['ranks'][method])) - int(bool(left[k]['ranks'][method]))
                 for k in left}
        changes = np.array([np.mean([delta[k] for k in ids]) for ids in groups.values()])
        result[method] = {
            'wins': sum(v == 1 for v in delta.values()), 'losses': sum(v == -1 for v in delta.values()),
            'project_mean_delta': float(changes.mean()),
            'bootstrap_95': np.quantile(changes[draws].mean(axis=1), [0.025, 0.975]).tolist(),
        }
    return result


def run():
    rows, eu, test, flags = cases()
    previous = read_json(ROOT / 'experiments/005_quality/results.json')
    fingerprint = checkpoint_fingerprints(ENCODER)
    if (digest(SOURCE) != SOURCE_HASH or previous['rules_sha256'] != rule_hashes()
            or previous['encoder'] != fingerprint or previous['ridge_alpha'] != RIDGE_ALPHA):
        raise ValueError('Experiment 005 input or model mismatch')
    with SOURCE.open(encoding='utf-8', newline='') as handle:
        original = group([classify(r) for r in csv.DictReader(handle)])
    variants = training_sets(original, eu)
    tokenizer, encoder = load_encoder(ENCODER)
    fits = {name: fit(training, tokenizer, encoder) for name, training in variants.items()}
    # Encode the test materials separately. No label or contextual text is an input.
    vectors = embed((canonical(r['material']) for r in test), tokenizer, encoder)
    outputs = {name: score(test, vectors, model) for name, model in fits.items()}
    base = outputs['original']
    covered = {r['id'] for r in base if r['covered']}
    report = {
        'lock_sha256': LOCK, 'base_source_sha256': SOURCE_HASH, 'encoder': fingerprint,
        'ridge_alpha': RIDGE_ALPHA, 'case_count': len(rows), 'eu_included': len(eu),
        'prior_overlap_flags': len(flags), 'flagged_ids': sorted({f['id'] for f in flags}),
        'test_projects': len({r['project'] for r in test}),
        'training': {name: {'questions': len(data), 'labels': len(fits[name]['labels']),
                            'groups': len({p for p, _ in data})} for name, data in variants.items()},
        'all': {k: summary(v) for k, v in outputs.items()},
        'already_covered': {k: summary([r for r in v if r['id'] in covered]) for k,v in outputs.items()},
        'without_internal_or_one_off': {
            k: summary([r for r in v if r['scope'] == 'unspecified_or_external']) for k,v in outputs.items()},
        'expanded_minus_original': paired(base, outputs['expanded']),
    }
    LOCAL.mkdir(parents=True, exist_ok=True)
    write_json(LOCAL / 'predictions.json', outputs)
    write_json(LOCAL / 'flags.json', flags)
    torch.save({'model': fits['expanded'], 'lock': LOCK, 'encoder': fingerprint,
                'rules': rule_hashes(), 'ridge_alpha': RIDGE_ALPHA}, LOCAL / 'expanded.pt')
    write_json(REPORT / 'results.json', report)
    return report


def suggest(text):
    name = canonical(text)
    if not name:
        raise ValueError('Enter a material')
    saved = torch.load(LOCAL / 'expanded.pt', map_location='cpu', weights_only=True)
    if (saved['encoder'] != checkpoint_fingerprints(ENCODER) or saved['rules'] != rule_hashes()
            or saved['lock'] != LOCK or saved['ridge_alpha'] != RIDGE_ALPHA):
        raise ValueError('Run the experiment again before making predictions')
    _, eu, _, _ = locked_cases()
    tokenizer, encoder = load_encoder(ENCODER)
    vector = embed([name], tokenizer, encoder)[name]
    model = saved['model']
    result = rankings(name, vector, model)
    # Show the actual supporting training material for each similarity suggestion.
    links = {(canonical(r['material']), normalize(r['project'])): r['url'] for r in eu}
    matches = []
    similarities = model['semantic_train'] @ vector
    for activity in result['semantic_max_cosine']:
        column = model['labels'].index(activity)
        best = similarities.masked_fill(~model['semantic_targets'][:, column].bool(), -torch.inf).argmax()
        project, source_material = model['training_keys'][int(best)]
        url = (links[source_material, project[3:]] if project.startswith('EU:')
               else 'https://github.com/isdata-org/Industrial-Symbiosis-Word-Vectors')
        matches.append({'activity': activity, 'training_material': source_material,
                        'training_project': project, 'url': url})
    return {'material': name, 'experimental_suggestions': result,
            'similarity_evidence': matches,
            'exact_eu_sources': [r['url'] for r in eu if canonical(r['material']) == name],
            'warning': 'Historical possibilities only. Current supply and demand are unknown.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--material')
    args = parser.parse_args()
    print(json.dumps(run() if args.material is None else suggest(args.material), indent=2))
