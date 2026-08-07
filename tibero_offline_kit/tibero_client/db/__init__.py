"""드라이버 팩토리."""

from __future__ import annotations

from ..config import TiberoConfig, load_config
from ..errors import ConfigError
from .base import BaseTiberoClient, Row

__all__ = ["BaseTiberoClient", "Row", "make_client", "TiberoConnectionPool"]


def make_client(config: TiberoConfig | None = None) -> BaseTiberoClient:
    """`.env` 의 TIBERO_DRIVER 값에 따라 클라이언트를 생성.

    드라이버 모듈은 지연 import 합니다. JDBC 만 쓰는 환경에 pyodbc 가 없어도,
    반대로 ODBC 만 쓰는 환경에 JPype 가 없어도 동작하게 하기 위함입니다.
    """
    cfg = config or load_config()

    if cfg.driver == "jdbc":
        from .jdbc import JdbcTiberoClient

        return JdbcTiberoClient(cfg)

    if cfg.driver == "odbc":
        from .odbc import OdbcTiberoClient

        return OdbcTiberoClient(cfg)

    if cfg.driver == "pytibero":
        from .pytibero_driver import PyTiberoClient

        return PyTiberoClient(cfg)

    raise ConfigError(f"알 수 없는 TIBERO_DRIVER: {cfg.driver!r} (jdbc | odbc | pytibero)")


def __getattr__(name: str) -> object:
    # pool 모듈이 make_client 를 되부르므로 지연 노출
    if name == "TiberoConnectionPool":
        from .pool import TiberoConnectionPool

        return TiberoConnectionPool
    raise AttributeError(name)
