"""Partial public-file collision check. Never approves records or reads local exports."""
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
HISTORY = [
    'experiments/007b_collection/americas.csv',
    'experiments/007b_collection/asia.csv',
    'experiments/007b_collection/britain.csv',
    'experiments/007b_collection/europe.csv',
    'experiments/007b_collection/south.csv',
    'experiments/008_neural_ranking/cases.json',
    'experiments/008b_material_names/cases.json',
    'experiments/008c_material_properties/cases.json',
    'experiments/007_compatibility/new.json',
    'experiments/006d_retrain/fresh.json',
    'experiments/006d_retrain/additions.json',
    'experiments/009_expansion/batch01.csv',
    'experiments/009b_expansion/batch02.csv',
    'experiments/009c_expansion/batch03.csv',
    'experiments/009d_expansion/batch04.csv',
    'experiments/008d_wood_training/cases.json',
    'experiments/008e_mixed_materials/cases.json',
    'experiments/016c_collection/evidence.tsv',
    'experiments/017a_growth/sol.csv',
    'experiments/017a_growth/terra.csv',
]
CANDIDATES = ['fibre_food.csv', 'europe.csv', 'survey.csv']
B = ROOT / 'experiments/017b_growth'


def read(path):
    if path.suffix == '.json':
        return json.loads(path.read_text(encoding='utf-8'))
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t' if path.suffix == '.tsv' else ','))


def norm(value):
    clean = re.sub(r'[\W_]+', ' ', value.lower()).strip()
    return re.sub(r' (inc|corp|corporation|co|ltd|limited|gmbh|llc)$', '', clean)


def keys(row):
    url = re.sub(r'^https?://(www\.)?', '', row.get('url', '')).split('#')[0].rstrip('/')
    yield ('url', url)
    yield ('project', norm(row.get('project', '')))
    for field in ('supplier', 'recipient', 'other_parties', 'linked', 'company'):
        for name in row.get(field, '').split(';'):
            if norm(name) not in {'', 'unnamed'}:
                yield ('party', norm(name))


def run():
    history = [r for p in HISTORY for r in read(ROOT / p)]
    index = {k for r in history for k in keys(r)}
    fresh = [r for p in CANDIDATES for r in read(B / p)]
    collisions = [r['id'] for r in fresh if index.intersection(keys(r))]
    return dict(records_checked=len(history), raw=len(fresh), ids=len({r['id'] for r in fresh}),
                documents=len({r['url'].split('#')[0] for r in fresh}),
                uncertain=[r['id'] for r in fresh if r['evidence_type'] == 'uncertain'],
                matches=collisions, unflagged=sum(r['id'] not in collisions and
                                                r['evidence_type'] == 'reported' for r in fresh))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
