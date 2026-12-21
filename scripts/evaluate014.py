"""Evaluate neural reranking on historical questions and nested group splits."""
from scripts import retrieve014 as retrieval, rerank014 as second, ranking007d as rank
from scripts.retrieve014 import LOCAL, REPORT, FOLDS, ref, sha

LISTS = 'c94b7211bfdca31d3f728041d548a13cc519f12493891d15278395fbbceb59c7'


def practice(records, lists, outer=None):
    """Select lists for fitting the second stage, never from the evaluation fold."""
    training, answers = [], []
    for row in records:
        if row['fold'] == outer:
            continue
        excluded = [row['fold']] if outer is None else sorted([outer, row['fold']])
        key = '-'.join(map(str, excluded))
        training.append(lists[key][str(row['id'])])
        answers.append(row['activities'])
    return training, answers


def score_lists(rows, test, predictions):
    output = []
    for i, (row, item) in enumerate(zip(rows, test, strict=True)):
        candidates = item['candidates']
        if any(set(orders[i]) != set(candidates) for orders in predictions.values()):
            raise ValueError('Reranking changed candidate membership')
        order = predictions['neural'][i]
        result = {k: v[i][:5] for k, v in predictions.items()}
        output.append(dict(row, **result, candidates=candidates, reranked=order))
    return output


def evaluate(records, questions, lists):
    training, answers = practice(records, lists)
    pred, used = second.predict(training, answers, lists['development'])
    dev = score_lists(questions, lists['development'], pred)
    counts = dict(development=used, outer_folds=[])
    cv = []
    for outer in FOLDS:
        training, answers = practice(records, lists, outer)
        _, held = retrieval.split(records, (outer,))
        test = [lists[str(outer)][str(row['id'])] for row in held]
        pred, used = second.predict(training, answers, test)
        counts['outer_folds'].append(dict(fold=outer, eligible=used, training=len(training),
                                          evaluation=len(held)))
        cv.extend(score_lists(held, test, pred))
    cv.sort(key=lambda r: r['id'])
    if [row['id'] for row in cv] != list(range(len(records))):
        raise ValueError('Incomplete outer evaluation')
    return dev, cv, counts


def misses(rows, baseline):
    """Diagnose where each top-five miss arose, retaining all questions."""
    counts = dict(absent=0, below_ten=0, within_ten=0)
    for row, original in zip(rows, baseline, strict=True):
        if row['id'] != original['id'] or row['candidates'][:5] != original['neural']:
            raise ValueError('Mismatched first-stage results')
        pos = original['position']
        retrieved = set(row['candidates']) & set(row['activities'])
        if bool(retrieved) != (pos is not None and pos <= 10):
            raise ValueError('Retrieval coverage changed')
        if pos is None:
            counts['absent'] += 1
        elif pos > 10:
            counts['below_ten'] += 1
        elif pos > 5:
            counts['within_ten'] += 1
    return counts


def summarize(rows, controls):
    def hit(r):
        return bool(rank.rank(r['neural'], r['activities']))

    losses = [new for old, expanded, new in zip(controls['509'], controls['612'], rows, strict=True)
              if hit(old) and not hit(expanded)]
    return dict(n=len(rows), groups=len({r['component'] for r in rows}),
                retrieved=sum(bool(set(r['candidates']) & set(r['activities'])) for r in rows),
                first_stage_misses=misses(rows, controls['612']),
                reranked=rank.score(rows, 'neural'),
                seeds={str(s): rank.score(rows, f'neural_{s}') for s in second.SEEDS},
                comparisons={arm: dict(baseline=rank.score(controls[arm], 'neural'),
                                       paired=rank.paired(controls[arm], rows, 'neural'))
                             for arm in ('509', '612')},
                previous_losses=len(losses), recovered_previous_losses=sum(map(hit, losses)))


def run():
    records, questions, saved = retrieval.inputs()
    path = LOCAL / 'lists.json'
    if sha(path) != LISTS:
        raise ValueError('Unexpected retrieval lists. Run python3.14 -m scripts.retrieve014')
    dev, cv, counts = evaluate(records, questions, ref.read_json(path))
    summary = dict(plan=retrieval.PLAN, lists=LISTS, training_lists=counts,
                   development=summarize(dev, saved['development']),
                   grouped_cv=summarize(cv, saved['grouped_cv']))
    for name, part in [('earlier', slice(None, 509)), ('added', slice(509, None))]:
        summary[name] = summarize(cv[part], {k: v[part] for k, v in saved['grouped_cv'].items()})
    summary['family'] = {family: {key: rank.score([r for r in rows if r['family'] == family], 'neural')
                                  for key, rows in [('509', saved['development']['509']),
                                                    ('612', saved['development']['612']),
                                                    ('reranked', dev)]}
                         for family in sorted({r['family'] for r in dev})}
    path = LOCAL / 'predictions.json'
    ref.write_json(path, dict(development=dev, grouped_cv=cv))
    summary['predictions_sha256'] = sha(path)
    ref.write_json(REPORT / 'results.json', summary)
    for key in ('development', 'grouped_cv', 'earlier', 'added'):
        r = summary[key]
        print(key, r['reranked'], r['comparisons']['612']['paired'])


if __name__ == '__main__':
    run()
