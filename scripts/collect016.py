"""016C. Normalize reviewed evidence, link sources and quarantine collisions."""
from collections import Counter
import csv
import json
import re

from scripts import enrich016 as data
from scripts import expand009d as base
from scripts.sources007b import ROOT, sha

REPORT = ROOT / 'experiments/016c_collection'
PREVIEW = REPORT / 'evidence.tsv'
OWNERS = [base.second.REPORT / 'ownership.csv', base.third.REPORT / 'ownership03.csv']
TYPES = dict(feedstock='reported', reuse='reported', processing='reported',
             research='research', uncertain='uncertain', shipment='shipment',
             planned='hypothetical', prevention='hypothetical', fuel='uncertain')


def preview(path=PREVIEW):
    if sha(path) != '1f9c8abb20f5754fd0bc310d5e8d6fa6d5ce6c7ca9eb7ffcecfcd1770473d7c0':
        raise ValueError('Changed 009A candidate archive')
    with path.open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            key = r['id']
            out = {k: r[k] for k in ('id', 'project', 'supplier', 'recipient', 'original',
                                     'material', 'activity', 'locator', 'url')}
            out.update(evidence_type=TYPES[r['role']], note=r['evidence'], other_parties=r['linked'])
            if key in {'a006', 'a007', 'a048', 'a069'}:
                out['evidence_type'] = 'uncertain'
            if key == 'a067':
                out.update(activity='fertilizer production', locator='CSUN, post-consumer scraps',
                           note='Local processing of the post-consumer fraction produces fertilizer.')
            if key == 'a083':
                out.update(locator='Page 3, remanufacture', url=r['url'].replace('#page=2', '#page=3'))
            yield out


def history():
    _, prior, projects, cohorts = base.first.inventory()
    if sum(map(len, cohorts.values())) != 180:
        raise ValueError('Historical cohorts changed')
    # The reserve is fingerprinted as bytes only. The history includes *all*
    # ledger decisions. Only identifiers are used for matching, never for features.
    data.pinned('reserve')
    bank = data.rows(data.pinned('train'))
    ledger = data.rows(data.pinned('ledger'))
    return bank, ledger, prior + ledger, projects


def screen(raw, earlier, projects):
    for r in raw:
        base.first.validate(r)
        if re.search(r'\b(?:intended for|made into|sent to|to produce|to make|destined for|used by)\b',
                     r['material'], re.I):
            raise ValueError('Destination language in material ' + r['id'])
    ownership = [r for p in OWNERS for r in base.second.read(p)]
    decisions, train, reserve = base.split(raw, earlier, projects, ownership)
    if {r['component'] for r in train} & {r['component'] for r in reserve}:
        raise ValueError('Split leakage')
    return decisions, train, reserve


def stats(raw, decisions, train, reserve):
    return dict(raw=len(raw), repeated_ids=len(raw)-len(decisions),
                documents=len({base.first.document(r['url']) for r in decisions}),
                dispositions=dict(sorted(Counter(r['status'] for r in decisions).items())),
                train=base.first.summary(train), additional_reserve=len(reserve),
                reserve_groups=len({r['component'] for r in reserve}))


def run():
    _, _, prior, projects = history()
    raw = list(preview())
    return dict(preview_sha256=sha(PREVIEW), history=len(prior),
                **stats(raw, *screen(raw, prior, projects)))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
