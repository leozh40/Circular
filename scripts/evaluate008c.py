"""Test added physical descriptions against the fixed 008 retrieval bank."""
from collections import Counter
import csv
import json

from scripts import evaluate008 as base, evaluate008b as prev, prepare007c as prep
from scripts import ranking007d as rank, transfer006 as ref
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/008c_material_properties'
LOCAL = ROOT / 'data/008c'
LOCK = '05643901c8217b135a9d4272c23e8d89ecc6f7904d15b2da5b0b29377b36875a'
FAMILIES = {'wood': 8, 'paper': 4, 'textile': 4}
EXTRAS = {'name': (), 'form': ('form',), 'condition': ('condition',), 'both': ('form', 'condition')}


def verify():
    prev.verify()
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Changed 008C lock')
    for name, checksum in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / name) != checksum:
            raise ValueError('Changed input ' + name)


def screen(rows, prior):
    protected = set()
    history = []
    for r in prior:
        if {'project', 'url', 'supplier', 'recipient'} <= r.keys():
            protected.update(prep.identifiers(r))
        if 'alternate_url' in r:
            protected.add(('document', prep.document(r['alternate_url'])))
            r = dict(r, sources=[*r.get('sources', []), r['alternate_url']])
        history.append(r)
    for r in rows:
        details = [r[k] for k in EXTRAS['both'] if r[k]]
        if (not details or any(v != v.strip() for v in details)
                or len(set([r['material'], *details])) != 1 + len(details)):
            raise ValueError('Invalid properties ' + r['id'])
    base.screen([{k: v for k, v in r.items() if k not in EXTRAS['both']} for r in rows],
                history, protected)


def cases(earlier, names):
    rows = ref.read_json(REPORT / 'cases.json')
    if len({r['id'] for r in rows}) != len(rows) or Counter(r['family'] for r in rows) != FAMILIES:
        raise ValueError('Unexpected case membership')
    prior = prep.source.previous() + earlier + names
    for name in ('annotations', 'maestri'):
        prior.extend(json.loads(line) for line in (prep.PARENT / (name + '.jsonl')).read_text().splitlines())
    screen(rows, prior)
    return rows, len(prior)


def replay(earlier, names):
    baselines, _ = base.graph.inputs()
    normalize, fit = prev.prepare(*baselines['006d'])
    bank = fit[0]
    if len(bank['training_keys']) != 208 or len(bank['labels']) != 110 or len(base.model.SEEDS) != 5:
        raise ValueError('Changed training setup')
    expected = ref.read_json(prev.REPORT / 'results.json')
    original = ref.read_json(base.REPORT / 'results.json')
    for key, cohort in [('replay', earlier), ('fresh', names)]:
        data = prev.predict(cohort, normalize, fit)
        if prev.summarize(data, bank['labels']) != expected[key]:
            raise ValueError('008B mismatch ' + key)
        if key == 'replay':
            raw = data['raw']
            if (base.scores(raw['material']) != original['full']
                    or base.scores(raw['probe']) != original['probes']
                    or base.scores(raw['material'], original['seeds']) != original['seeds']):
                raise ValueError('008 mismatch')
    return fit


def description(r, mode):
    return ', '.join([r['material'], *(r[k] for k in EXTRAS[mode] if r[k])])


def predict(rows, fit):
    queries = [dict(id=r['id'], component=r['id'], family=r['family'], material=description(r, mode),
                    activities=[r['activity']]) for mode in EXTRAS for r in rows]
    predictions = iter(base.evaluate(queries, *fit))
    return {mode: [next(predictions) for _ in rows] for mode in EXTRAS}


def summarize(rows, data, labels):
    if set(data) != set(EXTRAS):
        raise ValueError('Missing or unexpected variant')
    for mode, group in data.items():
        for r, p in zip(rows, group, strict=True):
            if (p['id'] != r['id'] or p['component'] != r['id'] or p['family'] != r['family']
                    or p['activities'] != [r['activity']] or p['material'] != description(r, mode)):
                raise ValueError('Misaligned evaluation ' + mode)
    masks = {f: [r['family'] == f for r in rows] for f in FAMILIES}
    masks['covered'] = [r['activity'] in labels for r in rows]
    for mode, fields in EXTRAS.items():
        if fields:
            masks[mode] = [all(r[k] for k in fields) for r in rows]
    subsets = {}
    for key, mask in masks.items():
        if any(mask):
            subsets[key] = dict(questions=sum(mask), scores={
                mode: rank.score([p for p, keep in zip(group, mask) if keep], 'neural')
                for mode, group in data.items()})
    return dict(questions=len(rows), scores={mode: base.scores(group) for mode, group in data.items()},
                neural_vs_name={mode: rank.paired(data['name'], group, 'neural')
                                for mode, group in data.items() if mode != 'name'},
                neural_subsets=subsets)


def export(rows, data):
    path = LOCAL / 'Circular-008C-comparison.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['ID', 'Project', 'Family', 'Material', 'Form', 'Condition', 'Documented activity',
                         'Method', 'Variant', 'Query', 'Rank', 'Top five', 'Source'])
        for i, r in enumerate(rows):
            for method in base.METHODS:
                for mode, group in data.items():
                    p = group[i]
                    writer.writerow([r['id'], r['project'], r['family'], r['material'], r['form'],
                                     r['condition'], r['activity'], method, mode, p['material'],
                                     rank.rank(p[method], p['activities']) or 'miss',
                                     ' | '.join(p[method][:5]), r['url']])
    return sha(path)


def audit_wood(rows, bank):
    """Post-hoc error inspection only. Counts are training questions, not projects."""
    targets = bank['semantic_targets'].bool()
    names = [name for _, name in bank['training_keys']]
    activities = sorted({r['activity'] for r in rows if r['family'] == 'wood'})
    examples = {}
    for activity in activities:
        if activity not in bank['labels']:
            examples[activity] = []
            continue
        active = targets[:, bank['labels'].index(activity)]
        examples[activity] = [name for name, keep in zip(names, active, strict=True) if keep]
    return examples


def run():
    verify()
    earlier = base.cases()
    names, _ = prev.cases(earlier)
    rows, count = cases(earlier, names)
    fit = replay(earlier, names)
    data = predict(rows, fit)
    result = summarize(rows, data, fit[0]['labels'])
    LOCAL.mkdir(parents=True, exist_ok=True)
    result.update(lock=LOCK, prior_records=count, comparison_sha256=export(rows, data))
    ref.write_json(LOCAL / 'wood_training_examples.json', audit_wood(rows, fit[0]))
    ref.write_json(LOCAL / 'predictions.json', data)
    ref.write_json(REPORT / 'results.json', result)
    return result


if __name__ == '__main__':
    run()
