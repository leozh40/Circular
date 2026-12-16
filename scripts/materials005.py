"""Conservative material identity and broad, descriptive families."""
import re
from scripts.recipient004 import normalize

# Exact decisions only: no substring substitutions in material identities.
ALIASES = {
    'co2': 'carbon dioxide', 'naoh': 'sodium hydroxide',
    'caustic soda': 'sodium hydroxide', 'hcl': 'hydrochloric acid', 'ammonium sulphate': 'ammonium sulfate',
    'sulphuric acid': 'sulfuric acid', 'sulphur': 'sulfur',
    'scrap metal': 'metal scrap', 'waste water': 'wastewater',
}
# Preserve qualifiers or correct clear vector-source mistranscriptions.
RAW_OVERRIDES = {
    'blast furnace sand': 'blast furnace sand',
    'hot sea water': 'hot sea water',
    'imported aluminum scrap': 'imported aluminum scrap',
    'new lead scrap': 'new lead scrap',
    'phosphogypsum (wet)': 'wet phosphogypsum',
    'kiln gas(so2)': 'kiln gas (sulfur dioxide)',
    'rubble scraps': 'rubble scraps',
    'waste hcl(le)': 'waste hydrochloric acid',
    'waste vitriol': 'waste vitriol',
    'waste paper carton': 'waste paper carton',
    'yeast slurry': 'yeast slurry',
    'fibre muds': 'fibre muds',
    'coal mine fillings': 'coal mine fillings',
}
FAMILIES = (
    ('batteries', r'\b(batteries|battery)\b'),
    ('sludge', r'\b(sludge|mud|muds)\b'),
    ('mineral', r'\b(ash|slag|gypsum|phosphogypsum|sand|soil|soils|silica|alumina|carbonate|rubble)\b'),
    ('energy', r'\b(energy|heat|steam)\b'),
    ('process gas', r'\b(flue gas|kiln gas)\b'),
    ('water', r'\b(water|wastewater|effluent|sewage|condensate)\b'),
    ('chemicals', r'\b(acid|sulfate|sulphate|hydroxide|hypochlorite|sulfur|sulphur|solvent|carbon|hydrogen|nitrogen|fertilizer)\b'),
    ('metal', r'\b(metal|aluminum|aluminium|steel|lead|galvanized)\b'),
    ('plastic and rubber', r'\b(plastic|plastics|polystyrene|rubber)\b'),
    ('biomass', r'\b(wood|hardwood|softwood|timber|sawdust|bark|bagasse|biomass|straw|pith|food|grain|yeast|mycelium|fermentation|flax|stillage)\b'),
    ('oil and fuel', r'\b(oil|oils|diesel|coal|fuel|gas)\b'),
)

def material(row):
    raw = normalize(row.get('Transaction') or '')
    vector = normalize(row.get('Transaction_word_vector_term') or '')
    if raw in RAW_OVERRIDES:
        name, reason = RAW_OVERRIDES[raw], 'raw override: preserve source detail or correct vector'
    else:
        name = vector or raw
        reason = 'vector term' if vector else 'raw fallback' if raw else 'missing material'
        if name in ALIASES:
            name, reason = ALIASES[name], 'explicit alias'
    family = next((family for family, pattern in FAMILIES if re.search(pattern, name)), 'other')
    return name, family, reason
