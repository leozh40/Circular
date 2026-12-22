"""Measure grouped availability of material evidence for recorded uses."""
from collections import defaultdict

CORE_FIELDS = ('composition', 'form', 'treatment', 'contamination')
FIELDS = ('family', 'stage', *CORE_FIELDS)


def audit(rows, features):
    """Count known rows and out-of-fold support for each evidence field.

    Support needs a shared recorded use and a known field on both sides.
    The values may differ. Core coverage takes the best support count across
    its fields, so evidence from different fields or uses cannot be combined.
    """
    if len(rows) != len(features):
        raise ValueError('Rows and material features must have the same length')

    group_folds = {}
    groups_by_field_use = defaultdict(set)
    for row, values in zip(rows, features):
        group, fold = row['component'], row['fold']
        if group_folds.setdefault(group, fold) != fold:
            raise ValueError(f'Component {group!r} occurs in multiple folds')
        for field in FIELDS:
            if values.get(field):
                for use in row['activities']:
                    groups_by_field_use[field, use].add(group)

    groups_by_fold = defaultdict(set)
    for group, fold in group_folds.items():
        groups_by_fold[fold].add(group)

    counts = {
        field: dict(known_rows=0, supported_rows=0, two_group_rows=0)
        for field in (*FIELDS, 'core')
    }
    for row, values in zip(rows, features):
        same_fold = groups_by_fold[row['fold']]
        support = {
            field: max(
                (len(groups_by_field_use[field, use] - same_fold)
                 for use in row['activities']),
                default=0,
            )
            for field in FIELDS if values.get(field)
        }
        core_support = [support[field] for field in CORE_FIELDS if field in support]
        if core_support:
            support['core'] = max(core_support)

        for field, groups in support.items():
            counts[field]['known_rows'] += 1
            counts[field]['supported_rows'] += groups >= 1
            counts[field]['two_group_rows'] += groups >= 2

    return dict(n_rows=len(rows), fields=counts)
