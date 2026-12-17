"""009A offline review. Preview uses checked-in metadata. Full export requires the local archive."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'experiments/009a_expansion'
LOCAL = ROOT / 'data/009a'
MIXED = ROOT / 'experiments/008e_mixed_materials/cases.json'
MIXED_HASH = '4250daeb4bde25e7e50465f43f6304f8debc3391bc475f72191f02811f7cdf18'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def mixed_cases(path):
    if sha256(path.read_bytes()).hexdigest() != MIXED_HASH:
        raise ValueError('Expected the 48 original 008E cases')
    return read(path)


def preview_history(mixed):
    files = ('006_transfer/eu_food', '006_transfer/eu_industry',
             '006_transfer/jp_food', '006_transfer/jp_industry',
             '006d_retrain/additions', '006d_retrain/fresh', '007_compatibility/new',
             '008_neural_ranking/cases', '008b_material_names/cases',
             '008c_material_properties/cases', '008d_wood_training/cases')
    history = [r for name in files for r in read(ROOT / 'experiments' / (name + '.json'))]
    history.extend(mixed)
    for batch in ('americas', 'asia', 'britain', 'europe', 'south'):
        path = ROOT / 'experiments/007b_collection' / (batch + '.csv')
        with path.open(encoding='utf-8-sig', newline='') as f:
            history.extend(csv.DictReader(f))
    if len(history) != 381:
        raise ValueError('Changed public case history')
    return history


def archive(mixed, baseline):
    from scripts import evaluate008d as wood
    wood.verify()
    wood.base.graph.check_inputs()
    prior, earlier, paired, properties = wood.history()
    cases = read(wood.REPORT / 'cases.json')
    train, test = wood.split(cases)
    history = [*prior, *cases, *mixed]
    if len(history) != 1220:
        raise ValueError('Missing local history')
    original, groups = wood.training(train)
    counts = Counter(a for labels in original.values() for a in labels)
    if len(original) != 232 or counts != baseline:
        raise ValueError('Historical bank changed')
    _, _, japan, _ = wood.ref.locked_cases()
    fresh = read(ROOT / 'experiments/006d_retrain/fresh.json')
    new = read(ROOT / 'experiments/007_compatibility/new.json')
    _, held, _ = wood.base.previous.prepared()
    cohorts = {'006': japan, '006D': [r for r in fresh if r['id'] != 't06'],
               '007': new, '007C': held, '008': earlier, '008B': paired,
               '008C': properties, '008D': test, '008E': mixed}
    sizes = {name: len(rows) for name, rows in cohorts.items()}
    if list(sizes.values()) != [16, 5, 9, 26, 20, 16, 16, 24, 48]:
        raise ValueError('Held-out membership changed')
    ids = {r['id'] for r in history}
    if any(not set(r['records']) <= ids for r in held):
        raise ValueError('Missing held-out 007C evidence')
    bank = [dict(project=p, material=m, component=c, activities=sorted(original[p, m]))
            for (p, m), c in zip(sorted(original), groups, strict=True)]
    return history, bank, sizes


def extra_checks(rows, history):
    from scripts.guards006 import overlap_flags
    # Check every named party, including aliases, against older documents and free text.
    probes = []
    for row in rows:
        probes.append(dict(row, location=''))
        probes.extend(dict(row, recipient=name.strip(), location='')
                      for name in row['linked'].split(';') if name.strip())
    return overlap_flags(probes, history)


def run_screen(text, history, baseline, flags):
    payload = dict(input=text, history=history, baseline=baseline, flags=flags)
    output = subprocess.run(['node', str(ROOT / 'scripts/screen009a.cjs')],
                            input=json.dumps(payload).encode(), stdout=subprocess.PIPE, check=True)
    return json.loads(output.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mixed', type=Path, default=MIXED)
    parser.add_argument('--full', action='store_true', help='Require all pinned data and export locally')
    parser.add_argument('--batch', type=Path, default=REPORT / 'evidence.tsv',
                        help='Cumulative reviewed TSV, including earlier batches')
    args = parser.parse_args()
    mixed = mixed_cases(args.mixed)
    text = args.batch.read_text(encoding='utf-8')
    preview = read(REPORT / 'preview.json')
    baseline = {r['activity']: r['before'] for r in preview['coverage'] if r['before']}
    result = run_screen(text, preview_history(mixed), baseline, [])
    if args.batch == REPORT / 'evidence.tsv' and result['report'] != preview:
        raise ValueError('Preview mismatch')
    if not args.full:
        print(json.dumps(dict(provisional=True, accepted=0, **result['report']), indent=2))
        return

    history, bank, held = archive(mixed, baseline)
    flags = extra_checks(result['review'], history)
    full = run_screen(text, history, baseline, flags)
    approved = {r['id'] for r in result['review'] if r['status'] in ('eligibleLinks', 'duplicates')}
    if any(not set(r['records']) <= approved for r in full['candidates']):
        raise ValueError('Archive must not re-admit a preview hold')
    additions = [dict(r, component='009A:' + r['component'], project='009A:' + r['project'])
                 for r in full['candidates']]
    combined = bank + additions
    if len({(q['project'], q['material']) for q in combined}) != len(combined):
        raise ValueError('Duplicate training example')
    report = dict(full['report'], provisional=False, accepted=len(additions),
                  total=len(combined), held_out=held, batch_sha256=sha256(text.encode()).hexdigest())
    LOCAL.mkdir(exist_ok=True, parents=True)
    # Rebuild from the original bank each time. Never append to a previous export.
    for filename, value in [('review', full['review']), ('additions', additions),
                            ('training', combined), ('results', report)]:
        path = LOCAL / (filename + '.json')
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        tmp.replace(path)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
