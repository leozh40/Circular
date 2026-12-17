"""Run the locked 007D fits and evaluate original wording, probes and prior cohorts."""
import csv
import json

import torch

from scripts import compatibility007 as graph, prepare007c as prep, ranking007d as ranking
from scripts import transfer006 as ref
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/007d_retraining'
LOCAL = ROOT / 'data/007d'
LOCK = 'd4a52e62bfab3e50fa4a180bfa0c26594cc74d9b85eb2830bc21638021b9c444'


def verify():
    if sha(REPORT / 'lock.json') != LOCK:
        raise ValueError('Study lock changed')
    for name, expected in ref.read_json(REPORT / 'lock.json').items():
        if sha(ROOT / name) != expected:
            raise ValueError('Unexpected input ' + name)


def prepared():
    previous = ref.read_json(prep.REPORT / 'results.json')
    for name, expected in previous['inputs'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('Changed 007C input ' + name)

    def read(name):
        path = prep.LOCAL / (name + '.jsonl')
        if sha(path) != previous['output_sha256'][name]:
            raise ValueError('Run the pinned 007C preparation again')
        return [json.loads(line) for line in path.read_text().splitlines()]

    train, test, views = read('train'), read('test'), read('train_wordings')
    ranking.validate(train, test, views)
    return train, test, views


def probes(test, blocked):
    with (REPORT / 'probes.csv').open(newline='') as f:
        variants = list(csv.DictReader(f))
    mapping, result = {}, []
    for r, alt in zip(test, variants, strict=True):
        name, text = r['material'], alt['text']
        if (not text.strip() or int(alt['first_group']) != r['groups'][0]
                or text in blocked or text == name or mapping.setdefault(name, text) != text):
            raise ValueError('Invalid wording probe')
        result.append(dict(r, material=text))
    return result


def evaluate(rows, fits, tokenizer, encoder):
    vectors = ref.embed((r['material'] for r in rows), tokenizer, encoder)
    predictions = {}
    for key, (model, routes) in fits.items():
        predictions[key] = []
        for r in rows:
            text = r['material']
            answers = ranking.predict(text, vectors[text], model, routes)
            predictions[key].append(dict(id=r['id'], material=text, component=r['component'],
                                         activities=r['activities'], **answers))
    return predictions


def summaries(predictions, methods=ranking.ALL):
    return {k: {m: ranking.score(rows, m) for m in methods} for k, rows in predictions.items()}


def replays(cohorts, fits, tokenizer, encoder):
    prior = ref.read_json(graph.REPORT / 'results.json')
    result, details = {}, {}
    for cohort, cases in cohorts.items():
        queries = [dict(id=r['id'], component=r['project'], material=ref.canonical(r['material']),
                        activities=[ref.normalize(r['activity'])]) for r in cases]
        predictions = evaluate(queries, fits, tokenizer, encoder)
        scores = summaries(predictions, ranking.METHODS)
        for model in ('006', '006d'):
            for key, method in zip(('cosine', 'ridge'), graph.METHODS, strict=True):
                old = prior[cohort][model][method]
                if scores[model][key] != old['before'] or scores[model][key + '_graph'] != old['after']:
                    raise ValueError(f'Replay mismatch: {cohort} {model} {method}')
        result[cohort] = {k: {m: s['hits_at_5'] for m, s in summary.items()}
                          for k, summary in scores.items()}
        details[cohort] = predictions
    return result, details


def compare(original, wording):
    pairs = [('006d', 'expanded'), ('expanded', 'augmented'), ('006d', 'augmented')]
    return {
        'training': {a + '_to_' + b: {m: ranking.paired(original[a], original[b], m)
                                      for m in ranking.METHODS} for a, b in pairs},
        'graph_effect': {k: {m: ranking.paired(rows, rows, m, m + '_graph')
                             for m in ('cosine', 'ridge')} for k, rows in original.items()},
        'wording_effect': {k: {m: ranking.paired(rows, wording[k], m)
                               for m in ranking.METHODS} for k, rows in original.items()},
    }


def save_csv(predictions, wording):
    path = LOCAL / 'Circular-007D-comparison.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['Question', 'Input', 'Wording probe', 'Recorded activities', 'Fit',
                      'Method', 'Original rank', 'Probe rank', 'Original top five', 'Probe top five',
                      'Source'])
        for i, r in enumerate(predictions['006d']):
            for model in predictions:
                a, b = predictions[model][i], wording[model][i]
                for m in ranking.METHODS:
                    x, y = a[m], b[m]
                    out.writerow([r['id'], a['material'], b['material'], ' | '.join(a['activities']),
                                  model, m, ranking.rank(x, a['activities']) or 'miss',
                                  ranking.rank(y, b['activities']) or 'miss', ' | '.join(x), ' | '.join(y),
                                  'Circular 007C. Includes adapted MAESTRI data from Evans, Benedetti '
                                  'and Holgado Granados (2017) https://doi.org/10.17863/CAM.12608 '
                                  'https://creativecommons.org/licenses/by-sa/4.0/'])
    return sha(path)


def run():
    verify()
    train, test, views = prepared()
    baseline, cohorts = graph.inputs()
    old, routes = baseline['006d']
    if old != prep.reference():
        raise ValueError('Mismatch with 007C historical fit')
    tokenizer, encoder = ref.load_encoder(ref.ENCODER)
    fits = {k: (ref.fit(queries, tokenizer, encoder), g) for k, (queries, g) in baseline.items()}
    plain, augmented = ranking.extended_fit(old, train, views, tokenizer, encoder)
    fits.update(expanded=(plain, routes), augmented=(augmented, routes))
    test = [dict(r, id='q' + str(r['groups'][0])) for r in test]
    banned = {name for _, name in augmented['training_keys']} | {q['material'] for q in test}
    variants = probes(test, banned)
    original = evaluate(test, fits, tokenizer, encoder)
    wording = evaluate(variants, fits, tokenizer, encoder)
    available = {k: {q['id'] for q in test if set(q['activities']).intersection(model['labels'])}
                 for k, (model, _) in fits.items()}
    common = available['006d']
    added = available['expanded'] - common
    if len(common) != 12 or len(added) != 4 or available['expanded'] != available['augmented']:
        raise ValueError('Unexpected label coverage')
    subsets = {name: {k: [r for r in v if r['id'] in ids] for k, v in original.items()}
               for name, ids in [('common', common), ('new_labels', added)]}
    replay, replay_details = replays(cohorts, fits, tokenizer, encoder)
    LOCAL.mkdir(parents=True, exist_ok=True)
    for key in ('expanded', 'augmented'):
        torch.save(dict(model=fits[key][0], lock=LOCK, ridge_alpha=ref.RIDGE_ALPHA,
                        encoder=ref.checkpoint_fingerprints(ref.ENCODER)), LOCAL / (key + '.pt'))
    ref.write_json(LOCAL / 'predictions.json', dict(original=original, probes=wording, replay=replay_details))
    result = dict(lock_sha256=LOCK, questions=len(test), components=len({r['component'] for r in test}),
                  coverage={k: len(ids) for k, ids in available.items()},
                  full=summaries(original), common=summaries(subsets['common'], ranking.METHODS),
                  new_labels=summaries(subsets['new_labels'], ranking.METHODS),
                  probes=summaries(wording, ranking.METHODS), replay_hits_at_5=replay,
                  **compare(original, wording), comparison_sha256=save_csv(original, wording))
    ref.write_json(REPORT / 'results.json', result)


if __name__ == '__main__':
    run()
