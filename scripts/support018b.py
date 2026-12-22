"""Post-scoring diagnostic only. Requires 018A and 018B local predictions."""
import json
from collections import defaultdict
from pathlib import Path


def breakdown(text, corrected):
    groups = defaultdict(set)
    for row in text:
        for use in row['activities']:
            groups[use].add((row['component'], row['fold']))
    counts = {key: dict(questions=0, text=0, corrected=0, gains=0, losses=0)
              for key in ('0', '1-2', '3-9', '10+')}
    for a, b in zip(text, corrected, strict=True):
        if any(a[k] != b[k] for k in ('id', 'fold', 'activities', 'component')):
            raise ValueError('Misaligned questions')
        support = max(sum(fold != a['fold'] for _, fold in groups[use])
                      for use in a['activities'])
        key = '0' if not support else '1-2' if support < 3 else '3-9' if support < 10 else '10+'
        stats = counts[key]
        stats['questions'] += 1
        for field, row in [('text', a), ('corrected', b)]:
            if bool(support) != (row['position'] is not None):
                raise ValueError('Activity availability changed')
            stats[field] += int(row['position'] is not None and row['position'] <= 5)
        if support:
            stats['gains'] += int(b['position'] <= 5 < a['position'])
            stats['losses'] += int(a['position'] <= 5 < b['position'])
    return counts


if __name__ == '__main__':
    data = Path(__file__).resolve().parents[1] / 'data'
    baseline = json.loads((data / '018a/predictions.json').read_text())['grouped_cv']['733']
    results = json.loads((data / '018b/predictions.json').read_text())['grouped_cv']
    print(json.dumps(breakdown(baseline, results['four_neural']), indent=2))
