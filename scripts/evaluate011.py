"""Compare MiniLM title retrieval with material checks on the saved bookend request."""
import csv
import json

import torch

from scripts import transfer006 as ref
from scripts.fit011 import assess

REPORT = ref.ROOT / 'experiments/011_material_fit'
LOCAL = ref.ROOT / 'data/011'
TIERS = ('fit', 'check', 'measure', 'reject')


def title_scores(query, lots):
    expected = ref.read_json(ref.ROOT / 'experiments/005_quality/results.json')['encoder']
    if ref.checkpoint_fingerprints(ref.ENCODER) != expected:
        raise ValueError('Unexpected MiniLM checkpoint')
    names = [query] + [lot['title'] for lot in lots]
    vectors = ref.embed(names, *ref.load_encoder(ref.ENCODER))
    return {lot['id']: torch.cosine_similarity(vectors[query], vectors[lot['title']], dim=0).item()
            for lot in lots}


def compare(need, lots, scores):
    if len(lots) != len({lot['id'] for lot in lots}):
        raise ValueError('Duplicate lot ID')
    ordered = sorted(lots, key=lambda lot: (-scores[lot['id']], lot['id']))
    rows = []
    for rank, lot in enumerate(ordered, 1):
        result = assess(need, lot)
        tier = 'measure' if result.get('needs_measurements') else result['status']
        rows.append(dict(id=lot['id'], title=lot['title'], title_rank=rank,
                         cosine=round(scores[lot['id']], 5), tier=tier, **result))
    rows.sort(key=lambda row: TIERS.index(row['tier']))  # Stable within each tier.
    for rank, row in enumerate(rows, 1):
        row['screened_rank'] = rank if row['tier'] != 'reject' else None

    def counts(subset):
        return {tier: sum(row['tier'] == tier for row in subset) for tier in TIERS}

    return dict(total=len(rows), overall=counts(rows),
                first_five_titles=counts([r for r in rows if r['title_rank'] <= 5]),
                first_five_screened=counts([r for r in rows if r['screened_rank']][:5]),
                rows=rows)


def export(report, lots, path):
    index = {lot['id']: lot for lot in lots}
    with path.open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['ID', 'Listing', 'Title rank', 'Screened rank', 'Decision',
                         'Pieces (count × L × W × T in mm)', 'Maximum blanks if usable',
                         'Confirmed blanks', 'Reason', 'Questions', 'Notes', 'Source'])
        for row in report['rows']:
            lot = index[row['id']]
            sizes = ' | '.join(' × '.join(map(str, [g['count'], *(g['size_mm'] or ['unknown'])]))
                               for g in lot['pieces'] or [])
            writer.writerow([row['id'], row['title'], row['title_rank'], row['screened_rank'],
                             row['tier'], sizes or 'unknown', row['possible'], row['confirmed'],
                             ' '.join(row['reasons']), ' '.join(row['questions']),
                             lot.get('note', ''), lot['source']])


def main():
    need = ref.read_json(REPORT / 'request.json')
    lots = ref.read_json(REPORT / 'lots.json')
    scores = title_scores(need['query'], lots)
    report = compare(need, lots, scores)
    # Exploratory sensitivity after the primary run. Preserve the original ranks.
    alternate = compare(dict(need, resaw=True), lots, scores)
    report['allow_resaw'] = {k: alternate[k] for k in ('overall', 'first_five_titles')}
    primary_rejects = {r['id'] for r in report['rows'] if r['status'] == 'reject'}
    report['allow_resaw']['reopened'] = sorted(r['id'] for r in alternate['rows']
                                               if r['id'] in primary_rejects and r['status'] != 'reject')
    LOCAL.mkdir(parents=True, exist_ok=True)
    export(report, lots, LOCAL / 'Circular-011-comparison.csv')
    ref.write_json(REPORT / 'results.json', report)
    print(json.dumps({k: v for k, v in report.items() if k != 'rows'}, indent=2))
    for row in sorted(report['rows'], key=lambda r: r['title_rank']):
        print(row['title_rank'], row['id'], row['title'], row['possible'], row['tier'])


if __name__ == '__main__':
    main()
