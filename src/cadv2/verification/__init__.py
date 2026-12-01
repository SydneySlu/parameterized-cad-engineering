"""Geometry and deformation checks independent of candidate declarations."""

from .measure import compare_deformation, inspect
from .references import normalized_step

__all__ = ["compare_deformation", "inspect", "normalized_step"]
