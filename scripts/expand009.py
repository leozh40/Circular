"""Replay the reviewed material-use ledger. Never fit or replace a model."""
from collections import Counter, defaultdict
import csv
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from scripts import evaluate008d as wood, prepare007c as prep, transfer006 as ref
from scripts.guards006 import overlap_flags
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/009_expansion'
LOCAL = ROOT / 'data/009'
MIXED = ROOT / 'experiments/008e_mixed_materials/cases.json'
MIXED_SHA = '4250daeb4bde25e7e50465f43f6304f8debc3391bc475f72191f02811f7cdf18'
TYPES = {'reported', 'uncertain', 'hypothetical', 'shipment', 'research'}
FIELDS = {'id', 'locator', 'project', 'supplier', 'recipient', 'other_parties',
          'original', 'material', 'activity', 'evidence_type', 'note', 'url'}


def inventory():
    # Pin the open 008E benchmark without importing its staged implementation.
    wood.verify()
    if sha(MIXED) != MIXED_SHA:
        raise ValueError('Unexpected mixed-material benchmark')
    prior, earlier, paired, properties = wood.history()
    cases = ref.read_json(wood.REPORT / 'cases.json')
    train, held = wood.split(cases)
    bank, groups = wood.training(train)
    mixed = ref.read_json(MIXED)
    _, _, japan, _ = ref.locked_cases()
    fresh = ref.read_json(ROOT / 'experiments/006d_retrain/fresh.json')
    _, test, _ = wood.base.previous.prepared()
    cohorts = {'006': japan, '006D': [r for r in fresh if r['id'] != 't06'],
               '007': ref.read_json(ROOT / 'experiments/007_compatibility/new.json'),
               '007D': test, '008': earlier, '008B': paired, '008C': properties,
               '008D': held, '008E': mixed}
    history = prior + cases + mixed
    # Preserve older park identities even when available only in the grouped training table.
    projects = {p.split(':', 1)[-1] for p, _ in bank}
    for r in history:
        if r.get('alternate_url'):
            r['sources'] = [*r.get('sources', []), r['alternate_url']]
    reference = [dict(project=p, material=m, activities=sorted(bank[p, m]), component=g)
                 for (p, m), g in zip(sorted(bank), groups, strict=True)]
    return reference, history, projects, cohorts


def identity(value):
    return ' '.join(re.findall(r'[^\W_]+', prep.norm(value)))


def organization(value):
    name = prep.party(value)
    for prefix, parent in [('csr gyprock', 'saint gobain'), ('saint gobain', 'saint gobain'),
                           ('upcycled foods', 'upcycled foods'), ('regrained', 'upcycled foods')]:
        if name == prefix or name.startswith(prefix + ' '):
            return parent
    return name


def document(url):
    parts = urlsplit(url)
    query = sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                   if not k.lower().startswith('utm_') and k.lower() not in {'fbclid', 'gclid'})
    return prep.document(urlunsplit(parts._replace(query=urlencode(query), fragment='')))


def keys(row):
    for field in ('project', 'name', 'location'):
        if row.get(field):
            yield 'project', identity(row[field])
    for field in ('supplier', 'recipient', 'other_parties', 'company'):
        for value in row.get(field, '').split(';'):
            if name := organization(value):
                yield 'party', name
    urls = [row.get('url'), row.get('alternate_url'), *row.get('sources', [])]
    urls.extend(r.get('url') for r in row.get('references', []))
    for url in urls:
        if url:
            yield 'document', document(url)


def connected(rows, include_documents):
    parents = {}

    def root(key):
        parents.setdefault(key, key)
        while key != parents[key]:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    for r in rows:
        anchor = ('project', identity(r['project']))
        for key in keys(r):
            if include_documents or key[0] != 'document':
                parents[root(key)] = root(anchor)
    components = defaultdict(list)
    for r in rows:
        components[root(('project', identity(r['project'])))].append(r)
    return components.values()


def validate(row):
    if set(row) != FIELDS or any(not isinstance(v, str) or v != v.strip() for v in row.values()):
        raise ValueError('Unexpected evidence columns or whitespace')
    if not all(row[k] for k in FIELDS - {'supplier', 'recipient', 'other_parties', 'activity'}):
        raise ValueError('Missing evidence')
    url = urlsplit(row['url'])
    if (row['evidence_type'] not in TYPES or url.scheme != 'https' or not url.hostname
            or not identity(row['project']) or not identity(row['material'])):
        raise ValueError('Invalid record ' + row['id'])
    if row['evidence_type'] == 'reported' and not (row['recipient'] and row['activity']):
        raise ValueError('Missing destination ' + row['id'])


def review(raw, history, projects=()):
    records = {}
    for row in raw:
        validate(row)
        if records.setdefault(row['id'], row) != row:
            raise ValueError('Conflicting ID ' + row['id'])
    rows = [dict(records[k]) for k in sorted(records)]
    index = defaultdict(set)
    for old in history:
        for key in keys(old):
            index[key].add(old['id'])
    for project in projects:
        index['project', identity(project)].add('baseline')

    # Include role swaps, prior evidence prose, secondary sources and additional parties.
    probes = []
    for r in rows:
        names = [v for field in ('supplier', 'recipient', 'other_parties')
                 for v in r[field].split(';') if organization(v)]
        for name in names or ['']:
            probes.append(dict(r, supplier='', recipient=name, location=''))
    matches = defaultdict(set)
    for flag in overlap_flags(probes, history):
        matches[flag['id']].add(flag['prior_id'])
    for r in rows:
        for key in keys(r):
            matches[r['id']].update(index.get(key, ()))

    # A linked organisation blocks the entire project chain. A prior document
    # collision blocks every candidate from that document, regardless of page.
    for members in connected(rows, False):
        blocks = sorted(set().union(*(matches[r['id']] for r in members)))
        for r in members:
            kind = r['evidence_type']
            status = {'reported': 'accepted', 'uncertain': 'review'}.get(kind, 'excluded')
            r.update(status='overlap' if blocks else status, prior_ids=blocks)

    # One training fold per connected source/party group, including shared reports.
    accepted = [r for r in rows if r['status'] == 'accepted']
    questions = []
    for members in connected(accepted, True):
        component = '009:' + min(r['id'] for r in members)
        grouped = defaultdict(list)
        for r in members:
            grouped[identity(r['project']), identity(r['material'])].append(r)
        for (p, _), evidence in sorted(grouped.items()):
            activities = sorted({prep.norm(r['activity']) for r in evidence})
            questions.append(dict(project='009:' + p, material=prep.norm(evidence[0]['material']),
                                  activities=activities, component=component,
                                  records=[r['id'] for r in evidence]))
    return rows, sorted(questions, key=lambda q: (q['project'], q['material']))


def counts(rows):
    return Counter(a for r in rows for a in r['activities'])


def summary(rows):
    c = counts(rows)
    return dict(examples=len(rows), links=c.total(), activities=len(c),
                singletons=sum(n == 1 for n in c.values()),
                components=len({r['component'] for r in rows}))


def run(folder=LOCAL):
    baseline, history, projects, cohorts = inventory()
    batches = sorted(REPORT.glob('batch*.csv'))
    raw = []
    for path in batches:
        with path.open(newline='', encoding='utf-8') as stream:
            raw.extend(csv.DictReader(stream))
    if not raw:
        raise ValueError('No source records')
    rows, new = review(raw, history, projects)
    combined = baseline + new
    before, after = counts(baseline), counts(combined)
    status = Counter(r['status'] for r in rows)
    folder.mkdir(parents=True, exist_ok=True)
    files = {'ledger': rows, 'review': [r for r in rows if r['status'] == 'review'],
             'excluded': [r for r in rows if r['status'] in {'excluded', 'overlap'}],
             'accepted': new, 'train': combined}
    hashes = {name: prep.source.export(folder, name, values) for name, values in files.items()}
    return dict(inputs={p.name: sha(p) for p in batches}, mixed_sha256=MIXED_SHA,
                historical_records=len(history), evaluation={k: len(v) for k, v in cohorts.items()},
                evaluation_total=sum(map(len, cohorts.values())), raw_rows=len(raw),
                repeated_ids=len(raw)-len(rows), dispositions=dict(sorted(status.items())),
                duplicates=status['accepted']-counts(new).total(),
                additional_destinations=counts(new).total()-len(new),
                baseline=summary(baseline), additions=summary(new), combined=summary(combined),
                reinforced_singletons=sorted(a for a in before if before[a] == 1 and after[a] > 1),
                new_activities=sorted(after.keys()-before.keys()),
                coverage={a: dict(before=before[a], after=after[a]) for a in sorted(after)},
                local_sha256=hashes)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
