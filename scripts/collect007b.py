"""Collect evidence for review. This command has no training or inference step."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import re
from urllib.parse import urlsplit

from scripts.guards006 import overlap_flags
from scripts.sources007b import LOCAL, RELEASES, REPORT, ROOT, exchanges, gas, pinned, sha

BATCHES = ('americas', 'asia', 'britain', 'europe', 'south')
FIELDS = ('id,country,project,supplier,recipient,material,process,output,activity,'
          'kind,url,locator,note,scope,related_case').split(',')
PRIOR = ('006_transfer/eu_food', '006_transfer/eu_industry', '006_transfer/jp_food',
         '006_transfer/jp_industry', '006d_retrain/additions', '006d_retrain/fresh',
         '007_compatibility/new')


def counts(rows, key):
    return dict(sorted(Counter(row[key] for row in rows).items()))


def document(row):
    return row['url'].split('#')[0].rstrip('/')


def annotations():
    rows = []
    ids, claims = set(), set()
    for name in BATCHES:
        with (REPORT / f'{name}.csv').open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != FIELDS:
                raise ValueError(f'Changed columns in {name}')
            for row in reader:
                if None in row or any(not (row[k] or '').strip() for k in FIELDS if k != 'related_case'):
                    raise ValueError(f'Incomplete {name} row {reader.line_num}')
                url = urlsplit(row['url'])
                if (not re.fullmatch(name + r'-\d{3}', row['id']) or row['id'] in ids
                        or not re.fullmatch('[A-Z]{2}', row['country']) or row['country'] == 'JP'
                        or row['kind'] not in {'material', 'energy', 'water'}
                        or row['scope'] not in {'route_only', 'reported_use'}
                        or url.scheme != 'https' or not url.hostname):
                    raise ValueError(f'Invalid annotation {row["id"]}')
                key = tuple(row[k].strip().casefold() for k in
                            ('country', 'project', 'supplier', 'recipient', 'material', 'output'))
                if key in claims:
                    raise ValueError(f'Repeated claim {row["id"]}')
                ids.add(row['id'])
                claims.add(key)
                rows.append(row)
    return rows


def previous():
    path = ROOT / 'data/005/evidence.json'
    if sha(path) != '1a05ec5ee6a3d1ecfac4efaebf3fde7ea078aedad302ccc63f84af34d5de3b70':
        raise ValueError('Expected original 005 evidence file')
    prior = json.loads(path.read_text())['records']
    for name in PRIOR:
        prior.extend(json.loads((ROOT / 'experiments' / (name + '.json')).read_text()))
    return prior


def screen(case_rows, annotated, prior):
    # Source identifiers in MAESTRI are local numbers. Do not join by case alone.
    cases = {r['case']: r['country'] for r in case_rows}
    for r in annotated:
        r['flags'] = []
        if r['related_case']:
            if cases.get(int(r['related_case'])) != r['country']:
                raise ValueError(f'Invalid MAESTRI cross-reference {r["id"]}')
            r['flags'].append('related_maestri_project')
        if r['scope'] == 'route_only':
            r['flags'].append('route_only')
        if r['material'].casefold() == 'landfill gas':
            r['flags'].append('compare_lmop')
        if r['project'] in {'Braidwater soil recovery', 'Student training with excess plaster'}:
            r['flags'].append('prior_party_or_group')
    combined = case_rows + annotated
    records = [dict(r, location='', supplier='' if r['supplier'] == 'ND' else r['supplier'],
                    recipient='' if r['recipient'] == 'ND' else r['recipient']) for r in combined]
    matches = overlap_flags(records, prior)
    flagged = {m['id'] for m in matches}
    for r in combined:
        if r['id'] in flagged:
            r['flags'].append('prior_source_or_party')
    return matches


def queue(rows):
    """Conservative project hold, then count input/activity groups without deleting evidence."""
    def project(r):
        return r['project'].casefold()

    blocked = {project(r) for r in rows if set(r['flags']) - {
        'not_implemented', 'hazard_flag_or_unknown', 'missing_material_activity_or_use', 'route_only'}}
    groups = defaultdict(list)
    for r in rows:
        if project(r) in blocked and not r['flags']:
            r['flags'].append('project_hold')
        if not r['flags']:
            key = (project(r), r['material'].casefold(), r['activity'].casefold())
            groups[key].append(r['id'])
    return [dict(project=key[0], material=key[1], activity=key[2], records=members)
            for key, members in sorted(groups.items())]


def overview(rows):
    return {'rows': len(rows), 'projects': len({r['project'] for r in rows}),
            'country_codes': counts(rows, 'country'),
            'flags_nonexclusive': dict(sorted(Counter(f for r in rows for f in r['flags']).items())),
            'unflagged_rows': sum(not r['flags'] for r in rows)}


def export(folder, name, values):
    body = ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in values)
    path = folder / (name + '.jsonl')
    path.write_text(body, encoding='utf-8')
    return sha(path)


def review_csv(folder, rows, groups):
    """Give reviewers the original wording and source for each grouped claim."""
    indexed = {r['id']: r for r in rows}
    path = folder / 'Circular-007B-review.csv'
    fields = ('group', 'country', 'material', 'recipient_activity', 'use_or_output',
              'supplier', 'recipient', 'project', 'record_ids', 'source', 'locator', 'other_sources',
              'collection', 'scope', 'review_status')
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for index, group in enumerate(groups, 1):
            records = [indexed[k] for k in group['records']]
            r = records[0]
            links = list(dict.fromkeys(x['url'] for x in records))
            def combined(field):
                return ' | '.join(dict.fromkeys(x[field] for x in records))

            maestri = 'case' in r
            credit = ('Adapted from Evans, Benedetti and Holgado Granados (2017), MAESTRI, '
                      'https://doi.org/10.17863/CAM.12608 (CC BY-SA 4.0, '
                      'https://creativecommons.org/licenses/by-sa/4.0/). Fields selected and grouped.'
                      if maestri else 'Circular 007B source annotations. Check source terms.')
            locator = ('MAESTRI rows ' + ', '.join(str(x['sheet_row']) for x in records)
                       if maestri else combined('locator'))
            row = dict(group=index, country=combined('country'), material=r['material'],
                       recipient_activity=r['activity'], use_or_output=combined('use' if maestri else 'output'),
                       supplier=combined('supplier'), recipient=combined('recipient'), project=r['project'],
                       record_ids=' | '.join(group['records']), source=links[0],
                       locator=locator, other_sources=' | '.join(links[1:]), collection=credit,
                       scope=r.get('scope', 'Implemented in MAESTRI'), review_status='Pending review')
            writer.writerow({k: "'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@'))
                             else v for k, v in row.items()})
    return sha(path)


def run(fetch=False):
    manifest = json.loads((REPORT / 'inputs.json').read_text())
    for filename, checksum in manifest.items():
        if sha(ROOT / filename) != checksum:
            raise ValueError(f'Changed collection input {filename}')
    manual = annotations()
    cam = exchanges(pinned('maestri', fetch))
    power, gas_summary = gas(pinned('lmop', fetch))
    prior = previous()
    matches = screen(cam, manual, prior)
    cam_groups, manual_groups = queue(cam), queue(manual)
    implemented = [r for r in cam if r['status'] == 'Implemented']
    folder = LOCAL / 'review'
    folder.mkdir(parents=True, exist_ok=True)
    files = {key: export(folder, key, rows) for key, rows in (
        ('maestri', cam), ('annotations', manual), ('lmop', power), ('overlaps', matches),
        ('maestri_groups', cam_groups), ('annotation_groups', manual_groups))}
    files['review_csv'] = review_csv(folder, cam + manual, manual_groups + cam_groups)
    candidates = [r for r in cam + manual if not r['flags']]
    return {
        'review': {'rows': len(candidates), 'groups': len(cam_groups) + len(manual_groups),
                   'projects': len({r['project'] for r in candidates}),
                   'country_codes': sorted({r['country'] for r in candidates})},
        'inputs_sha256': sha(REPORT / 'inputs.json'),
        'downloads': {k: {'url': url, 'sha256': h} for k, (url, h) in RELEASES.items()},
        'maestri': {**overview(cam), 'status': counts(cam, 'status'),
                    'implemented': overview(implemented), 'review_groups': len(cam_groups)},
        'annotations': {**overview(manual), 'scope': counts(manual, 'scope'),
                        'kind': counts(manual, 'kind'), 'documents': len({document(r) for r in manual}),
                        'reported_use_by_kind': counts([r for r in manual if r['scope'] == 'reported_use'], 'kind'),
                        'review_groups': len(manual_groups)},
        'lmop': gas_summary, 'prior_records_screened': len(prior),
        'all_country_codes': sorted({r['country'] for r in cam + manual + power}),
        'local_sha256': files, 'training_rows_added': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='Download missing pinned workbooks')
    print(json.dumps(run(parser.parse_args().fetch), indent=2, ensure_ascii=False))
