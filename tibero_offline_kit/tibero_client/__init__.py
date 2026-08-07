"""Tibero 조회 클라이언트 (폐쇄망용).

빠른 사용법::

    from tibero_client import load_config, make_client

    with make_client() as db:
        rows = db.query("SELECT * FROM CUST WHERE REG_DT >= ?", ["20260101"])
"""

from __future__ import annotations

from .config import TiberoConfig, load_config
from .db import BaseTiberoClient, Row, make_client
from .errors import (
    ConfigError,
    ConnectionFailedError,
    DriverNotAvailableError,
    QueryError,
    TiberoClientError,
)
from .logging_conf import setup_logging

__version__ = "1.0.0"

__all__ = [
    "BaseTiberoClient",
    "ConfigError",
    "ConnectionFailedError",
    "DriverNotAvailableError",
    "QueryError",
    "Row",
    "TiberoClientError",
    "TiberoConfig",
    "load_config",
    "make_client",
    "setup_logging",
]
