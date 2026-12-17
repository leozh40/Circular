"""Evaluate additional wood examples on separate, source-linked projects."""
from collections import Counter
import csv
from hashlib import sha256
import json

import torch

from scripts import evaluate008 as base, evaluate008b as names, evaluate008c as prev
from scripts import prepare007c as prep, ranking007d as rank, transfer006 as ref
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/008d_wood_training'
LOCAL = ROOT / 'data/008d'
LOCK = 'd957598fd623210fd98443ecf8bbc1fe9da68c2611202fe0cb25340ae23bb605'
ACTIVITIES = ('furniture manufacturing', 'flooring product manufacturing',
              'craft manufacturing', 'particleboard manufacturing', 'fuel manufacturing',
              'pallet manufacturing', 'landscape materials production', 'power plant')
ARMS = ('baseline', 'expanded')
FIELDS = ('material', 'probe')


def verify():
    prev.verify()
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Changed 008D lock')
    for name, checksum in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / name) != checksum:
            raise ValueError('Changed input ' + name)


def history():
    earlier = base.cases()
    paired, _ = names.cases(earlier)
    properties, _ = prev.cases(earlier, paired)
    prior = prep.source.previous() + earlier + paired + properties
    for name in ('annotations', 'maestri'):
        prior.extend(json.loads(line) for line in (prep.PARENT / (name + '.jsonl')).read_text().splitlines())
    return prior, earlier, paired, properties


def screen(rows, prior):
    keys = set()
    history_rows = []
    for r in prior:
        if {'project', 'url', 'supplier', 'recipient'} <= r.keys():
            keys.update(prep.identifiers(r))
        if 'alternate_url' in r:
            keys.add(('document', prep.document(r['alternate_url'])))
            r = dict(r, sources=[*r.get('sources', []), r['alternate_url']])
        history_rows.append(r)
    if len({r['id'] for r in rows}) != len(rows) or any(
            not prep.party(r['recipient']) or len(r['probe']) >= len(r['material']) for r in rows):
        raise ValueError('Invalid project or wording')
    base.screen(rows, history_rows, keys)


def assign(rows):
    if Counter(r['activity'] for r in rows) != {a: 6 for a in ACTIVITIES}:
        raise ValueError('Unbalanced source set')

    def key(r):
        return sha256(prep.document(r['url']).encode()).hexdigest()

    if len({key(r) for r in rows}) != len(rows):
        raise ValueError('Duplicate documents')
    train = set()
    for a in ACTIVITIES:
        ordered = sorted((r for r in rows if r['activity'] == a), key=key)
        train.update(r['id'] for r in ordered[:3])
    return [dict(r, split='train' if r['id'] in train else 'test') for r in rows]


def split(rows):
    if rows != assign(rows):
        raise ValueError('Changed split')
    return tuple([r for r in rows if r['split'] == s] for s in ('train', 'test'))


def baseline(earlier, paired, properties):
    fit = prev.replay(earlier, paired)
    data = prev.predict(properties, fit)
    report = ref.read_json(prev.REPORT / 'results.json')
    for k, value in prev.summarize(properties, data, fit[0]['labels']).items():
        if report[k] != value:
            raise ValueError('008C baseline mismatch ' + k)
    return fit, data['name']


def training(rows):
    if (Counter(r['activity'] for r in rows) != {a: 3 for a in ACTIVITIES}
            or any(r['split'] != 'train' for r in rows)):
        raise ValueError('Training partition required')
    train, _, _ = base.previous.prepared()
    original, groups = base.training(prep.reference(), train)
    queries = dict(original)
    blocks = dict(zip(sorted(original), groups, strict=True))
    for r in rows:
        group = '008D:' + r['id']
        key = (group, r['material'])
        if group in blocks.values():
            raise ValueError('Duplicate training group')
        queries[key] = {r['activity']}
        blocks[key] = group
    return queries, [blocks[k] for k in sorted(queries)]


def expand(rows, fit):
    old, routes, original, encoder = fit
    queries, groups = training(rows)
    bank = ref.fit(queries, *encoder)
    if (bank['labels'] != old['labels'] or len(queries) != 232
            or bank['training_keys'] != sorted(queries)
            or not set(old['training_keys']).issubset(queries)):
        raise ValueError('Changed vocabulary or historical keys')
    fitted = base.model.fit(bank, original['activity_vectors'], groups)
    return bank, routes, fitted, encoder


def predict(rows, field, fit):
    queries = [dict(id=r['id'], component=r['id'], family=r.get('family', 'wood'), material=r[field],
                    activities=[r['activity']]) for r in rows]
    return base.evaluate(queries, *fit)


def hits(rows, method='neural'):
    return [bool(rank.rank(r[method], r['activities'])) for r in rows]


def summarize(test, data, banks):
    if not test or any(r['split'] != 'test' for r in test):
        raise ValueError('Expected held-out projects')
    for arm in ARMS:
        for field in FIELDS:
            for r, p in zip(test, data[arm][field], strict=True):
                if (p['id'] != r['id'] or p['component'] != r['id'] or p['material'] != r[field]
                        or p['activities'] != [r['activity']]):
                    raise ValueError('Misaligned prediction')

    def subset(indices):
        return dict(projects=len(indices), hits_at_5={
            arm: {field: sum(hits([data[arm][field][i] for i in indices])) for field in FIELDS}
            for arm in ARMS})

    by_activity = {a: subset([i for i, r in enumerate(test) if r['activity'] == a])
                   for a in ACTIVITIES}
    variants = {}
    for field in FIELDS:
        before, after = (data[arm][field] for arm in ARMS)
        exact = {arm: [r[field] in banks[arm]['lookup'] for r in test] for arm in ARMS}
        variants[field] = dict(
            scores={arm: base.scores(data[arm][field]) for arm in ARMS},
            neural_paired=rank.paired(before, after, 'neural'),
            neural_seeds={arm: base.scores(data[arm][field], [f'neural_{s}' for s in base.model.SEEDS])
                          for arm in ARMS},
            exact_matches={arm: sum(mask) for arm, mask in exact.items()},
            unseen_in_expanded=subset([i for i, known in enumerate(exact['expanded']) if not known]))
    robust = {}
    for arm in ARMS:
        main, short = (hits(data[arm][f]) for f in FIELDS)
        robust[arm] = [a and b for a, b in zip(main, short, strict=True)]
    both = {arm: sum(v) for arm, v in robust.items()}
    both.update(names.compare(robust['baseline'], robust['expanded']))
    return dict(projects=len(test), variants=variants, neural_by_activity=by_activity, neural_both=both)


def export(test, data):
    path = LOCAL / 'Circular-008D-comparison.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['ID', 'Project', 'Activity', 'Wording', 'Query', 'Method', 'Baseline rank',
                      'Expanded rank', 'Baseline top five', 'Expanded top five', 'Source'])
        for i, r in enumerate(test):
            for field in FIELDS:
                for method in base.METHODS:
                    orders = [data[arm][field][i][method][:5] for arm in ARMS]
                    out.writerow([r['id'], r['project'], r['activity'], field, r[field], method,
                                  *(rank.rank(order, [r['activity']]) or 'miss' for order in orders),
                                  *(' | '.join(order) for order in orders), r['url']])
    return sha(path)


def diagnostics(test, data, fits, earlier, paired):
    """Exploratory checks after the primary comparison, with no further training."""
    bank, routes, _, encoder = fits['expanded']
    frozen = bank, routes, fits['baseline'][2], encoder
    result, predictions = {}, {}

    def target_slots(group):
        return sum(a in ACTIVITIES for r in group for a in r['neural'][:5])

    def concentration(group):
        # Each of the eight targets occurs three times. Permuting those labels
        # uniformly gives this exact expected number of top-five hits.
        count = target_slots(group)
        return dict(target_slots=count, total_slots=5 * len(group),
                    expected_hits_shuffled=count / len(ACTIVITIES))

    for field in FIELDS:
        unchanged = predict(test, field, frozen)
        predictions[field] = {r['id']: r['neural'] for r in unchanged}
        result[field] = dict(
            frozen_weights=rank.score(unchanged, 'neural'),
            refit_effect=rank.paired(unchanged, data['expanded'][field], 'neural'),
            concentration={arm: concentration(data[arm][field]) for arm in ARMS})
    # Older studies use different family definitions. Exclude the earlier fibre
    # family as a whole to keep this diagnostic separate from wood and paper.
    result['prior_non_fibre'] = {}
    for key, cohort in [('008', earlier), ('008b', paired)]:
        rows = [r for r in cohort if r['family'] != 'fibre']
        before, after = (predict(rows, 'material', fits[a]) for a in ARMS)
        predictions[key] = {a: {r['id']: r['neural'] for r in g}
                            for a, g in zip(ARMS, (before, after), strict=True)}
        result['prior_non_fibre'][key] = dict(
            projects=len(rows), baseline=rank.score(before, 'neural'), expanded=rank.score(after, 'neural'),
            paired=rank.paired(before, after, 'neural'),
            target_slots={a: target_slots(g) for a, g in zip(ARMS, (before, after), strict=True)})
    return result, predictions


def run():
    verify()
    prior, earlier, paired, properties = history()
    rows = ref.read_json(REPORT / 'cases.json')
    screen(rows, prior)
    train, test = split(rows)
    original, replay = baseline(earlier, paired, properties)
    fits = {'baseline': original, 'expanded': expand(train, original)}
    banks = {arm: fit[0] for arm, fit in fits.items()}
    data = {arm: {f: predict(test, f, fit) for f in FIELDS} for arm, fit in fits.items()}
    result = summarize(test, data, banks)
    result.update(lock=LOCK, prior_records=len(prior), training={
        arm: dict(questions=len(bank['training_keys']), activities=len(bank['labels']),
                  groups=fitted['groups'], trainable=fitted['trainable'], candidate_pairs=fitted['candidate_pairs'])
        for arm, (bank, _, fitted, _) in fits.items()})
    earlier_data = {'baseline': replay, 'expanded': base.evaluate(
        [{k: r[k] for k in ('id', 'component', 'family', 'material', 'activities')} for r in replay],
        *fits['expanded'])}
    result['replay_008c'] = {k: {arm: base.scores([r for r in group if (r['family'] == 'wood') == wood])
                                 for arm, group in earlier_data.items()}
                             for k, wood in [('wood', True), ('paper_and_textile', False)]}
    result['exploratory'], checks = diagnostics(test, data, fits, earlier, paired)
    LOCAL.mkdir(parents=True, exist_ok=True)
    result['comparison_sha256'] = export(test, data)
    ref.write_json(LOCAL / 'predictions.json', dict(test=data, replay=earlier_data, checks=checks))
    bank, _, fitted, _ = fits['expanded']
    torch.save(dict(bank=bank, fitted=fitted, lock=LOCK, encoder=ref.checkpoint_fingerprints(ref.ENCODER)),
               LOCAL / 'ranker.pt')
    ref.write_json(REPORT / 'results.json', result)
    return result


if __name__ == '__main__':
    run()
