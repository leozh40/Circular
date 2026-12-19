"""Score each training row with its entire connected component held out."""

from collections import defaultdict

import torch

from scripts.recipient004 import fit_refit, score_refit


def excluded_scores(x, y, groups):
    """Fit one ridge model per component and return scores in input row order."""
    if not all(isinstance(tensor, torch.Tensor) and tensor.ndim == 2
               and tensor.is_floating_point() for tensor in (x, y)):
        raise ValueError("x and y must be two-dimensional floating-point tensors")
    if x.shape[0] != y.shape[0] or not all((*x.shape, *y.shape)):
        raise ValueError("x and y must have the same row count and nonempty dimensions")
    if x.dtype != y.dtype or x.device != y.device:
        raise ValueError("x and y must share a dtype and device")
    if (isinstance(groups, str) or len(groups) != x.shape[0]
            or not all(isinstance(group, str) and group for group in groups)):
        raise ValueError("groups must contain one nonempty component string per row")
    if not torch.isfinite(x).all() or not torch.isfinite(y).all():
        raise ValueError("x and y must contain only finite values")

    component_rows = defaultdict(list)
    for row, group in enumerate(groups):
        component_rows[group].append(row)
    if len(component_rows) < 2:
        raise ValueError("at least two connected components are required")

    scores = torch.empty_like(y)
    for rows in component_rows.values():
        train = torch.ones(x.shape[0], dtype=torch.bool, device=x.device)
        train[rows] = False
        refit = fit_refit(x[train], y[train])
        scores[rows] = score_refit(x[rows], refit)
    return scores
