"""Add a second reviewed batch while preserving the 009 replay."""
from collections import Counter, defaultdict
import csv
import json

from scripts import expand009 as first
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/009b_expansion'
LOCAL = ROOT / 'data/009b'


def read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def add_groups(rows, ownership):
    """Keep actual parties and add known parents for both history and candidates."""
    parents = {}
    for item in ownership:
        company = first.organization(item['company'])
        parent = item['group']
        if not company or not first.organization(parent) or not item['url'].startswith('https://'):
            raise ValueError('Incomplete company evidence')
        if parents.setdefault(company, parent) != parent:
            raise ValueError('Conflicting company identifiers')
    result = []
    for row in rows:
        related = {parents[name] for kind, name in first.keys(row)
                   if kind == 'party' and name in parents}
        if related:
            other = set(row.get('other_parties', '').split(';')) - {''}
            row = dict(row, other_parties=';'.join(sorted(other | related)))
        result.append(row)
    return result


def support(questions):
    projects = defaultdict(set)
    groups = defaultdict(set)
    counts = first.counts(questions)
    for q in questions:
        for a in q['activities']:
            projects[a].add(q['project'])
            groups[a].add(q['component'])
    return {a: dict(examples=counts[a], projects=len(projects[a]), groups=len(groups[a]))
            for a in sorted(counts)}


def merge(old, fresh, history, projects, ownership):
    old_ledger, previous = first.review(old, history, projects)
    ledger, combined = first.review(add_groups(old + fresh, ownership),
                                    add_groups(history, ownership), projects)
    known = {r['id'] for r in old_ledger}
    # A new description must never change a pinned decision or silently join
    # an earlier example. Such a change requires an explicit snapshot revision.
    decisions = {r['id']: (r['status'], r['prior_ids']) for r in ledger}
    if any(decisions[r['id']] != (r['status'], r['prior_ids']) for r in old_ledger):
        raise ValueError('Earlier review changed')
    retained = [q for q in combined if known.intersection(q['records'])]
    if retained != previous:
        raise ValueError('Earlier group or example changed')
    extra = [q for q in combined if not known.intersection(q['records'])]
    return previous, extra, [r for r in ledger if r['id'] not in known], ledger


def run(folder=LOCAL):
    baseline, history, projects, cohorts = first.inventory()
    old = first.REPORT / 'batch01.csv'
    batch = REPORT / 'batch02.csv'
    ownership = REPORT / 'ownership.csv'
    prior = first.ref.read_json(first.REPORT / 'results.json')
    if sha(old) != prior['inputs'][old.name]:
        raise ValueError('First batch changed')
    fresh = read(batch)
    previous, extra, decisions, ledger = merge(read(old), fresh, history, projects, read(ownership))
    before = baseline + previous
    return snapshot(folder, before, extra, ledger, fresh, decisions, history, cohorts, prior,
                    batch, (old, batch, ownership, REPORT / 'protocol.md'))


def snapshot(folder, before, extra, ledger, fresh, decisions, history, cohorts, prior, batch, inputs):
    """Keep earlier training rows in their original order and export only local data."""
    after = before + extra
    if len({(q['project'], q['material']) for q in after}) != len(after):
        raise ValueError('Repeated training question')
    folder.mkdir(parents=True, exist_ok=True)
    export = first.prep.source.export
    if export(folder, 'previous', before) != prior['local_sha256']['train']:
        raise ValueError('Previous training bank changed')
    files = dict(ledger=ledger, **{batch.stem: decisions}, accepted=extra, train=after,
                 excluded=[r for r in decisions if r['status'] in {'overlap', 'excluded'}],
                 review=[r for r in decisions if r['status'] == 'review'])
    hashes = {k: export(folder, k, rows) for k, rows in files.items()}
    status = Counter(r['status'] for r in decisions)
    accepted = [r for r in decisions if r['status'] == 'accepted']
    start, end = support(before), support(after)
    return dict(inputs={p.name: sha(p) for p in inputs},
                mixed_sha256=first.MIXED_SHA, historical_records=len(history),
                evaluation={k: len(v) for k, v in cohorts.items()},
                evaluation_total=sum(map(len, cohorts.values())),
                raw_rows=len(fresh), repeated_ids=len(fresh)-len(decisions),
                source_documents=len({first.document(r['url']) for r in fresh}),
                accepted_documents=len({first.document(r['url']) for r in accepted}),
                accepted_projects=len({q['project'] for q in extra}),
                dispositions=dict(sorted(status.items())),
                duplicate_links=len(accepted)-first.counts(extra).total(),
                additional_destinations=first.counts(extra).total()-len(extra),
                baseline=first.summary(before), additions=first.summary(extra),
                combined=first.summary(after),
                reinforced_singletons=[a for a in start if start[a]['examples'] == 1
                                       and end[a]['examples'] > 1],
                new_activities=sorted(end.keys()-start.keys()),
                coverage={a: dict(before=start.get(a, dict(examples=0, projects=0, groups=0)),
                                  after=end[a]) for a in end}, local_sha256=hashes)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
