"""Pinned public sources. No network access unless explicitly requested."""
from collections import Counter
import hashlib
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'experiments/007b_collection'
LOCAL = ROOT / 'data/007b'
RELEASES = {
    'maestri': ('https://api.repository.cam.ac.uk/server/api/core/bitstreams/'
                '56189638-be85-4ae6-8f6f-740ff503eb41/content',
                '13686ed2548fee95fc278df1eed96b91ab958b4a0b16e30568bc62dc45be09e6'),
    'lmop': ('https://www.epa.gov/system/files/documents/2024-09/opprjslmopdata-aggregated.xlsx',
             'dc6b61417de738cb6241408b1f1ab9608e423b2bf26e53da25b9936b9dd88a3c'),
}
COUNTRIES = dict(zip(
    'Italy Finland Portugal Denmark UK Australia China South_Korea Puerto_Rico Turkey Germany '
    'India Sweden US Fiji Japan'.split(),
    'IT FI PT DK GB AU CN KR PR TR DE IN SE US FJ JP'.split(), strict=True))
# Locations already represented in 005, plus all of Japan reserved for evaluation.
PRIOR_PARKS = {2: 'FinnishForest', 3: 'Chamusca', 4: 'Kalundborg', 10: 'Guitang',
               13: 'Nanning', 15: 'Landskrona', 16: 'Kwinana', 27: 'Norrkoping'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pinned(name, fetch=False):
    url, expected = RELEASES[name]
    path = LOCAL / (name + '.xlsx')
    if fetch and not path.exists():
        with urlopen(url, timeout=90) as response:
            content = response.read(2_000_000)
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f'Unexpected download for {name}. Check release before importing.')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as out:
            out.write(content)
    if sha(path) != expected:
        raise ValueError(f'Unexpected local release for {name}')
    return path


def sheet(path, number):
    """Read stored values only in these fixed, checksum-verified OOXML releases."""
    with ZipFile(path) as book:
        strings = [''.join(t.text or '' for t in item.iterfind('.//{*}t'))
                   for item in ET.fromstring(book.read('xl/sharedStrings.xml'))]
        xml = ET.fromstring(book.read(f'xl/worksheets/sheet{number}.xml'))
    rows = {}
    for row in xml.findall('.//{*}row'):
        cells = {}
        for cell in row.findall('{*}c'):
            value = cell.findtext('{*}v', '')
            if cell.get('t') == 's':
                value = strings[int(value)]
            if value.strip():
                cells[cell.get('r').rstrip('0123456789')] = value.strip()
        if cells:
            rows[int(row.get('r'))] = cells
    return rows


def case_flags(record, linked):
    flags = []
    if record['V'] != 'Implemented':
        flags.append('not_implemented')
    if not linked:
        flags.append('unresolved_source_pair')
    if record['M'] != 'No':
        flags.append('hazard_flag_or_unknown')
    if any(record.get(k, '') in {'ND', 'NA', ''} for k in 'IGS'):
        flags.append('missing_material_activity_or_use')
    return flags


def exchanges(path):
    library = sheet(path, 1)
    cases, countries = {}, {}
    for index, row in library.items():
        if index < 18:
            continue
        case, source = int(row['B']), int(row['C'])
        country = COUNTRIES[row['I'].replace(' ', '_')]
        if (case, source) in cases or countries.setdefault(case, country) != country:
            raise ValueError('Inconsistent source table')
        cases[case, source] = row
    rows = []
    seen = set()
    for index, r in sheet(path, 2).items():
        if index < 22:
            continue
        case, source, sequence = map(int, r['B'].split(','))
        key = f'maestri-{case}-{source}-{sequence}'
        if key in seen or r['V'] not in {'Implemented', 'Planned', 'Under feasibility study'}:
            raise ValueError(f'Unexpected exchange {index}')
        seen.add(key)
        citation = cases.get((case, source))
        flags = case_flags(r, citation is not None)
        if case in PRIOR_PARKS:
            flags.append('prior_park')
        if countries[case] == 'JP':
            flags.append('reserved_country')
        rows.append(dict(id=key, sheet_row=index, project=f'MAESTRI {case}', case=case,
                         source_id=source, country=countries[case], status=r['V'],
                         url=citation.get('H', '') if citation else '',
                         reference=citation.get('G', '') if citation else '',
                         supplier=r.get('C', ''), supplier_activity=r.get('D', ''),
                         recipient=r.get('F', ''), activity=r.get('G', ''), nace=r.get('H', ''),
                         material=r['I'], ewc=r.get('J', ''), hazard=r['M'],
                         process=r.get('O', ''), use=r.get('S', ''), flags=flags))
    return rows


def gas(path):
    summary = sheet(path, 1)[2]
    projects = sheet(path, 2)
    sites, ids, rows = set(), set(), []
    for index, r in projects.items():
        if index == 1:
            continue
        site_ids = [i.strip() for i in r['B'].split(';')]
        if (r['G'] in ids or r['H'] != 'Operational' or not all(s.isdigit() for s in site_ids)):
            raise ValueError(f'Unexpected LMOP project {index}')
        ids.add(r['G'])
        sites.update(site_ids)
        rows.append(dict(id='lmop-' + r['G'], country='US', sheet_row=index, status=r['H'],
                         landfill_ids=site_ids, landfill=r['C'], state=r['D'], material='landfill gas',
                         category=r['J'], technology=r['K'], end_users=r.get('P', '')))
    if (len(sites), len(ids)) != (int(summary['A']), int(summary['B'])):
        raise ValueError('Project and site counts differ from EPA summary')
    return rows, {'projects': len(ids), 'landfills': len(sites),
                  'multiple_landfills': sum(len(r['landfill_ids']) > 1 for r in rows),
                  'end_user_field_present': sum(bool(r['end_users']) for r in rows),
                  'by_category': dict(Counter(r['category'] for r in rows))}
