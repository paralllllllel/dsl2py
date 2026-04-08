"""Unified DSL Parser

Automatically detects DSL format (Canonical or Ali Bailian) and normalizes to
internal Canonical representation for execution.
"""

import logging
from typing import Dict, Any
from pathlib import Path

from .parser import DSLParser
from .parser_canonical import CanonicalParser
from .adapters import AliBailianAdapter

logger = logging.getLogger(__name__)


class UnifiedParser:
    """Auto-detecting, backward-compatible DSL parser

    Automatically detects whether the input DSL is in Canonical format or
    Ali Bailian format, and normalizes everything to Canonical for internal use.
    """

    @classmethod
    def load(cls, file_path: str) -> Dict[str, Any]:
        """Load any supported DSL format and normalize to Canonical

        Args:
            file_path: Path to YAML file (Canonical or Ali Bailian format)

        Returns:
            Canonical DSL dictionary

        Raises:
            FileNotFoundError: File does not exist
            ValueError: Unsupported format or validation error
        """
        # Step 1: Load raw YAML
        raw = DSLParser.load(file_path)

        # Step 2: Detect format
        detected = CanonicalParser.detect_format(raw)
        logger.info(f"Detected DSL format: {detected}")

        # Step 3: Normalize to Canonical
        if detected == 'canonical':
            canonical = raw
            # Still validate even if already Canonical
            CanonicalParser.validate(canonical)
        else:
            # Convert legacy Ali Bailian -> Canonical
            logger.info("Converting from Ali Bailian to Canonical format")
            canonical = AliBailianAdapter.adapt(raw)
            CanonicalParser.validate(canonical)

        return canonical

    @classmethod
    def detect_format(cls, dsl_dict: Dict[str, Any]) -> str:
        """Detect DSL format without loading file

        Args:
            dsl_dict: DSL dictionary

        Returns:
            'canonical' or 'ali_bailian'
        """
        return CanonicalParser.detect_format(dsl_dict)
