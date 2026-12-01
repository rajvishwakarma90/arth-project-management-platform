"""
Logging setup.

Instead of print(), we use Python's `logging` module. Every log line gets
a time, level (INFO / WARNING / ERROR) and the module name, e.g.:

  2026-12-01 10:30:12 | INFO     | app.request | POST /api/auth/login -> 200 (35 ms)
"""

import logging


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
