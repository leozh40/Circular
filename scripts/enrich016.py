"""016B. Keep supplier features, provenance and recipient labels separate."""
from collections import Counter
import json

from scripts.material016 import RULES, classify, reconcile
from scripts.sources007b import ROOT, sha

SOURCE = ROOT / 'data/009d'
REPORT = ROOT / 'experiments/016b_enrichment'
LOCAL = ROOT / 'data/016b'
LOCK = ROOT / 'experiments/009d_expansion/results.json'
# Only these manually reviewed extra attributes may be recovered from earlier
# material annotations. No note, company, supplier, project or output is parsed.
SUPPLEMENTS = {
    'form': 'au01 au18 au26 b2X07',
    'treatment': 'au14 b2M11',
    'prior_use': 'au19',
    'stage': ('au13 au23 b2E03 b2E04 b2F02 b2P17 b2X04 b3121 b4004 b4084 b4085 '
              'b4122 b4135 b4168'),
    'contamination': 'b4082 b4083',
}


def pinned(key):
    path = SOURCE / (key + '.jsonl')
    expected = json.loads(LOCK.read_text())['local_sha256'][key]
    if sha(path) != expected:
        raise ValueError('Changed 009D ' + key)
    return path


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def write(folder, name, records):
    path = folder / (name + '.jsonl')
    path.write_text(''.join(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n'
                            for r in records), encoding='utf-8')
    return sha(path)


def describe(material, originals):
    features, spans, issues = classify(material)
    audit = [dict(e, source='material') for e in spans]
    if issues:
        return features, audit, issues
    for key, text in sorted(originals.items()):
        extra, evidence, flags = classify(text)
        if flags:
            issues.extend(flags)
            continue
        for e in evidence:
            field, value = e['field'], e['value']
            if key in SUPPLEMENTS.get(field, '').split() and value not in features[field]:
                features[field].append(value)
                audit.append(dict(e, source=key))
    features, audit, conflicts = reconcile(features, audit)
    return features, audit, issues + conflicts


def enrich(bank, ledger):
    approved = {r['id']: r['original'] for r in ledger if r['status'] == 'accepted'}
    reviewed = {key for keys in SUPPLEMENTS.values() for key in keys.split()}
    features, provenance, keys = [], [], set()
    for i, row in enumerate(bank):
        material = row['material']
        key = (row['project'], material)
        if key in keys:
            raise ValueError('Repeated project and material')
        keys.add(key)
        ids = row.get('records', [])
        if not set(ids) <= approved.keys():
            raise ValueError('Evidence outside the accepted partition')
        originals = {k: approved[k] for k in ids if k in reviewed}
        values, spans, issues = describe(material, originals)
        features.append(values)
        provenance.append(dict(index=i, records=ids, evidence=spans, issues=issues))
    return features, provenance


def profile(bank, ledger, folder):
    features, provenance = enrich(bank, ledger)
    counts = Counter(k for r in features for k in RULES if r[k])
    extra = [e for p in provenance for e in p['evidence'] if e['source'] != 'material']
    folder.mkdir(exist_ok=True, parents=True)
    return dict(examples=len(bank), distinct_materials=len({r['material'] for r in bank}),
                any_property=sum(any(x.values()) for x in features),
                known={k: counts[k] for k in RULES},
                unknown={k: len(features)-counts[k] for k in RULES},
                additional_examples=sum(any(e['source'] != 'material' for e in p['evidence'])
                                        for p in provenance),
                additional_values=len(extra), flagged=sum(bool(p['issues']) for p in provenance),
                features_sha256=write(folder, 'features', features),
                provenance_sha256=write(folder, 'provenance', provenance))


def run(folder=LOCAL):
    train, ledger = pinned('train'), pinned('ledger')
    bank = rows(train)
    if len(bank) != 612 or len({r['component'] for r in bank}) != 260:
        raise ValueError('Unexpected training bank')
    return dict(inputs={p.name: sha(p) for p in (LOCK, train, ledger, ROOT / 'scripts/material016.py')},
                **profile(bank, rows(ledger), folder))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
