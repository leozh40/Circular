"""One-time fit and offline prediction for the 017B activity bank."""
import argparse
import json
from pathlib import Path
import tempfile
from functools import lru_cache

import torch

from scripts import material016, ranker008 as rank, transfer006 as ref
from scripts.evaluate013 import material_bank
from scripts.encode003 import file_sha256

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'data/019/predictor.pt'
TRAIN = 'd729a19cd58f5a452a351a55e254c2c22ab40245c5affbe6760c86182b5a60b6'
NOTICE = 'Historical leads only. Confirm suitability, quantity and recipient acceptance.'


def encoder():
    if ref.checkpoint_fingerprints(ref.ENCODER) != ref.read_json(
            ROOT / 'experiments/005_quality/results.json')['encoder']:
        raise ValueError('MiniLM checkpoint differs from the verified local copy.')
    return ref.load_encoder(ref.ENCODER)


def fit(bank, groups, activities):
    """Fit only the five neural scorers used by the 018A text ensemble."""
    names = [name for _, name in bank['training_keys']]
    values, available = rank.features(names, bank['semantic_train'], bank, activities, groups)
    x, mask, y, centre, scale = rank.training_pairs(values, available, bank['semantic_targets'])
    states = []
    with torch.random.fork_rng(devices=[]):
        for seed in rank.SEEDS:
            torch.manual_seed(seed)
            net = rank.network('neural')
            optimizer = torch.optim.AdamW(net.parameters(), lr=.02, weight_decay=.01)
            for _ in range(100):
                optimizer.zero_grad(set_to_none=True)
                loss = rank.loss(net(x).squeeze(-1), mask, y)
                if not torch.isfinite(loss):
                    raise ValueError('Nonfinite training loss')
                loss.backward()
                optimizer.step()
            states.append(net.state_dict())
    return dict(models={'neural': states}, centre=centre, scale=scale,
                seeds=rank.SEEDS, features=rank.FEATURES, activity_vectors=activities)


def build(folder):
    source = folder / 'train.jsonl'
    if file_sha256(source) != TRAIN:
        raise ValueError('Expected the verified 017B training export.')
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    names = {r['material'] for r in rows} | {a for r in rows for a in r['activities']}
    vectors = ref.embed(names, *encoder())
    bank, groups = material_bank(rows, vectors)
    fitted = fit(bank, groups, torch.stack([vectors[a] for a in bank['labels']]))
    # No project names are needed for serving. Preserve only group equivalence.
    ids = {group: i for i, group in enumerate(dict.fromkeys(groups))}
    bank['training_keys'] = [(ids[group], name) for group, (_, name)
                             in zip(groups, bank['training_keys'], strict=True)]
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CACHE.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        torch.save(dict(version=1, train=TRAIN, bank=bank, fitted=fitted), temp)
        temp.replace(CACHE)
    finally:
        temp.unlink(missing_ok=True)


def clean_key(text):
    return ' '.join(text.casefold().split())


def clean(text):
    if any(not c.isprintable() and not c.isspace() for c in text):
        raise ValueError('Please use plain text.')
    name = clean_key(text)
    if not any(c.isalpha() for c in name) or len(name) > 160:
        raise ValueError('Enter a material name or description up to 160 characters.')
    return name


GENERIC = set("""
    a an and as at by for from in of on or the to with without after before into
    waste scrap scraps surplus discarded spent old used unused recovered material materials
    mixed industrial post pre consumer production processing residue residues residual
    wet dry dried clean contaminated untreated treated recycled damaged broken end life
    offcuts offcut cuttings pieces small large empty clear new solid liquid
""".split())


@lru_cache(maxsize=1024)
def descriptors(text):
    return rank.tokens(text) - GENERIC, material016.classify(text)[0]


def evidence(name, example):
    """Conservative display rule only. Never assign an acceptance probability."""
    if name == clean_key(example):
        return 'same description'
    words, left = descriptors(name)
    other, right = descriptors(example)
    for field in ('family', 'composition'):
        if left[field] and right[field] and set(left[field]).isdisjoint(right[field]):
            return None
    if words & other:
        return 'shared wording'
    if set(left['composition']) & set(right['composition']):
        return 'shared composition'
    return None


def explain(bank, name, vector, predictions):
    keys = bank['training_keys']
    labels = bank['labels']
    targets = bank['semantic_targets'].bool()
    direct = {}
    for i, (group, material) in enumerate(keys):
        if clean_key(material) == name:
            for j in targets[i].nonzero().flatten().tolist():
                direct.setdefault(labels[j], set()).add(group)
    similarity = bank['semantic_train'] @ vector
    suggestions, speculative = [], []
    for position, label in enumerate(predictions, 1):
        support = targets[:, labels.index(label)]
        best = int(similarity.masked_fill(~support, -torch.inf).argmax())
        example = name if label in direct else keys[best][1]
        reason = evidence(name, example)
        section = suggestions if reason else speculative
        section.append(dict(activity=label, example=example, evidence=reason,
                            model_rank=position, exact_groups=len(direct.get(label, ()))))
    return dict(material=name, suggestions=suggestions, speculative=speculative,
                recorded={a: len(direct[a]) for a in sorted(direct)}, notice=NOTICE)


class Predictor:
    def __init__(self):
        if not CACHE.is_file():
            raise FileNotFoundError('Build the local model first with scripts.predict019 --build.')
        state = torch.load(CACHE, map_location='cpu', weights_only=True)
        if state['version'] != 1 or state['train'] != TRAIN:
            raise ValueError('Unexpected model version or training data. Rebuild the model.')
        self.bank, self.fitted = state['bank'], state['fitted']
        self.encoder = encoder()
        self.known = {m: v for (_, m), v in zip(self.bank['training_keys'],
                                                 self.bank['semantic_train'], strict=True)}

    def rank(self, text):
        name = clean(text)
        v = self.known.get(name)
        if v is None:
            v = ref.embed([name], *self.encoder)[name]
        top = rank.predict([name], v[None], self.bank, self.fitted)['neural'][0]
        return name, v, top

    def predict(self, text):
        return explain(self.bank, *self.rank(text))


def render(result):
    lines = ['', '  ' + result['material'].upper(), '']
    shown = set()
    for item in result['suggestions']:
        title = item['activity']
        shown.add(title)
        n = item['exact_groups']
        note = (f'Same description in {n} project group' + ('s' if n > 1 else '')
                if n else f"Based on {item['example']} ({item['evidence']})")
        lines.extend([f"  {item['model_rank']}. {title}", '     ' + note])
    if not shown:
        lines.append('  No clear supporting example in the top five. Try the base material.')
    if result['speculative']:
        lines.append('  Type + to inspect the remaining ranks with weak evidence.')
    extra = [a for a in result['recorded'] if a not in shown]
    if extra:
        lines.extend(['', '  Other recorded uses for this description', '  ' + ', '.join(extra)])
    return '\n'.join([*lines, '', '  ' + result['notice'], ''])


def interactive(predictor):
    print('\n  CIRCULAR    /    Material search   ·   Local preview')
    print('  Try spent coffee grounds or clear PET bottle flakes. Enter a blank line to exit.')
    result = None
    while True:
        try:
            text = input('\n  Material  > ').strip()
            if not text:
                break
            if text == '+':
                if result and result['speculative']:
                    print('  Weak evidence. Check for unrelated materials before pursuing these leads.')
                    for item in result['speculative']:
                        print(f"  {item['model_rank']}. {item['activity']}  /  {item['example']}")
                else:
                    print('  No additional ranks to show.')
                continue
            result = None
            result = predictor.predict(text)
            print(render(result))
        except ValueError as error:
            print('  ' + str(error))
        except (EOFError, KeyboardInterrupt):
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, metavar='SNAPSHOT')
    parser.add_argument('material', nargs='*')
    args = parser.parse_args()
    try:
        if args.build:
            build(args.build)
        if args.material:
            print(json.dumps(Predictor().predict(' '.join(args.material)), indent=2))
        elif not args.build:
            interactive(Predictor())
    except (ValueError, FileNotFoundError) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
