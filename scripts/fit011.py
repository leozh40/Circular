"""Assess one order line of identical solid hardwood blanks against one lot.

Dimensions are gross millimetres in grain order (length, width, thickness).
Unknown resaw capability can trigger a question but cannot confirm extra layers. Cuts repeat
with a kerf between adjacent blanks and no added edge allowance. Decimal
representations of input numbers are used as given, including exact boundaries.
Lot-wide properties apply to every piece group. Species names match after
lower-casing the lot species. Missing and null lot fields are unknown. A zero
group count and an empty group list represent known absence. Set envelope_only
for outside dimensions that have not been checked for usable rectangular area.
"""

from fractions import Fraction
from math import isfinite


FLAGS = {
    'hardwood': ('The lot is not hardwood.', 'Is the lot hardwood?'),
    'solid': ('The lot is not solid wood.', 'Is the lot solid wood?'),
    'untreated': ('The lot is treated.', 'Is the wood free of preservatives, coatings and other treatments?'),
    'clean': ('The lot is not clean.', 'Is the wood clean and free of contamination and embedded metal?'),
}
AXES = ('length along the grain', 'width', 'thickness')


def _object(value, field):
    if not isinstance(value, dict):
        raise ValueError(f'{field} must be an object')
    return value


def _number(value, field, *, allow_zero=False):
    if type(value) not in (int, float) or (type(value) is float and not isfinite(value)):
        raise ValueError(f'{field} must be a finite number')
    if value < 0 or (value == 0 and not allow_zero):
        limit = 'nonnegative' if allow_zero else 'positive'
        raise ValueError(f'{field} must be {limit}')
    return Fraction(str(value)) if type(value) is float else Fraction(value)


def _size(value, field, *, allow_unknown=False):
    if value is None and allow_unknown:
        return (None, None, None)
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f'{field} must be a list of length, width, and thickness')
    return tuple(
        None if allow_unknown and dimension is None else _number(dimension, f'{field}[{index}]')
        for index, dimension in enumerate(value)
    )


def _count(value, field, *, allow_unknown=False):
    if value is None and allow_unknown:
        return value
    minimum = 0 if allow_unknown else 1
    if type(value) is not int or value < minimum:
        raise ValueError(f'{field} must be an integer of at least {minimum}')
    return value


def _groups(pieces):
    if pieces is None:
        return None
    if not isinstance(pieces, list):
        raise ValueError('lot.pieces must be a list or null')
    groups = []
    for index, piece in enumerate(pieces):
        field = f'lot.pieces[{index}]'
        group = _object(piece, field)
        size = _size(group.get('size_mm'), f'{field}.size_mm', allow_unknown=True)
        count = _count(group.get('count'), f'{field}.count', allow_unknown=True)
        groups.append((size, count))
    return groups


def _capacity(groups, target, kerf, resaw):
    if groups is None:
        return 0, None, ['What are the dimensions and counts of the available pieces?']

    confirmed = 0
    possible = 0
    questions = []
    for number, (size, count) in enumerate(groups, start=1):
        if count == 0 or any(dim is not None and dim < minimum for dim, minimum in zip(size, target)):
            continue

        length, width, thickness = size
        if length is None or width is None or count is None or (resaw and thickness is None):
            possible = None
        else:
            along_length = (length + kerf) // (target[0] + kerf)
            along_width = (width + kerf) // (target[1] + kerf)
            layers = (thickness + kerf) // (target[2] + kerf) if resaw else 1
            capacity = along_length * along_width * layers * count
            if possible is not None:
                possible += capacity
            if thickness is not None:
                confirmed += capacity

        for axis, dimension in zip(AXES, size):
            if dimension is None:
                questions.append(f'What is the {axis} in millimetres for the pieces in group {number}?')
        if count is None:
            questions.append(f'How many pieces are in group {number}?')
    return confirmed, possible, questions


def assess(need, lot):
    """Return status, reasons, questions, and uncapped counts for the lot.

    A confirmed blank meets all lot-wide requirements and comes from a piece
    with known dimensions and count. Possible counts assume unresolved
    properties are acceptable. A null possible count means the available
    facts give no finite upper bound. Malformed inputs raise ValueError.
    """
    _object(need, 'need')
    _object(lot, 'lot')
    allowed_species = need.get('species')
    if not isinstance(allowed_species, list):
        raise ValueError('need.species must be a list')
    for index, species in enumerate(allowed_species):
        if not isinstance(species, str) or species != species.lower():
            raise ValueError(f'need.species[{index}] must be a lower-case string')
    target = _size(need.get('size_mm'), 'need.size_mm')
    required = _count(need.get('count'), 'need.count')
    kerf = _number(need.get('kerf_mm'), 'need.kerf_mm', allow_zero=True)
    resaw = need.get('resaw')
    if resaw is not None and type(resaw) is not bool:
        raise ValueError('need.resaw must be a boolean or null')
    if 'area' in need and not isinstance(need['area'], str):
        raise ValueError('need.area must be a string')

    offered_species = lot.get('species')
    if offered_species is not None and not isinstance(offered_species, str):
        raise ValueError('lot.species must be a string or null')
    offered_area = lot.get('area')
    if offered_area is not None and not isinstance(offered_area, str):
        raise ValueError('lot.area must be a string or null')
    groups = _groups(lot.get('pieces'))

    envelope = lot.get('envelope_only', False)
    if type(envelope) is not bool:
        raise ValueError('lot.envelope_only must be a boolean')
    conflicts = []
    questions = []
    for flag, (conflict, question) in FLAGS.items():
        value = lot.get(flag)
        if value is None:
            questions.append(question)
        elif type(value) is not bool:
            raise ValueError(f'lot.{flag} must be a boolean or null')
        elif not value:
            conflicts.append(conflict)
    if allowed_species:
        if offered_species is None:
            questions.append(f"What is the species? Allowed species are {', '.join(allowed_species)}.")
        elif offered_species.lower() not in allowed_species:
            conflicts.append(f'The offered species ({offered_species}) is outside the allowed list.')
    if 'area' in need:
        if offered_area is None:
            questions.append(f"Is the lot in the required pickup zone ({need['area']})?")
        elif offered_area != need['area']:
            conflicts.append(f"The pickup zone ({offered_area}) differs from the required zone ({need['area']}).")

    if conflicts:
        return dict(status='reject', reasons=conflicts, questions=[], confirmed=0, possible=0)

    measured, possible, capacity_questions = _capacity(groups, target, kerf, resaw is True)
    if resaw is None and possible is not None:
        # A missing workshop capability cannot justify a rejection or a confirmed extra layer.
        _, upper, extra_questions = _capacity(groups, target, kerf, True)
        if possible < required and (upper is None or upper >= required):
            questions.append('Can the workshop resaw thick boards into thinner layers?')
            capacity_questions = extra_questions
        possible = upper
    if envelope:
        size = ' × '.join(map(str, need['size_mm']))
        questions.append(f"Is there clear, square-ended wood for {required} pieces of {size} mm "
                         f"along the grain, allowing {need['kerf_mm']} mm of saw loss per separating cut?")
    confirmed = 0 if questions else measured
    if possible is not None and possible < required:
        reasons = [f'The lot can supply at most {possible} blanks and the order requires {required}.']
        return dict(status='reject', reasons=reasons, questions=[], confirmed=confirmed, possible=possible)
    if confirmed >= required:
        reasons = [f'The lot has {confirmed} confirmed blanks and the order requires {required}.']
        return dict(status='fit', reasons=reasons, questions=[], confirmed=confirmed, possible=possible)

    reasons = []
    if questions:
        reasons.append('Some required lot properties need confirmation.')
    if measured < required and capacity_questions:
        reasons.append(f'Measurements and counts confirm capacity for {measured} of {required} required blanks.')
        questions.extend(capacity_questions)
    return dict(status='check', reasons=reasons, questions=questions, confirmed=confirmed,
                possible=possible, needs_measurements=measured < required and bool(capacity_questions))


if __name__ == '__main__':
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    parser.add_argument('lot', type=Path, help='JSON object for one lot or a list of lots')
    args = parser.parse_args()
    need = json.loads(args.request.read_text(encoding='utf-8'))
    lots = json.loads(args.lot.read_text(encoding='utf-8'))
    if isinstance(lots, list):
        output = [dict(assess(need, lot), id=lot.get('id')) for lot in lots]
    else:
        output = assess(need, lots)
    print(json.dumps(output, indent=2, ensure_ascii=False))
