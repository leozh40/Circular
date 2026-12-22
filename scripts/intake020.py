"""Append public cases to a separate research snapshot. Never fit the live ranker."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree

from scripts import grow017 as growth
from scripts.grow017 import ROOT, base, collect, data, sha

REPORT = ROOT / 'experiments/020_intake'
INPUTS = [REPORT / (name + '.csv') for name in ('america', 'asia', 'europe')]
LOCAL = ROOT / 'data/020'
LOCK = 'c707a24b33186c1b13e2125ce69008c08b60ad7dac882f81a98edd824e6c6906'


def load(snapshot):
    lock = growth.B / 'results.json'
    if sha(lock) != LOCK:
        raise ValueError('Changed 017B manifest')
    expected = json.loads(lock.read_text())
    for name in ('train', 'ledger'):
        if sha(snapshot / (name + '.jsonl')) != expected['local_sha256'][name]:
            raise ValueError('Changed 017B ' + name)
    bank, ledger = [data.rows(snapshot / (name + '.jsonl')) for name in ('train', 'ledger')]
    old, decisions, history, projects = collect.history()
    if old != bank[:len(old)] or decisions != ledger[:len(decisions)]:
        raise ValueError('Historical prefix changed')
    return bank, ledger, history + ledger[len(decisions):], projects


def support_delta(before, after):
    left, right = map(base.second.support, (before, after))
    changes = {a: [c['groups'], right[a]['groups']] for a, c in left.items()
               if right[a]['groups'] != c['groups']}
    if any(b < a for a, b in changes.values()):
        raise ValueError('Lost prior support')
    return dict(changes=changes,
                one_or_two_before=sum(c['groups'] <= 2 for c in left.values()),
                one_or_two_after_original=sum(right[a]['groups'] <= 2 for a in left),
                one_or_two_after_all=sum(c['groups'] <= 2 for c in right.values()))


def build(snapshot, folder):
    bank, ledger, prior, projects = load(snapshot)
    fresh = [row for p in INPUTS for row in base.second.read(p)]
    if not fresh or len({r['id'] for r in fresh}) != len(fresh):
        raise ValueError('Missing cases or duplicate IDs')
    audit, (combined, decisions, _, _) = growth.snapshot(
        bank, ledger, prior, projects, fresh, folder, [*INPUTS, *collect.OWNERS, growth.B / 'results.json'])
    if combined[:len(bank)] != bank or decisions[:len(ledger)] != ledger:
        raise ValueError('Original bank or decisions changed')
    audit['connected_support'] = support_delta(bank, combined)
    del audit['coverage']
    return audit


def run(snapshot):
    with TemporaryDirectory() as temp:
        result = build(snapshot, Path(temp))
        copytree(temp, LOCAL, dirs_exist_ok=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, default=ROOT / 'data/replay/017b')
    print(json.dumps(run(parser.parse_args().snapshot), indent=2, ensure_ascii=False))
