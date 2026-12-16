"""Audit the pinned historical exchanges before fitting any recipient model."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from scripts.labels005 import LABELS, recipient
from scripts.materials005 import material
from scripts.recipient004 import normalize, write_json

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/external/isdata/byproduct_candidates.csv'
PRIVATE = ROOT / 'data/005'
REPORT = ROOT / 'experiments/005_quality'
SOURCE_HASH = 'c6dda00bbf099037d247004607b04de2774d6038a9e34a3010003ee27bfb2e0f'


def classify(row):
    label, status, why = recipient(row)
    name, family, decision = material(row)
    original = normalize(row['Transaction_word_vector_term']) or normalize(row['Transaction'])
    location = row['location'].strip()
    if not (name and original and location):
        raise ValueError(f"Incomplete observation at row {row['source_row']}")
    return {
        'source': row, 'park': re.sub(r'^Kwinana\d{4}$', 'Kwinana', location),
        'old_material': original, 'old_label': normalize(row['Accepter_word_vector_term']),
        'material': name, 'family': family, 'material_reason': decision,
        'label': label, 'status': status, 'reason': why,
    }


def group(rows, old=False):
    """Collapse training assignments only. Separate exchanges can share a target."""
    result = defaultdict(set)
    prefix = 'old_' if old else ''
    for row in rows:
        label = row[prefix + 'label']
        if label:
            result[row['park'], row[prefix + 'material']].add(label)
    return dict(result)


def outside(queries, park):
    return set().union(*(targets for (p, _), targets in queries.items() if p != park))


def coverage_audit(rows):
    """Follow the original questions, excluding any new answers in their own park."""
    original, cleaned = group(rows, old=True), group(rows)
    retained = group([r for r in rows if r['old_label']])
    counts = Counter()
    details = []
    for (park, material_name), labels in sorted(original.items()):
        mapped = {LABELS[label][0] for label in labels} - {None}
        before = bool(labels & outside(original, park))
        if not mapped:
            fate = 'no_retained_activity'
        elif mapped & outside(retained, park):
            fate = 'covered_by_reviewed_terms'
        elif mapped & outside(cleaned, park):
            fate = 'covered_only_by_recovery'
        else:
            fate = 'still_absent'
        key = 'previously_covered' if before else 'previously_uncovered'
        counts[key, fate] += 1
        details.append({'park': park, 'material': material_name, 'before': key, 'after': fate,
                        'covered_activities': sorted(mapped & outside(cleaned, park))})
    return {k: {fate: count for (key, fate), count in sorted(counts.items()) if k == key}
            for k in ('previously_uncovered', 'previously_covered')}, details


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rule_hashes():
    return {name: digest(ROOT / 'scripts' / (name + '.py'))
            for name in ('labels005', 'materials005', 'quality005')}


def audit():
    if digest(SOURCE) != SOURCE_HASH:
        raise ValueError("Run scripts.prepare004 on the pinned archive first")
    with SOURCE.open(encoding='utf-8', newline='') as handle:
        rows = [classify(row) for row in csv.DictReader(handle)]
    if {r['old_label'] for r in rows if r['old_label']} != set(LABELS):
        raise ValueError("Unexpected recipient vocabulary")
    old, clean = group(rows, True), group(rows)
    coverage, details = coverage_audit(rows)
    raw_keys = Counter(tuple(normalize(r['source'][field]) for field in
                            ('location', 'Supplier', 'Accepter', 'Transaction')) for r in rows)
    eligible = sum(bool(r['label']) for r in rows)
    assignments = sum(map(len, clean.values()))
    summary = {
        'input_sha256': SOURCE_HASH,
        'rules_sha256': rule_hashes(),
        'candidate_rows': len(rows),
        'repeated_source_keys': len(rows) - len(raw_keys),
        'original_labels_by_decision': dict(Counter(v[1] for v in LABELS.values())),
        'nonblank_rows': dict(Counter(r['status'] for r in rows if r['old_label'])),
        'blank_rows': dict(Counter(r['status'] for r in rows if not r['old_label'])),
        'reasons': dict(Counter(r['reason'] for r in rows)),
        'material_rules': dict(Counter(r['material_reason'] for r in rows)),
        'families_by_source_row': dict(Counter(r['family'] for r in rows)),
        'all_candidate_material_names_before': len({r['old_material'] for r in rows}),
        'all_candidate_material_names_after': len({r['material'] for r in rows}),
        'eligible_rows': eligible, 'collapsed_training_assignments': eligible - assignments,
        'unique_training_assignments': assignments, 'activities': len(set().union(*clean.values())),
        'original_questions': len(old), 'clean_questions': len(clean),
        'original_coverage_transition': coverage,
        'newly_covered_activity_counts': dict(sorted(Counter(
            a for entry in details if entry['before'] == 'previously_uncovered'
            for a in entry['covered_activities']
        ).items())),
    }
    PRIVATE.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    write_json(PRIVATE / 'review.json', rows)
    write_json(PRIVATE / 'unresolved.json', [r for r in rows if not r['label']])
    write_json(PRIVATE / 'coverage.json', details)
    write_json(REPORT / 'audit.json', summary)
    return rows, summary


if __name__ == '__main__':
    print(json.dumps(audit()[1], indent=2))
