"""Compare original, expanded and text-routed policies on mixed materials."""
from collections import Counter
import csv

from scripts import evaluate008 as base, evaluate008d as prev, ranking007d as rank
from scripts import transfer006 as ref
from scripts.sources007b import ROOT, sha
from scripts.wood008e import use_expanded

REPORT = ROOT / 'experiments/008e_mixed_materials'
LOCAL = ROOT / 'data/008e'
LOCK = '4cf78e1edc01d4092e339357d5bd189e4bbc648545d41fd9aa367607de22b69d'
POLICIES = (*prev.ARMS, 'routed')
FAMILIES = dict(wood=16, food=8, fibre=8, minerals=8, polymers=8)


def verify():
    prev.verify()
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Changed 008E lock')
    for name, checksum in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / name) != checksum:
            raise ValueError('Changed input ' + name)


def screen(rows, prior):
    if (Counter(r['family'] for r in rows) != FAMILIES or
            sum(r['family'] == 'wood' and r['activity'] in prev.ACTIVITIES for r in rows) != 8):
        raise ValueError('Changed benchmark mix')
    prev.screen(rows, prior)


def replay(rows):
    prior, earlier, paired, properties = prev.history()
    old = ref.read_json(prev.REPORT / 'cases.json')
    prev.screen(old, prior)
    screen(rows, prior + old)
    train, test = prev.split(old)
    original, _ = prev.baseline(earlier, paired, properties)
    fits = {'baseline': original, 'expanded': prev.expand(train, original)}
    banks = {arm: fit[0] for arm, fit in fits.items()}
    data = {arm: {f: prev.predict(test, f, fit) for f in prev.FIELDS} for arm, fit in fits.items()}
    report = ref.read_json(prev.REPORT / 'results.json')
    for key, value in prev.summarize(test, data, banks).items():
        if value != report[key]:
            raise ValueError('008D mismatch ' + key)
    return fits, earlier, len(prior) + len(old)


def predict(rows, field, fits):
    # Both policies run for the paired evaluation. The selection uses only the input text.
    data = {arm: prev.predict(rows, field, fits[arm]) for arm in prev.ARMS}
    routed = []
    for r, a, b in zip(rows, data['baseline'], data['expanded'], strict=True):
        for p in (a, b):
            if (p['id'] != r['id'] or p['component'] != r['id'] or p['material'] != r[field]
                    or p['family'] != r['family'] or p['activities'] != [r['activity']]):
                raise ValueError('Unpaired output')
        routed.append(b if use_expanded(r[field]) else a)
    return dict(**data, routed=routed)


def compare(data):
    a, b, c = (data[policy] for policy in POLICIES)
    return dict(expanded_vs_baseline=rank.paired(a, b, 'neural'),
                routed_vs_baseline=rank.paired(a, c, 'neural'),
                routed_vs_expanded=rank.paired(b, c, 'neural'))


def summarize(rows, field, data, labels):
    masks = {k: [r['family'] == k for r in rows] for k in FAMILIES}
    masks['nonwood'] = [not w for w in masks['wood']]
    for key, seen in [('wood_targeted', True), ('wood_other', False)]:
        masks[key] = [r['family'] == 'wood' and (r['activity'] in prev.ACTIVITIES) == seen
                      for r in rows]
    masks['covered'] = [r['activity'] in labels for r in rows]
    selected = [use_expanded(r[field]) for r in rows]
    subsets = {}
    for name, mask in masks.items():
        group = {k: [r for r, keep in zip(v, mask, strict=True) if keep] for k, v in data.items()}
        subsets[name] = dict(projects=sum(mask), covered=sum(a and b for a, b in zip(mask, masks['covered'])),
                             sent_to_expanded=sum(a and b for a, b in zip(mask, selected)),
                             scores={k: rank.score(v, 'neural') for k, v in group.items()},
                             paired=compare(group))
    slots = {k: sum(a in prev.ACTIVITIES for r in v if r['family'] != 'wood' for a in r['neural'][:5])
             for k, v in data.items()}
    return dict(scores={k: base.scores(v) for k, v in data.items()}, paired=compare(data),
                neural_subsets=subsets, nonwood_target_slots=slots,
                false_positives=[r['id'] for r, on in zip(rows, selected) if on and r['family'] != 'wood'],
                false_negatives=[r['id'] for r, on in zip(rows, selected) if not on and r['family'] == 'wood'])


def robust(data):
    both = {}
    for k in POLICIES:
        a, b = (data[f][k] for f in prev.FIELDS)
        if any(x['id'] != y['id'] or x['activities'] != y['activities'] for x, y in zip(a, b, strict=True)):
            raise ValueError('Unpaired wording')
        both[k] = [p and q for p, q in zip(prev.hits(a), prev.hits(b), strict=True)]
    return dict(hits={k: sum(v) for k, v in both.items()},
                routed_vs_baseline=prev.names.compare(both['baseline'], both['routed']),
                routed_vs_expanded=prev.names.compare(both['expanded'], both['routed']))


def export(rows, data):
    path = LOCAL / 'Circular-008E-comparison.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['ID', 'Project', 'Family', 'Activity', 'Wording', 'Query', 'Method', 'Route',
                      *(p.title() + ' rank' for p in POLICIES), *(p.title() + ' top five' for p in POLICIES),
                      'Source'])
        for i, r in enumerate(rows):
            for field, answers in data.items():
                choice = 'expanded' if use_expanded(r[field]) else 'baseline'
                for method in ('neural', *[m for m in base.METHODS if m != 'neural']):
                    orders = [answers[k][i][method][:5] for k in POLICIES]
                    out.writerow([r['id'], r['project'], r['family'], r['activity'], field, r[field],
                                  method, choice, *(rank.rank(v, [r['activity']]) or 'miss' for v in orders),
                                  *(' | '.join(v) for v in orders), r['url']])
    return sha(path)


def run():
    verify()
    rows = ref.read_json(REPORT / 'cases.json')
    fits, earlier, prior_count = replay(rows)
    labels = fits['baseline'][0]['labels']
    data = {field: predict(rows, field, fits) for field in prev.FIELDS}
    cans = [r for r in earlier if r['material'] == 'used aluminium beverage cans']
    if len(cans) != 1:
        raise ValueError('Missing aluminium replay')
    check = predict(cans, 'material', fits)
    result = dict(lock=LOCK, prior_records=prior_count, projects=len(rows),
                  policies={k: len(fit[0]['training_keys']) for k, fit in fits.items()},
                  activity_count=len(labels),
                  variants={f: summarize(rows, f, v, labels) for f, v in data.items()},
                  neural_both=robust(data),
                  aluminium_replay={k: group[0]['neural'] for k, group in check.items()})
    LOCAL.mkdir(parents=True, exist_ok=True)
    result['comparison_sha256'] = export(rows, data)
    ref.write_json(LOCAL / 'predictions.json', data)
    ref.write_json(REPORT / 'results.json', result)
    return result


if __name__ == '__main__':
    run()
