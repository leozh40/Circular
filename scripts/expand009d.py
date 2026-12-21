"""Append reviewed observations and protect a source-grouped evaluation reserve."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import expand009c as third
from scripts.sources007b import ROOT, sha

first, second = third.first, third.second
REPORT = ROOT / 'experiments/009d_expansion'
LOCAL = ROOT / 'data/009d'


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def prior_files(folder):
    """Reuse validated exports or regenerate them in isolation on a clean checkout."""
    pinned = first.ref.read_json(third.REPORT / 'results.json')
    for directory, names in ((first.REPORT, ['batch01.csv']),
                             (second.REPORT, ['batch02.csv', 'ownership.csv']),
                             (third.REPORT, ['batch03.csv', 'ownership03.csv', 'protocol.md'])):
        for name in names:
            if sha(directory / name) != pinned['inputs'][name]:
                raise ValueError('Previous input changed ' + name)
    if not all((folder / (k+'.jsonl')).exists() for k in ('ledger', 'train')):
        with TemporaryDirectory() as tmp:
            if third.run(Path(tmp)) != pinned:
                raise ValueError('Failed to reproduce 009C')
            return prior_files(Path(tmp))
    for key in ('ledger', 'train'):
        if sha(folder / (key+'.jsonl')) != pinned['local_sha256'][key]:
            raise ValueError('Unexpected previous ' + key)
    return read_lines(folder / 'train.jsonl'), read_lines(folder / 'ledger.jsonl')


def screening_history(history):
    """Include programme owners visible only in earlier document provenance."""
    result = []
    for r in history:
        if r['id'] in ('b2P22', 'b2P23'):
            if not first.document(r['url']).startswith('ecopneus.it/'):
                raise ValueError('Unexpected Tyrefield source')
            r = dict(r, other_parties='Ecopneus')
        result.append(r)
    return result


def split(fresh, history, projects, owners):
    if {r['id'] for r in fresh} & {r['id'] for r in history}:
        raise ValueError('Reused historical record ID')
    rows, eligible = first.review(second.add_groups(fresh, owners),
                                  second.add_groups(screening_history(history), owners), projects)
    documents = {r['id']: first.document(r['url']) for r in rows}
    group_docs = defaultdict(set)
    for q in eligible:
        group_docs[q['component']].update(documents[i] for i in q['records'])
    reserved = {group for group, docs in group_docs.items()
                if int(hashlib.sha256(min(docs).encode()).hexdigest(), 16) % 5 == 0}
    train = [q for q in eligible if q['component'] not in reserved]
    test = [q for q in eligible if q['component'] in reserved]
    held_ids = {i for q in test for i in q['records']}
    for r in rows:
        if r['id'] in held_ids:
            r['status'] = 'reserved'
    return rows, train, test


def run(folder=LOCAL):
    before, ledger = prior_files(third.LOCAL)
    _, history, projects, cohorts = first.inventory()
    history += ledger
    owners = [second.REPORT / 'ownership.csv', third.REPORT / 'ownership03.csv']
    batch = REPORT / 'batch04.csv'
    fresh = second.read(batch)
    decisions, extra, reserve = split(fresh, history, projects,
                                      [r for p in owners for r in second.read(p)])
    after = before + extra
    all_questions = after + reserve
    if len({(r['project'], r['material']) for r in all_questions}) != len(all_questions):
        raise ValueError('Repeated question')
    if {r['component'] for r in after} & {r['component'] for r in reserve}:
        raise ValueError('Reserve leakage')
    folder.mkdir(parents=True, exist_ok=True)
    files = dict(previous=before, ledger=ledger+decisions, batch04=decisions,
                 accepted=extra, train=after, reserve=reserve,
                 excluded=[r for r in decisions if r['status'] in ('overlap', 'excluded')],
                 review=[r for r in decisions if r['status'] == 'review'])
    hashes = {k: first.prep.source.export(folder, k, rows) for k, rows in files.items()}
    start, end = second.support(before), second.support(after)
    counts = Counter(r['status'] for r in decisions)
    usable = extra + reserve
    links = first.counts(usable).total()
    return dict(inputs={p.name: sha(p) for p in (third.REPORT / 'results.json', batch,
                                                  REPORT / 'protocol.md', *owners)},
                historical_records=len(history), evaluation={k: len(v) for k, v in cohorts.items()},
                evaluation_total=sum(map(len, cohorts.values())),
                raw_rows=len(fresh), repeated_ids=len(fresh)-len(decisions),
                source_documents=len({first.document(r['url']) for r in decisions}),
                dispositions=dict(sorted(counts.items())),
                duplicate_links=counts['accepted']+counts['reserved']-links,
                additional_destinations=links-len(usable),
                accepted_projects=len({q['project'] for q in extra}),
                accepted_documents=len({first.document(r['url']) for r in decisions
                                        if r['status'] == 'accepted'}),
                baseline=first.summary(before), additions=first.summary(extra),
                reserve=first.summary(reserve), combined=first.summary(after),
                reinforced_projects=[a for a in start if start[a]['projects'] == 1
                                     and end[a]['projects'] > 1],
                new_activities=sorted(end.keys()-start.keys()),
                coverage={a: dict(before=start.get(a, dict(examples=0, projects=0, groups=0)),
                                  after=end[a]) for a in end}, local_sha256=hashes)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
