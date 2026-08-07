"""JDBC 경로 (JPype1 + JayDeBeApi + tibero7-jdbc.jar).

폐쇄망에서 가장 손이 덜 가는 방식입니다. Tibero 클라이언트(TAC) 설치 없이
JRE + jar 파일 하나만 있으면 붙습니다.
"""

from __future__ import annotations

import logging
import threading
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from ..config import TiberoConfig
from ..errors import ConnectionFailedError, DriverNotAvailableError
from .base import BaseTiberoClient

log = logging.getLogger(__name__)

_JVM_LOCK = threading.Lock()

_PASSTHROUGH = (str, bool, int, float, bytes, Decimal, datetime, date, time)


def _import_drivers() -> tuple[Any, Any]:
    try:
        import jaydebeapi
        import jpype
    except ImportError as exc:  # pragma: no cover - 설치 안 된 환경에서만
        raise DriverNotAvailableError(
            "JPype1 / JayDeBeApi 가 설치되지 않았습니다.\n"
            "  → pip install --no-index --find-links=./wheelhouse -r requirements.txt"
        ) from exc
    return jpype, jaydebeapi


def ensure_jvm(config: TiberoConfig) -> None:
    """JVM 을 프로세스당 한 번만 기동하고, 호출 스레드를 JVM 에 붙입니다.

    JVM 은 한 프로세스에서 재시작이 불가능하므로 classpath 는 최초 1회 결정됩니다.
    """
    jpype, _ = _import_drivers()

    with _JVM_LOCK:
        if not jpype.isJVMStarted():
            log.info("JVM 기동: classpath=%s args=%s", config.jdbc_jar, list(config.jvm_args))
            jpype.startJVM(
                *config.jvm_args,
                classpath=[str(config.jdbc_jar)],
                convertStrings=True,
            )

    # 멀티스레드에서 JDBC 를 쓰려면 스레드마다 attach 가 필요합니다.
    if not jpype.java.lang.Thread.isAttached():
        jpype.attachThreadToJVM()


class JdbcTiberoClient(BaseTiberoClient):
    def _connect(self) -> Any:
        jpype, jaydebeapi = _import_drivers()
        self.config.validate()
        ensure_jvm(self.config)

        try:
            jpype.java.sql.DriverManager.setLoginTimeout(self.config.connect_timeout)
            conn = jaydebeapi.connect(
                self.config.jdbc_class,
                self.config.jdbc_url,
                {"user": self.config.user, "password": self.config.password},
            )
            # 우리 쪽 execute()/commit()/rollback() 의미를 명확히 하기 위해 명시적 트랜잭션
            conn.jconn.setAutoCommit(False)
            return conn
        except Exception as exc:
            raise ConnectionFailedError(
                f"JDBC 접속 실패: {self.config.jdbc_url}\n"
                f"  driver={self.config.jdbc_class}, jar={self.config.jdbc_jar}\n"
                f"  원인: {exc}"
            ) from exc

    def _normalize(self, value: Any) -> Any:
        """java.* 객체를 파이썬 표준 타입으로 변환."""
        if value is None or isinstance(value, _PASSTHROUGH):
            return value

        get_class = getattr(value, "getClass", None)
        if get_class is None:
            return value

        java_type = str(get_class().getName())

        if java_type == "java.math.BigDecimal":
            return Decimal(str(value))
        if java_type == "java.sql.Timestamp":
            return _parse_timestamp(str(value))
        if java_type == "java.sql.Date":
            return date.fromisoformat(str(value))
        if java_type == "java.sql.Time":
            return time.fromisoformat(str(value))
        if java_type.endswith("Clob") or "Clob" in java_type:
            length = int(value.length())
            return str(value.getSubString(1, length)) if length else ""
        if java_type.endswith("Blob") or "Blob" in java_type:
            length = int(value.length())
            return bytes(value.getBytes(1, length)) if length else b""
        if java_type == "[B":  # byte[]
            return bytes(value)

        return str(value)


def _parse_timestamp(raw: str) -> datetime:
    """'2026-08-07 13:04:05.123' 형태의 java.sql.Timestamp 문자열 파싱."""
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        # 나노초 9자리 등 fromisoformat 이 못 먹는 경우 마이크로초로 잘라서 재시도
        head, _, frac = raw.partition(".")
        if frac:
            return datetime.fromisoformat(f"{head}.{frac[:6]}")
        raise
