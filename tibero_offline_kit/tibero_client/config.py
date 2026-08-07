"""환경변수(.env) 기반 설정 로딩."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

from .errors import ConfigError

DriverKind = Literal["jdbc", "odbc", "pytibero"]
PyTiberoBackend = Literal["pyodbc", "tbcli"]

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default).strip()


def _env_int(key: str, default: int) -> int:
    raw = _env(key)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} 는 정수여야 합니다 (현재 값: {raw!r})") from exc


@dataclass(frozen=True)
class TiberoConfig:
    host: str = ""
    port: int = 4030
    dbname: str = "tibero"
    user: str = ""
    password: str = field(default="", repr=False)

    driver: DriverKind = "jdbc"

    # JDBC
    jdbc_jar: Path = PROJECT_ROOT / "drivers" / "tibero7-jdbc.jar"
    jdbc_class: str = "com.tmax.tibero.jdbc.TbDriver"
    jvm_args: tuple[str, ...] = ()

    # ODBC (pytibero 의 pyodbc 백엔드도 같은 값을 씁니다)
    odbc_dsn: str = ""
    odbc_driver_name: str = "Tibero"
    odbc_encoding: str = "utf-8"

    # pytibero
    pytibero_backend: PyTiberoBackend = "pyodbc"
    tbcli_library: Path | None = None

    # 동작 옵션
    pool_size: int = 4
    connect_timeout: int = 10
    query_timeout: int = 60
    fetch_size: int = 1000

    @property
    def jdbc_url(self) -> str:
        """Tibero thin 드라이버 URL: jdbc:tibero:thin:@host:port:SID"""
        return f"jdbc:tibero:thin:@{self.host}:{self.port}:{self.dbname}"

    @property
    def odbc_connection_string(self) -> str:
        if self.odbc_dsn:
            parts = [f"DSN={self.odbc_dsn}"]
        else:
            parts = [
                f"DRIVER={{{self.odbc_driver_name}}}",
                f"SERVER={self.host}",
                f"PORT={self.port}",
                f"DB={self.dbname}",
            ]
        parts += [f"UID={self.user}", f"PWD={self.password}"]
        return ";".join(parts)

    def masked(self) -> str:
        """로그에 찍어도 되는 형태."""
        driver = self.driver
        if driver == "pytibero":
            driver = f"pytibero/{self.pytibero_backend}"
        return (
            f"TiberoConfig(driver={driver}, host={self.host}, port={self.port}, "
            f"db={self.dbname}, user={self.user}, password=***)"
        )

    def validate(self) -> None:
        missing = [
            name
            for name, value in (
                ("TIBERO_HOST", self.host),
                ("TIBERO_USER", self.user),
                ("TIBERO_PASSWORD", self.password),
                ("TIBERO_DB", self.dbname),
            )
            if not value
        ]
        if missing:
            raise ConfigError(f".env 에 다음 항목이 비어 있습니다: {', '.join(missing)}")

        if self.driver not in ("jdbc", "odbc", "pytibero"):
            raise ConfigError(
                f"TIBERO_DRIVER 는 jdbc, odbc, pytibero 중 하나여야 합니다 (현재: {self.driver})"
            )

        if self.driver == "pytibero":
            if self.pytibero_backend not in ("pyodbc", "tbcli"):
                raise ConfigError(
                    "TIBERO_PYTIBERO_BACKEND 는 pyodbc 또는 tbcli 여야 합니다 "
                    f"(현재: {self.pytibero_backend})"
                )
            if (
                self.pytibero_backend == "tbcli"
                and self.tbcli_library is not None
                and not self.tbcli_library.is_file()
            ):
                raise ConfigError(
                    f"libtbcli.so 를 찾을 수 없습니다: {self.tbcli_library}\n"
                    f"  → $TB_HOME/client/lib/libtbcli.so 경로를 확인하세요."
                )

        if self.driver == "jdbc" and not self.jdbc_jar.is_file():
            raise ConfigError(
                f"JDBC 드라이버 jar 를 찾을 수 없습니다: {self.jdbc_jar}\n"
                f"  → $TB_HOME/client/lib/jar/tibero7-jdbc.jar 를 복사한 뒤 "
                f"TIBERO_JDBC_JAR 경로를 맞춰주세요."
            )


def load_config(env_file: str | os.PathLike[str] | None = None) -> TiberoConfig:
    """.env → 환경변수 → TiberoConfig.

    이미 셸에 export 된 환경변수가 .env 보다 우선합니다(운영 배포 시 유리).
    """
    load_dotenv(env_file or PROJECT_ROOT / ".env", override=False)

    jar_raw = _env("TIBERO_JDBC_JAR", "./drivers/tibero7-jdbc.jar")
    jar_path = Path(jar_raw)
    if not jar_path.is_absolute():
        jar_path = (PROJECT_ROOT / jar_path).resolve()

    cfg = TiberoConfig(
        host=_env("TIBERO_HOST"),
        port=_env_int("TIBERO_PORT", 4030),
        dbname=_env("TIBERO_DB", "tibero"),
        user=_env("TIBERO_USER"),
        password=os.environ.get("TIBERO_PASSWORD", ""),
        driver=_env("TIBERO_DRIVER", "jdbc").lower(),  # type: ignore[arg-type]
        jdbc_jar=jar_path,
        jdbc_class=_env("TIBERO_JDBC_CLASS", "com.tmax.tibero.jdbc.TbDriver"),
        jvm_args=tuple(shlex.split(_env("TIBERO_JVM_ARGS"))),
        odbc_dsn=_env("TIBERO_ODBC_DSN"),
        odbc_driver_name=_env("TIBERO_ODBC_DRIVER_NAME", "Tibero"),
        odbc_encoding=_env("TIBERO_ODBC_ENCODING", "utf-8"),
        pytibero_backend=_env("TIBERO_PYTIBERO_BACKEND", "pyodbc").lower(),  # type: ignore[arg-type]
        tbcli_library=Path(tbcli_raw) if (tbcli_raw := _env("TIBERO_TBCLI_LIBRARY")) else None,
        pool_size=_env_int("TIBERO_POOL_SIZE", 4),
        connect_timeout=_env_int("TIBERO_CONNECT_TIMEOUT", 10),
        query_timeout=_env_int("TIBERO_QUERY_TIMEOUT", 60),
        fetch_size=_env_int("TIBERO_FETCH_SIZE", 1000),
    )
    return cfg
