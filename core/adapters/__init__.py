"""Adapters for external DSL formats

This package contains adapters to convert external DSL formats (e.g., Ali Bailian)
to the internal Canonical DSL format (dsl2py/v1alpha1).
"""

from .ali_bailian_adapter import AliBailianAdapter

__all__ = ['AliBailianAdapter']
