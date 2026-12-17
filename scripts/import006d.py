"""Authorise a restricted Chile transfer projection, never an end-use label."""
import json
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from scripts.chile006b import FIELDS, WASTE_CODE, vu_id, workbook_rows
from scripts.pipeline006c import ROOT, digest, normalise, read

LOCAL = ROOT / 'data/006d'
REPORT = ROOT / 'experiments/006d_retrain'
MANIFEST = ROOT / 'experiments/006c_pipeline/manifest.json'
PIN = 'cae8c85c25f78544af02d24925e5816a7dfebe7e18cd95ad59177184303a5312'
EARLIER = 'd027976f501dba2d152bffb87734980d491ff9f18940394142079a2c0c97ffcb'
COLUMNS = FIELDS | {'region', 'codigo_unico_territorial'}


def project(row, year):
    if (row.get('año') != str(year) or row.get('rol_establecimiento') != 'Generador Industrial'
            or row.get('tipo_recepcion') != '2'):
        return None
    try:
        mass = Decimal(row.get('cantidad_toneladas', ''))
    except InvalidOperation:
        return None
    origin, dest = (vu_id(row.get(k, '')) for k in ('id_vu', 'trazabilidad__id_vu'))
    ler = row.get('LER', '')
    match = WASTE_CODE.match(ler)
    if (not mass.is_finite() or mass <= 0 or not origin or not dest or origin == dest
            or not match or not ler.partition('|')[2].strip()):
        return None
    return origin, dest, re.sub(r'\s+', '', match[1])


def records(raw, year, counts, staged=None):
    review = iter(staged) if staged is not None else None
    for i, row in enumerate(raw, 1):
        counts['read'] += 1
        fields = project(row, year)
        if fields is None:
            counts['ineligible'] += 1
            continue
        if review is not None:
            item = next(review, None)
            if (not item or item['source'] != 'cl_sinader_2025' or item['source_row'] != i
                    or item['training_allowed'] is not False
                    or (item['origin_id'], item['destination_id'], item['code']) != fields):
                raise ValueError('006C row mismatch')
            # Task-specific import of these three fields only. Never change staging permissions.
            fields = item['origin_id'], item['destination_id'], item['code']
        commune = vu_id(row.get('codigo_unico_territorial', ''))
        region = normalise(row.get('region', '')).casefold()
        if not commune or not region:
            counts['missing_location'] += 1
            continue
        counts['included'] += 1
        yield (*fields, str(commune).zfill(5), region)
    if review is not None and next(review, None) is not None:
        raise ValueError('Extra staged reports')


def prepare():
    if digest(MANIFEST) != PIN:
        raise ValueError('Unexpected 006C manifest')
    source = read(MANIFEST)['sources']['cl_sinader_2025']
    staged = ROOT / 'data/006c' / PIN / 'cl_sinader_2025.jsonl'
    old, new = LOCAL / 'gi2024.xlsx', ROOT / 'data/006b/generators.xlsx'
    for path, expected in [(old, EARLIER), (new, source['input_sha256']), (staged, source['output_sha256'])]:
        if digest(path) != expected:
            raise ValueError(f'Unexpected source {path.name}')
    result = {}
    with TemporaryDirectory(dir=LOCAL) as temp:
        for year, path in [(2024, old), (2025, new)]:
            counts = Counter()
            dest = Path(temp) / f'{year}.jsonl'
            with dest.open('w', encoding='utf-8') as out, staged.open(encoding='utf-8') as stream:
                review = map(json.loads, stream) if year == 2025 else None
                for record in records(workbook_rows(path, COLUMNS), year, counts, review):
                    out.write(json.dumps(record, ensure_ascii=False) + '\n')
            if not counts['included']:
                raise ValueError('Empty projection')
            result[str(year)] = dict(counts, source_sha256=digest(path), sha256=digest(dest))
        for path in Path(temp).iterdir():
            path.replace(LOCAL / path.name)
    return result


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2, sort_keys=True))
