"""ODBC 경로 (pyodbc + unixODBC + Tibero ODBC 드라이버).

Tibero 클라이언트(TAC)가 이미 서버에 깔려 있고 libtbodbc.so 를 쓸 수 있을 때
선택합니다. JVM 이 필요 없어 메모리/기동 시간에서 유리합니다.
"""

from __future__ import annotations

import logging
from typing import Any

from ..errors import ConnectionFailedError, DriverNotAvailableError
from .base import BaseTiberoClient

log = logging.getLogger(__name__)


def _import_pyodbc() -> Any:
    try:
        import pyodbc
    except ImportError as exc:  # pragma: no cover
        raise DriverNotAvailableError(
            "pyodbc 가 설치되지 않았습니다.\n"
            "  → apt: unixodbc / pip: pip install --no-index --find-links=./wheelhouse pyodbc"
        ) from exc
    return pyodbc


def configure_pyodbc_encoding(conn: Any, encoding: str) -> None:
    """DB 캐릭터셋에 맞춰 한글 인코딩을 지정.

    Tibero 가 MSWIN949/EUC-KR 로 만들어진 경우 이 설정이 없으면 한글이 깨집니다.
    pytibero 경로에서도 같은 처리가 필요해 공유합니다(setdecoding/setencoding 을
    그대로 위임하는 API 를 pytibero 가 제공).
    """
    pyodbc = _import_pyodbc()
    conn.setdecoding(pyodbc.SQL_CHAR, encoding=encoding)
    conn.setdecoding(pyodbc.SQL_WCHAR, encoding="utf-16le" if encoding == "cp949" else encoding)
    conn.setencoding(encoding=encoding)
    log.debug("ODBC 인코딩 설정: %s", encoding)


class OdbcTiberoClient(BaseTiberoClient):
    def _connect(self) -> Any:
        pyodbc = _import_pyodbc()
        self.config.validate()

        try:
            conn = pyodbc.connect(
                self.config.odbc_connection_string,
                timeout=self.config.connect_timeout,
                autocommit=False,
            )
        except Exception as exc:
            raise ConnectionFailedError(
                f"ODBC 접속 실패: {self.config.host}:{self.config.port}/{self.config.dbname}\n"
                f"  driver/DSN={self.config.odbc_dsn or self.config.odbc_driver_name}\n"
                f"  원인: {exc}\n"
                f"  점검: odbcinst -j / odbcinst -q -d / echo $LD_LIBRARY_PATH"
            ) from exc

        configure_pyodbc_encoding(conn, self.config.odbc_encoding)
        conn.timeout = self.config.query_timeout
        return conn

    def _normalize(self, value: Any) -> Any:
        if isinstance(value, bytearray):
            return bytes(value)
        return value
