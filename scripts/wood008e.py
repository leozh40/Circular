"""Frozen text-only routing rule for the 008E comparison."""
import re

WOOD = frozenset("""
wood woods wooden woodchip woodchips woodwork hardwood hardwoods softwood softwoods
timber lumber sawmill sawmills sawdust woodshavings logs plywood chipboard mdf
oak pine fir maple cedar spruce hickory poplar walnut beech mahogany
floorboards staves bark arborist forestry branches
""".split())
OTHER = frozenset("""
plastic plastics polyethylene polyester polypropylene pvc hdpe pet rubber fibreboard
steel aluminum aluminium glass concrete plasterboard gypsum cardboard paper paperboard
cotton denim textile textiles fabric wool food coffee grain
""".split())


def use_expanded(text):
    tokens = re.findall(r"[^\W_]+", text.casefold())
    words = set(tokens)
    if words & OTHER:
        return False
    return bool(words & WOOD) or any(
        a == 'scaffold' and b in {'board', 'boards'} for a, b in zip(tokens, tokens[1:]))
