#!/usr/bin/env python3
"""Validate regional source records and export a portable catalogue."""
import csv
import json
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

BASE = Path(__file__).resolve().parents[1] / 'experiments' / '006b_sources'
FIELDS = ('name', 'geography', 'language', 'role', 'evidence', 'scale', 'access', 'rights', 'limitation', 'url', 'resource')
ROLES = {'exchange', 'transfer', 'transformation', 'supply', 'context', 'discovery'}


def valid_url(value):
    try:
        u = urlsplit(value)
        private_fields = {'apikey', 'token', 'accesstoken', 'password', 'signature', 'xamzsignature'}
        query_keys = {k.lower().replace('_', '').replace('-', '') for k, _ in parse_qsl(u.query)}
        return (u.scheme in ('http', 'https') and bool(u.hostname) and u.username is None
                and not private_fields.intersection(query_keys)
                and not any(c.isspace() for c in value) and u.port != 0)
    except ValueError:
        return False


def load_records(directory):
    records, names, urls = [], set(), set()
    paths = sorted(directory.glob('*.json'))
    if not paths:
        raise ValueError('No regional JSON files found')
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (ValueError, OSError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
        if not isinstance(data, list):
            raise ValueError(f'{path}: expected an array')
        for index, row in enumerate(data, 1):
            where = f'{path}:{index}'
            if not isinstance(row, dict) or set(row) != set(FIELDS):
                raise ValueError(f'{where}: expected exactly the required fields')
            if any(not isinstance(row[f], str) or (f != 'resource' and not row[f].strip()) for f in FIELDS):
                raise ValueError(f'{where}: fields must be nonempty strings, except resource')
            if row['role'] not in ROLES:
                raise ValueError(f'{where}: invalid role')
            if not valid_url(row['url']) or (row['resource'] and not valid_url(row['resource'])):
                raise ValueError(f'{where}: invalid URL')
            key = (row['name'].strip().casefold(), row['geography'].strip().casefold())
            if key in names or row['url'] in urls:
                raise ValueError(f'{where}: duplicate name and geography or primary URL')
            names.add(key)
            urls.add(row['url'])
            records.append({'region': path.stem, **row})
    return sorted(records, key=lambda r: (r['region'].casefold(), r['name'].casefold(), r['geography'].casefold()))


def safe(value):
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')) else value


def export(base=BASE):
    records = load_records(base / 'regions')
    with (base / 'sources.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=('region', *FIELDS), lineterminator='\n')
        writer.writeheader()
        writer.writerows({k: safe(v) for k, v in row.items()} for row in records)
    for region in sorted({r['region'] for r in records}):
        print(f"{region}: {sum(r['region'] == region for r in records)}")
    print(f'Total: {len(records)}')


if __name__ == '__main__':
    export()
