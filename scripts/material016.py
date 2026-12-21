"""016A. Supplier-side vocabulary. Only accepts a single material description."""
import re

# Entries describe the supplied stream, not every word in its origin story.
RULES = {
    'family': {
        'wood': r'wood(?:en|chip|fibre)?|hardwood|softwood|rubberwood|brushwood|timbers?|pine|oak|douglas fir|(?<!plastic )lumber|tree waste|plywood|sawdust|bark|branches|logs',
        'polymer': r'plastics?|hdpe|ldpe|pet|pvc|polystyrene|polypropylene|polyethylene|polyester|nylon|neoprene|rubber|tyres?|tires?',
        'textile': r'textiles?|clothing|garments?|denim|jeans|fabric|cotton|linen|viscose|silk|felt|yarn|sailcloth|carpet(?:ing)?|(?<!stone )wool',
        'paper': r'paper|cardboard|newspapers?|pamphlets?|carton(?:s)?',
        'glass': r'glass(?:es)?|cullet',
        'metal': r'steel|ferrous metal|metal scrap|alumini?um(?! sulfate| oxide| salt)|iron sheets|magnesium|zinc|gold|silver(?! skin)|superalloy|lead scrap',
        'mineral': r'concrete|gypsum|plasterboard|bricks?|asphalt|porcelain|ceramic|granite|clay|earthenware|cement|stone wool|sand|phosphogypsum|coal gangue',
        'process_residue': r'ash|slags?|sludge|biosolids|(?:red|green|filter) mud|fibre muds|black liquor|air pollution control residues',
        'organic': (r'food|fruit|vegetables?|coffee|tea|chai|yeast|molasses|whey|grain[s]?|straw|husks?|'
                    r'bread|dough|bakery|cake|chocolate|biscuits?|cereal|crisps|sweets|apples?|pears?|'
                    r'mangoes|mushroom|meat|animal|offal|blood|bones|feathers|manure|dung|excreta|'
                    r'citrus|leaves|hay|bagasse|biomass|seaweed|digestate|pomace|cheesemaking|'
                    r'almond|cherry|cocoa|coconut|corn|grape|hazelnut|lavender|olive|limes|onions|'
                    r'sugar|starch|cooking oil|green waste|dairy|banana|hemp|flax|mycelium|lemongrass|'
                    r'pineapple|apricot|argan|oat milk|soy milk|pith|oyster shells|strawberry|stillage|barley|eggshells?|sugarcane|baked goods|organic solids|carrot|shea|tomato|cacao'),
        'chemical': (r'sulfur|solvents?|hydroxide|sulfate|ethylene|propylene|hydrogen|carbonate|'
                     r'carbon dioxide|co2|co₂|(?<!lead )(?<!lead-)acid|fertilizer|paint|pigment|vitriol|activated carbon|alcohol'),
        'oil': r'oil(?! production| pomace| bottles)|lubricants?|hydraulic fluids?',
        'aqueous': r'(?<!coconut )water|wastewater|effluent|sewage|condensate',
        'energy': r'energy|heat|natural gas',
        'electrical': r'batter(?:y|ies)|motherboards?|circuit boards?|electronics?(?! equipment plastic)|electrical equipment',
        'leather': r'leather',
    },
    'composition': {
        'HDPE': r'hdpe|high[- ]density polyethylene', 'LDPE': r'ldpe|low[- ]density polyethylene',
        'PET': r'pet|polyethylene terephthalate', 'PVC': r'pvc|polyvinyl chloride',
        'PP': r'polypropylene', 'PS': r'polystyrene', 'nylon_6': r'nylon[- ]6(?![,.]6)',
        'natural_rubber': r'natural rubber', 'neoprene': r'neoprene', 'polyester': r'polyester',
        'oak': r'oak', 'pine': r'pine', 'douglas_fir': r'douglas fir', 'plywood': r'plywood',
        'hardwood': r'hardwood', 'softwood': r'softwood', 'cotton': r'cotton', 'silk': r'silk',
        'viscose': r'viscose', 'wool': r'(?<!stone )wool', 'hemp': r'hemp',
        'steel': r'(?<!stainless )steel', 'stainless_steel': r'stainless steel',
        'aluminium': r'alumini?um(?! sulfate| oxide| salt)', 'zinc': r'zinc',
        'cobalt': r'cobalt', 'nickel': r'nickel', 'gold': r'gold', 'silver': r'silver(?! skin)',
        'lead_acid': r'lead[- ]acid', 'lithium_ion': r'lithium[- ]ion',
        'CO2': r'carbon dioxide|co2|co₂', 'gypsum': r'gypsum', 'glass': r'glass|cullet',
    },
    'form': {
        'offcuts': r'off[- ]?cuts?', 'chips': r'chips?(?! packet)|chippings|woodchips?', 'shavings': r'shavings',
        'powder': r'powder|dust|sawdust|fines', 'pellets': r'pellets?', 'flakes': r'flakes?',
        'granules': r'granules?|granulate|crumb', 'liquid': r'liquid|molten', 'slurry': r'slurry',
        'sludge': r'sludge', 'pulp': r'pulp', 'film': r'film|wrap(?:ping)?', 'fibre': r'fib(?:re|er)s?',
        'sheet': r'sheets?', 'board': r'(?<!circuit )(?<!chopping )boards?|planks?', 'beam': r'beams?',
        'mesh': r'mesh', 'blocks': r'blocks?|bricks?', 'bottle': r'bottles?(?! caps| flakes)', 'drum': r'drums?',
        'pallet': r'pallets?(?! components| boards| timber| wood| blocks)', 'yarn': r'yarn', 'cullet': r'cullet', 'grounds': r'grounds',
        'shell': r'shells?|husks?', 'peel': r'peels?', 'straw': r'straw', 'rubble': r'rubble',
    },
    'stage': {
        'post_consumer': r'post[- ]?consumer', 'pre_consumer': r'pre[- ]?consumer|post[- ]industrial',
        'production': r'factory|manufacturing|production|processing residue[s]?|off[- ]?cuts?',
        'used': r'used|spent|retired|end[- ]of[- ]life|worn(?: out)?|previously used',
        'surplus': r'surplus|unsold|leftover', 'recovered': r'recovered|reclaimed|salvaged',
        'recycled': r'recycled|reprocessed', 'demolition': r'demolition',
    },
    'treatment': {
        'untreated': r'untreated', 'treated': r'treated', 'painted': r'painted',
        'charred': r'charred', 'uncured': r'uncured', 'vitrified': r'vitrified',
        'shredded': r'shredded', 'crushed': r'crushed', 'chipped': r'chipped',
        'deionized': r'deioni[sz]ed', 'tanned': r'tanned', 'sawn': r'sawn',
    },
    'condition': {
        'damaged': r'broken|damaged|worn out', 'off_spec': r'off-specification|misshapen|rejected',
        'spoiled': r'spoiled', 'wet': r'wet', 'dry': r'dry', 'empty': r'empty',
        'mixed': r'mixed', 'segregated': r'separately collected|source segregated',
    },
    'contamination': {
        'reported_clean': r'clean|uncontaminated', 'reported_contaminated': r'contaminated',
    },
    'prior_use': {
        'packaging': r'packaging|milk jugs|drink bottles|wine bottles|shipping boxes',
        'transport': r'railway|aircraft|vehicle|racing tyres', 'construction': r'construction|scaffold|roofing',
        'fishing': r'fishing', 'apparel': r'clothing|garments?|jeans|shirts?',
        'flooring': r'flooring|carpet(?:ing)?', 'furnishing': r'mattresses|furniture',
    },
}
PATTERNS = [(field, value, re.compile(r'\b(?:' + pattern + r')\b', re.I))
            for field, rules in RULES.items() for value, pattern in rules.items()]
UNCERTAIN = re.compile(r'\b(?:not|no|possibly|may|unknown|without|unconfirmed|suspected|or|non)\b|\?', re.I)
ORIGIN = re.compile(r'\s+(?:from|for|after|into|destined|used by|used in|used to|to produce|to make)\s+', re.I)
RESIDUE = re.compile(r'\b(?:ash|slag[s]?|sludge|wastewater|effluent|waste heat|red mud)\b', re.I)


def classify(text):
    """Return controlled values and auditable literal spans. Empty fields mean unknown."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError('A material description is required')
    features = {key: [] for key in RULES}
    evidence = []
    stream = ORIGIN.split(text, 1)[0]
    if UNCERTAIN.search(stream) or re.search(r'\b(?:free of|free from|unverified|unidentified)\b|-free\b', text, re.I):
        return features, evidence, ['ambiguous wording']
    residue = next(reversed(list(RESIDUE.finditer(stream))), None)
    for field, value, pattern in PATTERNS:
        for match in pattern.finditer(stream):
            if residue and match.end() <= residue.start() and field in ('family', 'composition', 'form'):
                continue
            if value not in features[field]:
                features[field].append(value)
                evidence.append(dict(field=field, value=value, start=match.start(), end=match.end(),
                                     span=match.group()))
    return reconcile(features, evidence)


def reconcile(features, evidence):
    issues = []
    for field, pair in [('treatment', {'treated', 'untreated'}), ('treatment', {'painted', 'untreated'}),
                        ('contamination', {'reported_clean', 'reported_contaminated'}),
                        ('condition', {'wet', 'dry'})]:
        if pair <= set(features[field]):
            issues.append('conflicting ' + field)
            features[field] = []
            evidence = [e for e in evidence if e['field'] != field]
    return features, evidence, issues
