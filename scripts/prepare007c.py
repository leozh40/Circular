"""Review 007B evidence, split linked projects and prepare offline ranking questions."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
import re
import unicodedata
from urllib.parse import unquote, urlsplit

from scripts import collect007b as source
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/007c_preparation'
LOCAL = ROOT / 'data/007c'
PARENT = ROOT / 'data/007b/review'
PARENT_SHA = 'fa7d6a726c63df758bdced92ad02afb611fcc4675d25faffb433ee63fd55bf49'
PRIMARY = {'reuse', 'processing', 'feedstock'}
AUX = {'heat_power', 'fuel', 'water'}


def norm(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().replace('_', ' ').split())


def party(value):
    value = ' '.join(re.findall(r'[^\W_]+', norm(value)))
    value = re.sub(r' (inc|corp|corporation|co|ltd|limited|gmbh|llc)$', '', value)
    if value in {'nd', 'na', 'unnamed', 'unknown', 'not disclosed'} or value.startswith('unnamed '):
        return ''
    for prefix in ('arcelormittal', 'thyssenkrupp', 'kurtz bro', 'shell ', 'braskem',
                   'ff hanstholm', 'ff skagen'):
        if value.startswith(prefix):
            return 'ff fishmeal' if prefix.startswith('ff ') else prefix.strip()
    return value


def document(url):
    parts = urlsplit(url)
    host = (parts.hostname or '').removeprefix('www.')
    path = unquote(parts.path).rstrip('/')
    if host.endswith('.investni.com') or host == 'investni.com':
        return 'investni.com/' + path.rsplit('/', 1)[-1]
    # Expiring signatures and PDF fragments are not document identities.
    suffix = '?' + parts.query if parts.query and not path.lower().endswith('.pdf') else ''
    return host + path + suffix


def identifiers(row):
    keys = {('project', norm(row['project'])), ('document', document(row['url']))}
    for field in ('supplier', 'recipient'):
        value = party(row[field])
        if value:
            keys.add(('party', value))
    return keys


def load_review():
    result = source.REPORT / 'results.json'
    if sha(result) != PARENT_SHA:
        raise ValueError('007B results changed')
    hashes = json.loads(result.read_text())['local_sha256']
    paths = {k: PARENT / (k + '.jsonl') for k in ('annotations', 'maestri')}
    paths['review_csv'] = PARENT / 'Circular-007B-review.csv'
    for key, path in paths.items():
        if sha(path) != hashes[key]:
            raise ValueError(f'Unexpected 007B file: {key}')
    records = {}
    for key in ('annotations', 'maestri'):
        for line in paths[key].read_text().splitlines():
            r = json.loads(line)
            if not r['flags']:
                records[r['id']] = r
    with paths['review_csv'].open(encoding='utf-8-sig', newline='') as f:
        original = list(csv.DictReader(f))
    with (REPORT / 'review.csv').open(newline='') as f:
        decisions = list(csv.DictReader(f))
    reviewed = []
    seen = Counter()
    for i, (r, d) in enumerate(zip(original, decisions, strict=True), 1):
        if r['group'] != str(i) or d['group'] != str(i) or d['role'] not in PRIMARY | AUX | {'hold'}:
            raise ValueError(f'Invalid decision {i}')
        if d['role'] == 'hold' and not d['reason'].strip():
            raise ValueError(f'Missing reason {i}')
        ids = r['record_ids'].split(' | ')
        seen.update(ids)
        keys = set()
        for key in ids:
            item = records[key]
            keys.update(identifiers(item))
            if item['country'] == 'JP' or item['project'] != r['project']:
                raise ValueError('Reserved or inconsistent project')
        reviewed.append(dict(group=i, records=ids, project=r['project'], country=r['country'],
                             source_material=r['material'], source_activity=r['recipient_activity'],
                             reported_use=r['use_or_output'], locator=r['locator'],
                             material=norm(d['material_override'] or r['material']),
                             activity=norm(d['activity_override'] or r['recipient_activity']),
                             role=d['role'], reason=d['reason'], keys=keys))
    if seen != Counter(records.keys()) or len(reviewed) != 194:
        raise ValueError('Missing or repeated 007B evidence')
    return reviewed


def prior_test():
    # Keep earlier test documents and named parties outside the new data.
    keys, names = set(), set()
    for file in ('006_transfer/jp_food', '006_transfer/jp_industry',
                 '006d_retrain/fresh', '007_compatibility/new'):
        for row in json.loads((ROOT / 'experiments' / (file + '.json')).read_text()):
            keys.update(identifiers(row))
            names.add(norm(row['material']))
    # A different report may refer to a training participant under a shorter name.
    # The parent screen already checked source URLs and project names.
    for row in source.previous():
        for field in ('supplier', 'recipient'):
            key = party(row.get(field, ''))
            if key:
                keys.add(('party', key))
    return keys, names


def split(rows, protected):
    # Connected components by project, document, or either end of a transfer.
    parents = {}
    def root(k):
        parents.setdefault(k, k)
        while parents[k] != k:
            parents[k] = parents[parents[k]]
            k = parents[k]
        return k

    for row in rows:
        anchor = ('project', norm(row['project']))
        for key in sorted(row['keys']):
            parents[root(key)] = root(anchor)
    components = defaultdict(list)
    for row in rows:
        components[root(('project', norm(row['project'])))].append(row)
    active = []
    for members in components.values():
        projects = sorted({r['project'] for r in members})
        text = 'circular-007c-v1|' + '|'.join(projects)
        cid = hashlib.sha256(text.encode()).hexdigest()[:16]
        blocked = any(r['keys'] & protected for r in members)
        if not blocked and any(r['role'] in PRIMARY for r in members):
            active.append(cid)
        for r in members:
            r.update(component=cid, split='auxiliary')
            if blocked:
                r.update(role='hold', reason='Linked to earlier test evidence. ' + r['reason'])
    test = set(sorted(active)[:math.ceil(len(active) / 4)])
    for r in rows:
        if r['role'] == 'hold':
            r['split'] = 'hold'
        elif r['component'] in active:
            r['split'] = 'test' if r['component'] in test else 'train'
    train_keys, test_keys = [set().union(*(r['keys'] for r in rows if r['split'] == name))
                             for name in ('train', 'test')]
    if train_keys & test_keys or protected & (train_keys | test_keys):
        raise ValueError('Source leakage')
    return rows


def questions(rows, side):
    groups = defaultdict(list)
    for r in rows:
        if r['role'] in PRIMARY and r['split'] == side:
            groups[r['project'], r['material']].append(r)
    return [dict(component=items[0]['component'], project=project, material=name,
                 activities=sorted({r['activity'] for r in items}),
                 groups=sorted(r['group'] for r in items),
                 records=sorted(k for r in items for k in r['records']))
            for (project, name), items in sorted(groups.items())]


def prepare():
    prior, names = prior_test()
    rows = split(load_review(), prior)
    train, test = (questions(rows, side) for side in ('train', 'test'))
    return rows, train, test, names


def reference():
    """Read the 006D training vocabulary without fitting or loading any model."""
    from scripts import transfer006 as ref, retrain006d as d
    d.verify()
    _, eu, _, _ = ref.locked_cases()
    if sha(ref.SOURCE) != ref.SOURCE_HASH:
        raise ValueError('Changed historical recipient table')
    with ref.SOURCE.open(encoding='utf-8', newline='') as stream:
        old = ref.group([ref.classify(row) for row in csv.DictReader(stream)])
    original = ref.training_sets(old, eu)['expanded']
    for r in ref.read_json(d.REPORT / 'additions.json'):
        key = ('006D:' + ref.normalize(r['project']), ref.canonical(r['material']))
        original.setdefault(key, set()).add(ref.normalize(r['activity']))
    if len(original) != 142 or len(set().union(*original.values())) != 75:
        raise ValueError('Reference membership changed')
    return original


def augment(train, test_names, existing, aliases):
    materials = {q['material'] for q in train}
    variants = defaultdict(list)
    forbidden = materials | test_names | existing
    seen = set()
    for row in aliases:
        name, alt = norm(row['material']), norm(row['variant'])
        if name not in materials or name in test_names or not alt or alt in forbidden or alt in seen:
            raise ValueError(f'Invalid or colliding variant for {name}: {alt}')
        seen.add(alt)
        variants[name].append(alt)
    result = []
    for q in train:
        forms = [q['material'], *variants[q['material']]]
        for text in forms:
            result.append(dict(q, text=text, weight=1 / len(forms), synthetic=text != q['material']))
    return result


def coverage(test, labels):
    return sum(bool(set(q['activities']) & labels) for q in test)


def summary(questions):
    return dict(questions=len(questions), projects=len({r['project'] for r in questions}),
                components=len({r['component'] for r in questions}),
                materials=len({r['material'] for r in questions}),
                activities=len({a for r in questions for a in r['activities']}),
                multi_target=sum(len(r['activities']) > 1 for r in questions))


def run():
    inputs = [REPORT / name for name in ('protocol.md', 'review.csv', 'aliases.csv')]
    inputs += [ROOT / 'scripts' / name for name in ('prepare007c.py', 'labels005.py',
                'materials005.py', 'quality005.py', 'transfer006.py')]
    manifest = json.loads((source.REPORT / 'inputs.json').read_text())
    if sha(source.REPORT / 'inputs.json') != json.loads(
            (source.REPORT / 'results.json').read_text())['inputs_sha256']:
        raise ValueError('Unexpected 007B manifest')
    for path, expected in manifest.items():
        if sha(ROOT / path) != expected:
            raise ValueError(f'Changed prior input: {path}')
    rows, train, test, old_tests = prepare()
    old = reference()
    old_labels = set().union(*old.values())
    old_materials = {name for _, name in old}
    labels = old_labels | {label for q in train for label in q['activities']}
    known = old_materials | {r['material'] for r in train}
    reserved = old_tests | {r['material'] for r in rows if r['split'] == 'test'}
    with (REPORT / 'aliases.csv').open(newline='') as f:
        variants = augment(train, reserved, old_materials, csv.DictReader(f))
    folder = LOCAL
    folder.mkdir(parents=True, exist_ok=True)
    audit_rows = [{k: v for k, v in r.items() if k != 'keys'} for r in rows]
    outputs = {'train': train, 'test': test, 'train_wordings': variants,
               'auxiliary': [r for r in audit_rows if r['role'] in AUX],
               'hold': [r for r in audit_rows if r['role'] == 'hold']}
    audit = folder / 'Circular-007C-review.csv'
    with audit.open('w', encoding='utf-8-sig', newline='') as f:
        fields = ['group', 'partition', 'role', 'material', 'activity', 'reported_use', 'reason',
                  'source_material', 'source_activity', 'project', 'country', 'locator',
                  'records', 'component', 'attribution']
        writer = csv.DictWriter(f, fields, lineterminator='\n')
        writer.writeheader()
        for r in audit_rows:
            r = dict(r)
            side = r.pop('split')
            r['partition'] = 'auxiliary' if r['role'] in AUX else side
            r['records'] = ' | '.join(r['records'])
            r['attribution'] = ('Adapted from Evans, Benedetti and Holgado Granados (2017), '
                'https://doi.org/10.17863/CAM.12608, https://creativecommons.org/licenses/by-sa/4.0/'
                if r['records'].startswith('maestri-') else 'Circular 007B annotations, see original record IDs')
            writer.writerow({k: "'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@'))
                             else v for k, v in r.items()})
    outputs['coverage'] = [dict(groups=q['groups'], known_material=q['material'] in known,
                                available_before=sorted(set(q['activities']) & old_labels),
                                available_after=sorted(set(q['activities']) & labels),
                                missing=sorted(set(q['activities']) - labels)) for q in test]
    hashes = {k: source.export(folder, k, values) for k, values in outputs.items()}
    hashes['review'] = sha(audit)
    prior_pairs = {(name, label) for (_, name), targets in old.items() for label in targets}
    new_pairs = {(q['material'], label) for q in train for label in q['activities']}
    return dict(parent_sha256=PARENT_SHA,
                distinct_training_pairs=len(new_pairs), pairs_in_reference=len(new_pairs & prior_pairs),
                inputs={str(p.relative_to(ROOT)): sha(p) for p in inputs},
                group_roles=dict(sorted(Counter(r['role'] for r in rows).items())),
                groups=len(rows), auxiliary_groups=len(outputs['auxiliary']),
                held_groups=len(outputs['hold']),
                primary_groups=sum(r['role'] in PRIMARY for r in rows),
                train=summary(train), test=summary(test),
                training_wordings=len(variants), variant_rows=len(variants)-len(train),
                distinct_variants=len({v['text'] for v in variants if v['synthetic']}),
                training_weight=math.fsum(q['weight'] for q in variants),
                reference_questions=len(old), combined_questions=len(old)+len(train),
                reference_labels=len(old_labels), combined_labels=len(labels),
                test_known_input=sum(q['material'] in known for q in test),
                test_target_available_before=coverage(test, old_labels),
                test_target_available_after=coverage(test, labels),
                output_sha256=hashes)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
