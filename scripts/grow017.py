"""Append reviewed batches without changing any prior decisions or evaluation sets."""
import argparse
import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from scripts import check017, collect016 as collect, enrich016 as data
from scripts.sources007b import ROOT, sha

base = collect.base
A = ROOT / 'experiments/017a_growth'
B = ROOT / 'experiments/017b_growth'
# The listings state a recovered percentage for the whole product. They
# name the finished material but do not identify the recovered constituent.
PRODUCT_ONLY = frozenset({'apc0128', 'apc0168', 'apc0185', 'apc0497', 'apc0993'})


def snapshot(bank, ledger, prior, projects, fresh, folder, inputs):
    decisions, extra, reserve = collect.screen(fresh, prior, projects)
    combined = bank + extra
    if len({(r['project'], r['material']) for r in combined + reserve}) != len(combined + reserve):
        raise ValueError('Repeated project and material')
    if {r['component'] for r in combined} & {r['component'] for r in reserve}:
        raise ValueError('Reserved component in training')
    if {r['component'] for r in bank} & {r['component'] for r in extra}:
        raise ValueError('Existing component changed')
    start, end = map(base.second.support, (bank, combined))
    ledger = ledger + decisions
    folder.mkdir(parents=True, exist_ok=True)
    files = dict(train=combined, ledger=ledger, additions=extra, new_reserve=reserve)
    audit = dict(inputs={p.name: sha(p) for p in inputs}, history=len(prior),
                 **collect.stats(fresh, decisions, extra, reserve),
                 baseline=base.first.summary(bank), combined=base.first.summary(combined),
                 projects=len({q['project'] for q in combined}),
                 new_activities=sorted(end.keys() - start.keys()),
                 reinforced=sorted(k for k in start if start[k]['projects'] == 1
                                   and end[k]['projects'] > 1),
                 one_project=sum(n['projects'] == 1 for n in end.values()),
                 coverage=end, profile=data.profile(combined, ledger, folder),
                 local_sha256={k: data.write(folder, k, v) for k, v in files.items()})
    return audit, (combined, ledger, prior + decisions, projects)


def build(stage, folder):
    history = collect.history()
    paths = [A / 'sol.csv', A / 'terra.csv']
    fresh = list(collect.preview()) + [r for p in paths for r in base.second.read(p)]
    audit, history = snapshot(*history, fresh, folder / '017a',
                              [collect.PREVIEW, *paths, *collect.OWNERS, data.LOCK])
    lock = A / 'screen.json'
    for k, expected in json.loads(lock.read_text()).items():
        if audit[k] != expected:
            raise ValueError('017A screen changed: ' + k)
    if stage == '017a':
        return audit
    if stage != '017b':
        raise ValueError('Unknown batch')
    paths = [B / 'europe.csv', B / 'fibre_food.csv', B / 'survey.csv']
    fresh = [r for p in paths for r in base.second.read(p)]
    checks = check017.run()
    if checks != json.loads((B / 'preflight.json').read_text()):
        raise ValueError('017B preflight changed')
    # A preliminary collision must never silently pass a more specific matcher.
    # Preserve the source rows and withhold these reports even if aliases change.
    if not PRODUCT_ONLY.issubset({r['id'] for r in fresh if r['evidence_type'] == 'reported'}):
        raise ValueError('Recheck survey evidence decisions')
    flagged = set(checks['matches']) | PRODUCT_ONLY
    fresh = [dict(r, evidence_type='uncertain') if r['id'] in flagged else r for r in fresh]
    result, _ = snapshot(*history, fresh, folder / '017b',
                         [lock, *paths, *collect.OWNERS, B / 'preflight.json'])
    result['product_only_review'] = sorted(PRODUCT_ONLY)
    result['previous_inputs'] = audit['inputs']
    result['previous_exports'] = audit['local_sha256']
    return result


def run(stage, folder):
    # Recover and check the whole 017A screen before publishing any local output.
    with TemporaryDirectory() as temp:
        result = build(stage, Path(temp))
        for name in (['017a', '017b'] if stage == '017b' else ['017a']):
            copytree(Path(temp) / name, folder / name, dirs_exist_ok=True)
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['017a', '017b'])
    parser.add_argument('--output', type=Path, default=ROOT / 'data')
    args = parser.parse_args()
    print(json.dumps(run(args.stage, args.output), indent=2, ensure_ascii=False))
