"""Conservative query rewriting anchored to the 008 training vocabulary."""
import re
import unicodedata

# Author-supplied spelling and terminology decisions. Each replacement must
# occur in a training material. Never substitute an activity or use scores.
TERMS = {
    'aluminium': 'aluminum', 'sulphur': 'sulfur', 'sulphate': 'sulfate',
    'fertiliser': 'fertilizer', 'fibre': 'fiber', 'fibres': 'fiber',
    'timber': 'wood', 'wooden': 'wood', 'woodchips': 'wood chips',
    'wood chip': 'wood chips', 'saw dust': 'sawdust',
    'tarps': 'tarpaulins', 'tarpaulin': 'tarpaulins',
    'high density polyethylene': 'hdpe', 'polyvinyl chloride': 'pvc',
    'polyvinylchloride': 'pvc',
    'carbon dioxide gas': 'carbon dioxide', 'co2': 'carbon dioxide',
    'naoh': 'sodium hydroxide', 'hcl': 'hydrochloric acid',
    'fgd gypsum': 'flue gas desulfurization gypsum',
    'blastfurnace slag': 'blast furnace slag', 'flyash': 'fly ash',
    'steelmaking slag': 'steel making slag', 'steel scrap metal': 'steel scrap',
    'scrap steel': 'steel scrap', 'scrap metal': 'metal scrap',
    'scrap aluminum': 'aluminum scrap', 'waste water': 'wastewater',
    'brewers spent grains': 'brewers spent grain', 'brewer spent grain': 'brewers spent grain',
    'brewer spent grains': 'brewers spent grain', 'spent brewers grain': 'brewers spent grain',
    'spent brewery grain': 'brewers spent grain', 'spent brewery grains': 'brewers spent grain',
    'used coffee grounds': 'spent coffee grounds', 'waste coffee grounds': 'spent coffee grounds',
    'food scraps': 'food waste', 'wasted food': 'food waste',
    'excess bread': 'surplus bread', 'used foundry sand': 'spent foundry sand',
    'plastic scrap': 'scrap plastic', 'textile scraps': 'textile waste',
    'waste textiles': 'textile waste', 'used solvents': 'spent solvents',
}
# Limit acronym expansions with multiple common meanings to whole inputs.
WHOLE = {'bsg': 'brewers spent grain', 'bfs': 'blast furnace slag'}


def clean(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    text = re.sub(r"\bbrewer['’]s\b|\bbrewers['’]", 'brewers', text)
    text = re.sub(r'(?<=[a-z])[-‐‑–_](?=[a-z])', ' ', text)
    return ' '.join(text.split())


class Normalizer:
    def __init__(self, names, views):
        self.names = set(names)
        if not self.names or '' in self.names:
            raise ValueError('Missing material names')
        self.aliases = {}
        for v in views:
            if not v['synthetic']:
                continue
            key, name = clean(v['text']), v['material']
            if (not key or name not in self.names or key in self.names - {name}
                    or self.aliases.setdefault(key, name) != name):
                raise ValueError('Unanchored or ambiguous alias')
        self.whole = {k: v for k, v in WHOLE.items() if v in self.names}
        phrases = set()
        for name in self.names:
            words = name.split()
            for i in range(len(words)):
                for j in range(i + 1, len(words) + 1):
                    phrases.add(' '.join(words[i:j]))
        self.rules = {k: v for k, v in TERMS.items() if v in phrases}
        keys = sorted(self.rules, key=lambda k: (-len(k), k))
        self.pattern = re.compile(r'(?<!\w)(?:' + '|'.join(map(re.escape, keys)) + r')(?!\w)') if keys else None

    def __call__(self, text):
        name = ' '.join(text.casefold().split())
        if not name:
            raise ValueError('Empty material')
        if name in self.names:
            return name
        name = clean(name)
        for _ in range(5):
            if name in self.names:
                return name
            if name in self.aliases:
                return self.aliases[name]
            if name in self.whole:
                return self.whole[name]
            revised = self.pattern.sub(lambda m: self.rules[m[0]], name) if self.pattern else name
            if revised == name:
                return name
            name = revised
        raise ValueError('Material rewrite did not converge')
