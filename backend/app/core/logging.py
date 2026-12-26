"""Centralized logging configuration for the VeritasAI backend."""

import logging
import sys


def configure_logging(log_level: str = "INFO") -> None:
    """Configure root logging with a consistent, readable format."""
    level = getattr(logging, log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )
