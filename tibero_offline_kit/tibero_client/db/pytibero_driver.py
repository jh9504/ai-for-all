"""pytibero 경로 (pip 로 설치되는 비공식 Tibero DB-API 2.0 커넥터).

pytibero 는 자체 프로토콜 구현이 아니라 **백엔드 위에 DB-API 2.0 표면을 씌운
래퍼**입니다. 백엔드가 둘입니다:

* ``backend="pyodbc"`` (기본) — unixODBC + Tibero ODBC 드라이버(libtbodbc.so) 필요.
  즉 ODBC 경로와 사전 준비물이 같습니다.
* ``backend="tbcli"`` — Tibero 네이티브 클라이언트 라이브러리(libtbcli.so)를 직접
  적재합니다. unixODBC 등록이 필요 없어 폐쇄망에서 손이 덜 갑니다.

paramstyle 이 qmark(``?``)라 공통 조회 계층을 그대로 씁니다.

주의: pytibero 는 TmaxSoft 공식 제품이 아닌 커뮤니티 프로젝트입니다.
"""

from __future__ import annotations

import logging
from typing import Any

from ..errors import ConnectionFailedError, DriverNotAvailableError
from .base import BaseTiberoClient
from .odbc import configure_pyodbc_encoding

log = logging.getLogger(__name__)


def _import_pytibero() -> Any:
    try:
        import pytibero
    except ImportError as exc:  # pragma: no cover
        raise DriverNotAvailableError(
            "pytibero 가 설치되지 않았습니다.\n"
            "  → pip install --no-index --find-links=./wheelhouse pytibero"
        ) from exc
    return pytibero


class PyTiberoClient(BaseTiberoClient):
    def _connect(self) -> Any:
        pytibero = _import_pytibero()
        self.config.validate()

        backend = self.config.pytibero_backend
        kwargs: dict[str, Any] = {
            "user": self.config.user,
            "password": self.config.password,
            "backend": backend,
            "autocommit": False,
            "login_timeout": self.config.connect_timeout,
        }

        # DSN 을 줬으면 DSN 이 우선, 아니면 host/port/db + 드라이버 이름으로 붙습니다.
        if self.config.odbc_dsn:
            kwargs["dsn"] = self.config.odbc_dsn
        else:
            kwargs["host"] = self.config.host
            kwargs["port"] = self.config.port
            kwargs["database"] = self.config.dbname
            kwargs["driver"] = self.config.odbc_driver_name

        if backend == "tbcli" and self.config.tbcli_library:
            kwargs["tbcli_library"] = str(self.config.tbcli_library)

        try:
            conn = pytibero.connect(**kwargs)
        except Exception as exc:
            raise ConnectionFailedError(
                f"pytibero 접속 실패 (backend={backend}): "
                f"{self.config.host}:{self.config.port}/{self.config.dbname}\n"
                f"  driver/DSN={self.config.odbc_dsn or self.config.odbc_driver_name}\n"
                f"  원인: {exc}\n"
                f"  점검: {'odbcinst -q -d' if backend == 'pyodbc' else 'ls -l ' + str(self.config.tbcli_library or '$TB_HOME/client/lib/libtbcli.so')}"
            ) from exc

        if backend == "pyodbc":
            self._configure_pyodbc_backend(conn)
        return conn

    def _configure_pyodbc_backend(self, conn: Any) -> None:
        """pyodbc 백엔드일 때만 의미 있는 인코딩/타임아웃 설정.

        pytibero 는 setdecoding/setencoding 을 네이티브 커넥션에 위임하고,
        쿼리 타임아웃은 native_connection.timeout 으로 직접 걸어야 합니다.
        tbcli 백엔드에는 두 기능이 모두 없어 건너뜁니다.
        """
        try:
            configure_pyodbc_encoding(conn, self.config.odbc_encoding)
        except Exception:  # noqa: BLE001 - 인코딩 설정 실패가 접속을 막을 이유는 없음
            log.warning("pytibero 인코딩 설정 실패 (기본값으로 진행)", exc_info=True)

        try:
            conn.native_connection.timeout = self.config.query_timeout
        except Exception:  # noqa: BLE001
            log.debug("pytibero 쿼리 타임아웃 설정 미지원", exc_info=True)

    def _normalize(self, value: Any) -> Any:
        if isinstance(value, bytearray):
            return bytes(value)
        return value
