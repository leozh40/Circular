"""Conservative industry proxies for the historical ISDATA recipient labels.

Classification uses only the original proxy term and recipient description.
Groups reflect activity at the granularity the source supports. For example, a
cement mill and a cement plant belong to cement manufacturing, while clinker
production remains distinct from finished cement. An activity-specific original
proxy can support a named recipient, but a proper name alone cannot support a
new activity. A canonical label does not establish industrial feasibility.
"""

from scripts.recipient004 import normalize


# Keep the original granularity when the term describes a recognizable industry
# or activity with no equivalent in the source. No external company lookup is used.
_KEPT = (
    "agriculture",
    "alkali recovery",
    "alumina production",
    "animal feed",
    "asphalt plant",
    "biogas production",
    "bulk handling",
    "cement production",
    "clinker production",
    "coal fired power plant",
    "coal gasification plant",
    "coal mining",
    "cogeneration plant",
    "compound fertilizer",
    "district heating",
    "fertilizer production",
    "fish farm",
    "industrial gas",
    "lead recycling",
    "medical waste treatment",
    "microalgae cultivation",
    "oil recycling",
    "oil refinery",
    "paper mill",
    "plastic industry",
    "plastic recycling",
    "power plant",
    "pulp and paper mills",
    "pulp production",
    "solvent recycling",
)

# Map alternate names or make the activity explicit where the raw description
# supports it. Keep trade and recycling distinct when the description says dealer.
_ALIASES = {
    "activated carbon": "activated carbon production",
    "adhesive": "adhesive production",
    "aerobic composting": "organic composting",
    "aluminum electrolysis": "aluminum smelting",
    "aluminum profile": "aluminum profile production",
    "boiler house": "boiler operations",
    "boilers": "boiler operations",
    "brick making": "brick production",
    "building material": "construction materials production",
    "calcium carbonate": "calcium carbonate production",
    "cement industry": "cement production",
    "cement mill": "cement production",
    "cement plant": "cement production",
    "cement production plant": "cement production",
    "ceramic industry": "stone and ceramic industry",
    "ceramic production": "ceramics production",
    "chemical plant": "chemical manufacturing",
    "chlorine dioxide": "chlorine dioxide production",
    "construction companies": "construction",
    "construction materials": "construction materials production",
    "electroplating factory": "electroplating",
    "electroplating wastewater": "electroplating wastewater treatment",
    "farm": "agriculture",
    "feed mill": "animal feed",
    "fertilizer industry": "fertilizer production",
    "h2so4": "sulfuric acid production",
    "metal recovery": "metal recycling",
    "mining company": "mining",
    "nickel": "nickel refining",
    "petroleum refinery": "oil refinery",
    "pig farms": "pig farming",
    "plastic additive": "plastic additive production",
    "scrap metal": "scrap materials trading",
    "silica": "silica production",
    "sugarcane field": "sugarcane farming",
    "synthetic fiber": "synthetic fiber production",
    "textile company": "textile industry",
    "waste paper recycling": "waste paper trading",
    "waste water treatment": "wastewater treatment",
    "wastewater treatment plant": "wastewater treatment",
    "water purification agent": "water purification agent production",
}

_UNRESOLVED = {
    "air liquide": "organization_name_only",
    "cast iron": "product_only_or_activity_unspecified",
    "ciba specialty chemicals": "organization_name_only",
    "csbp": "organization_name_only",
    "e.on": "organization_name_only",
    "gypsum board": "product_only_or_activity_unspecified",
    "gypsum wallboard": "product_only_or_activity_unspecified",
    "iwm": "organization_name_only",
    "municipality": "activity_unspecified",
    "purifying agent": "product_only_or_activity_unspecified",
    "rubber product": "product_only_or_activity_unspecified",
}

LABELS = {
    **{term: (term, "kept", "recognizable_industry_or_activity") for term in _KEPT},
    **{term: (label, "merged", "canonicalized_activity") for term, label in _ALIASES.items()},
    **{term: (None, "unresolved", reason) for term, reason in _UNRESOLVED.items()},
}

# These descriptions explicitly name what the recipient does. Match full
# normalized descriptions to avoid interpreting incidental words in firm names.
_RAW_ACTIVITIES = {
    "hardware recycle plant": "hardware recycling",
    "container refurbishment k": "container refurbishment",
    "recovery of nickel and vanadium": "nickel and vanadium recovery",
    "salt farm": "salt farming",
    "si-al-ti alloy production plant": "silicon-aluminum-titanium alloy production",
    "blocks production": "block production",
}


def recipient(row):
    """Return the canonical recipient label, disposition, and rationale code."""
    term = normalize(row.get("Accepter_word_vector_term") or "")
    raw = normalize(row.get("Accepter") or "")
    if term:
        return LABELS.get(term, (None, "unresolved", "unreviewed_original_term"))
    label = _RAW_ACTIVITIES.get(raw)
    if label:
        return label, "recovered", "explicit_raw_activity"
    return None, "unresolved", "no_explicit_raw_activity"
