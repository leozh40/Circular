"""Replay the third reviewed batch against the frozen 009B training bank."""
import json

from scripts import expand009b as second
from scripts.sources007b import ROOT, sha

first = second.first
REPORT = ROOT / 'experiments/009c_expansion'
LOCAL = ROOT / 'data/009c'


def run(folder=LOCAL):
    baseline, history, projects, cohorts = first.inventory()
    batches = (first.REPORT / 'batch01.csv', second.REPORT / 'batch02.csv')
    owners = second.REPORT / 'ownership.csv'
    aliases = REPORT / 'ownership03.csv'
    batch = REPORT / 'batch03.csv'
    prior = first.ref.read_json(second.REPORT / 'results.json')
    for path in (*batches, owners, second.REPORT / 'protocol.md'):
        if sha(path) != prior['inputs'][path.name]:
            raise ValueError('Previous input changed ' + path.name)
    groups = second.read(owners)
    older, later = map(second.read, batches)
    fresh = second.read(batch)
    previous, extra, decisions, ledger = second.merge(
        second.add_groups(older + later, groups), fresh, second.add_groups(history, groups),
        projects, groups + second.read(aliases))
    # The pooled review sorts by project. Restore the append order of the frozen bank.
    ids = {r['id'] for r in older}
    before = baseline + sorted(previous, key=lambda q: ids.isdisjoint(q['records']))
    return second.snapshot(folder, before, extra, ledger, fresh, decisions, history, cohorts,
                           prior, batch, (*batches, owners, aliases, batch, REPORT / 'protocol.md'))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
