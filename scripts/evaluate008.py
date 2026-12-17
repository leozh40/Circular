"""Offline study of a shared neural activity ranker on fresh projects."""
from collections import Counter
import csv
import json

import torch

from scripts import compatibility007 as graph, prepare007c as prep
from scripts import ranker008 as model, ranking007d as ranking
from scripts import retrain007d as previous, transfer006 as ref
from scripts.guards006 import overlap_flags
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/008_neural_ranking'
LOCAL = ROOT / 'data/008'
LOCK = '9e3f45080bfb10c37e9e59d87d8d75fdf70a43dcc8af4aa374867cd17c763d86'
METHODS = (*ranking.ALL, *model.MODELS)
FAMILIES = ('food', 'fibre', 'minerals', 'polymers')


def verify():
    previous.verify()
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Study lock changed')
    for name, checksum in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / name) != checksum:
            raise ValueError('Changed input ' + name)


def screen(cases, prior, keys):
    history, protected = list(prior), set(keys)
    for row in cases:
        if not row['url'].startswith('https://') or not all(v.strip() for v in row.values()):
            raise ValueError('Incomplete evidence')
        query = dict(row, location='')
        if prep.identifiers(row) & protected or overlap_flags([query], history):
            raise ValueError('Possible overlap ' + row['id'])
        protected.update(prep.identifiers(row))
        history.append(query)


def cases():
    rows = ref.read_json(REPORT / 'cases.json')
    if (len({r['id'] for r in rows}) != 20 or
            Counter(r['family'] for r in rows) != {k: 5 for k in FAMILIES}):
        raise ValueError('Unexpected case membership')
    keys, _ = prep.prior_test()
    # load_review verifies the local annotation and MAESTRI hashes before use.
    for r in prep.load_review():
        keys.update(r['keys'])
    prior = prep.source.previous()
    for name in ('annotations', 'maestri'):
        prior.extend(json.loads(line) for line in (prep.PARENT / (name + '.jsonl')).read_text().splitlines())
    screen(rows, prior, keys)
    return rows


def training(old, train):
    queries = dict(old)
    blocks = {p: ('006D:pallet cycle' if p.startswith('006D:pallet cycle ') else p) for p, _ in old}
    for r in train:
        project = '007C:' + r['project']
        key = (project, r['material'])
        if key in queries or blocks.setdefault(project, r['component']) != r['component']:
            raise ValueError('Duplicate question or inconsistent grouping')
        queries[key] = set(r['activities'])
    return queries, [blocks[p] for p, name in sorted(queries)]


def evaluate(rows, bank, routes, fitted, encoder):
    names = [r['material'] for r in rows]
    vectors = ref.embed(names, *encoder)
    x = torch.stack([vectors[name] for name in names])
    orders = model.predict(names, x, bank, fitted)
    out = []
    for i, row in enumerate(rows):
        answers = ranking.predict(names[i], x[i], bank, routes)
        out.append({**row, **answers, **{k: v[i] for k, v in orders.items()}})
    return out


def scores(predictions, methods=METHODS):
    return {m: ranking.score(predictions, m) for m in methods}


def summarize(rows, probes, replay, fitted, old_labels, labels):
    def subset(group):
        return dict(questions=len(group), covered=sum(r['activities'][0] in labels for r in group),
                    hits_at_5={m: v['hits_at_5'] for m, v in scores(group).items()})

    covered = [r for r in rows if r['activities'][0] in labels]
    common = [r for r in covered if r['activities'][0] in old_labels]
    return dict(lock_sha256=LOCK, training={k: fitted[k] for k in ('groups', 'trainable', 'candidate_pairs')},
                questions=len(rows), full=scores(rows), covered=subset(covered), common_006d=subset(common),
                families={k: subset([r for r in rows if r['family'] == k]) for k in FAMILIES},
                vs_neural={m: ranking.paired(rows, rows, m, 'neural') for m in METHODS if m != 'neural'},
                probes=scores(probes), wording={m: ranking.paired(rows, probes, m) for m in METHODS},
                seeds=scores(rows, [f'{k}_{s}' for k in model.MODELS for s in model.SEEDS]),
                replay_007d=scores(replay))


def export(rows, probes, sources):
    path = LOCAL / 'Circular-008-comparison.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['ID', 'Family', 'Project', 'Material', 'Documented activity', 'Method',
                      'Rank', 'Top five', 'Alternate wording', 'Alternate rank', 'Alternate top five', 'Source'])
        for a, b, source in zip(rows, probes, sources, strict=True):
            for method in METHODS:
                out.writerow([a['id'], a['family'], source['project'], a['material'], a['activities'][0],
                              method, ranking.rank(a[method], a['activities']) or 'miss', ' | '.join(a[method]),
                              b['material'], ranking.rank(b[method], b['activities']) or 'miss',
                              ' | '.join(b[method]), source['url']])
    return sha(path)


def run():
    verify()
    sources = cases()
    train, replay, _ = previous.prepared()
    baselines, _ = graph.inputs()
    old, routes = baselines['006d']
    if old != prep.reference():
        raise ValueError('Changed historical bank')
    queries, groups = training(old, train)
    encoder = ref.load_encoder(ref.ENCODER)
    bank = ref.fit(queries, *encoder)
    labels = bank['labels']
    if len(queries) != 208 or len(labels) != 110 or sorted(queries) != bank['training_keys']:
        raise ValueError('Changed retrieval bank')
    vectors = ref.embed(labels, *encoder)
    fitted = model.fit(bank, torch.stack([vectors[a] for a in labels]), groups)

    def fresh(field):
        rows = [dict(id=r['id'], family=r['family'], component=r['id'], material=r[field],
                     activities=[r['activity']]) for r in sources]
        return evaluate(rows, bank, routes, fitted, encoder)

    original, probes = fresh('material'), fresh('probe')
    earlier = evaluate([dict(r, id='q' + str(r['groups'][0])) for r in replay], bank, routes, fitted, encoder)
    baseline = ref.read_json(previous.REPORT / 'results.json')['full']['expanded']
    if scores(earlier, ranking.ALL) != baseline:
        raise ValueError('007D baseline failed to reproduce')
    result = summarize(original, probes, earlier, fitted, set().union(*old.values()), labels)
    LOCAL.mkdir(parents=True, exist_ok=True)
    result['comparison_sha256'] = export(original, probes, sources)
    ref.write_json(LOCAL / 'predictions.json', dict(original=original, probes=probes, replay=earlier))
    torch.save(dict(bank=bank, fitted=fitted, lock=LOCK, encoder=ref.checkpoint_fingerprints(ref.ENCODER)),
               LOCAL / 'ranker.pt')
    ref.write_json(REPORT / 'results.json', result)
    return result


if __name__ == '__main__':
    run()
