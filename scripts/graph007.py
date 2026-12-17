"""Trace a candidate activity through the input and process of a cited exchange."""
from collections import defaultdict
from dataclasses import asdict, dataclass
import re

from scripts.transfer006 import canonical, normalize


# Hand annotations of routes in the locked 006 and 006D training case files.
# Forms describe an analogy with that example, never an acceptance specification.
PROCESSES = {
    'ef01': 'mould grain with recovered plastic',
    'ef02': 'extract citrus ingredients',
    'ef04': 'brew with surplus bread',
    'ef05': 'brew with broken biscuits',
    'ef06': 'brew with surplus bread',
    'ei01': 'remelt flat glass',
    'ei02': 'process wood for board',
    'ei03': 'convert refinery sulfur to acid',
    'ei04': 'grind gypsum for board',
    'ei05': 'reprocess stone wool',
    'ei06': 'regenerate nylon 6',
    'ei07': 'wash and granulate film',
    'ei08': 'stabilise a road layer with ash',
    'ei09': 'use sand as fill',
    'd01': 'digest market residues',
    'd02': 'blend digestate for composting',
    'd03': 'incorporate wood ash in clay',
    'd04': 'use charred wood as kiln fuel',
    'd05': 'mould recycled HDPE pellets',
    'd06': 'recover timber for pallets',
    'd07': 'use untreated wood as kiln fuel',
    'd08': 'recover wood for cladding',
}
# Limit conflict claims to specific feedstock routes. An example of a particular
# fuel or additive does not define what an entire industry can consume.
NARROW = {'ei01', 'ei02', 'ei04', 'ei05', 'd06', 'd08'}
FAMILIES = {
    'wood': r'wood(?:en)?|timber|hardwood|softwood|lumber|sawdust|plywood',
    'glass': r'glass|cullet',
    'gypsum': r'gypsum|plasterboard|drywall',
    'stone wool': r'stone wool|rock wool|rockwool',
    'polymer': r'plastics?|hdpe|ldpe|pet|pvc|polyethylene|polypropylene|nylon',
    'sulfur': r'sulfur|sulphur',
    'food': r'food|fruits?|vegetables?|bread|biscuits?|grain|citrus|orange|lemon|bakery',
    'sand': r'sand',
    'digestate': r'digestate',
    'metal': r'steel|aluminium|aluminum|metal|copper|iron',
    'paper': r'paper|cardboard|cartons?',
    'textile': r'textiles?|cotton|clothes|garments?',
}


def profile(text):
    name = canonical(text)
    has = lambda pat: bool(re.search(r'\b(?:' + pat + r')\b', name))
    if has(r'mixed|composite|painted|treated|contaminated|coated|laminated|and other'):
        return 'unknown', 'unknown'
    if has(r'ash|ashes'):
        return 'ash', 'wood ash' if has(FAMILIES['wood']) else 'ash'
    kinds = [family for family, pattern in FAMILIES.items() if has(pattern)]
    if len(kinds) != 1:
        return 'unknown', 'unknown'
    kind, = kinds
    forms = {
        'wood': [('char', 'charred|charcoal'), ('particles', 'sawdust|chips|shavings|dust'),
                 ('solid', 'pallets?|offcuts?|lumber|boards?|timber|construction wood'),
                 ('untreated', 'untreated')],
        'food': [('spent grain', 'spent grain'), ('baked', 'bread|biscuits?|bakery'),
                 ('peel', 'peels?|rinds?'), ('produce', 'fruits?|vegetables?')],
        'polymer': [('nylon 6', 'nylon 6'), ('film', 'film'), ('pellets', 'hdpe pellets')],
        'glass': [('flat', 'flat|window|sheet'), ('container', 'bottles?|jars?')],
    }
    for form, pattern in forms.get(kind, []):
        if has(pattern):
            return kind, form
    return kind, 'unspecified'


@dataclass(frozen=True)
class Route:
    case: str
    material: str
    family: str
    form: str
    process: str
    output: str
    activity: str
    url: str

    def assess(self, family, form):
        if family == 'unknown':
            return 'unknown'
        if family != self.family:
            return 'conflict' if self.case in NARROW else 'unknown'
        if self.case == 'ei02':
            return 'conflict' if form == 'char' else 'supported'
        if self.case in {'d06', 'd08'} and form in {'particles', 'char'}:
            return 'conflict'
        if self.family == 'ash' and self.form == 'ash':
            return 'supported'
        if self.form == form and (form != 'unspecified' or family in
                                  {'gypsum', 'stone wool', 'sand', 'sulfur', 'digestate'}):
            return 'supported'
        return 'unknown'


class Graph:
    def __init__(self, cases):
        self.paths = defaultdict(list)
        seen = set()
        for r in cases:
            key = r['id']
            if key in seen or key not in PROCESSES or r['country'] == 'JP':
                raise ValueError('Invalid route or test case in graph')
            seen.add(key)
            family, form = profile(r['material'])
            if family == 'unknown':
                raise ValueError(f'Unclassified training route {key}')
            route = Route(key, r['material'], family, form, PROCESSES[key],
                          r['output'], normalize(r['activity']), r['url'])
            self.paths[route.activity].append(route)

    def explain(self, text, label):
        kind, form = profile(text)
        edges = self.paths.get(label, ())
        verdicts = [(r.assess(kind, form), r) for r in edges]
        status = 'unknown'
        if any(v == 'supported' for v, _ in verdicts):
            status = 'supported'
        elif verdicts and all(v == 'conflict' for v, _ in verdicts):
            status = 'conflict'
        return {'activity': label, 'status': status,
                'evidence': [asdict(r) for v, r in verdicts if v == status and v != 'unknown']}

    def shortlist(self, text, ranking):
        pool = [self.explain(text, label) for label in ranking[:10]]
        priority = {'supported': 0, 'unknown': 1, 'conflict': 2}
        return sorted(pool, key=lambda r: priority[r['status']])[:5]
