"""pytibero 경로 검증.

pytibero 가 설치돼 있으면 실제 패키지의 DB-API 계약(qmark, connect 시그니처)까지
확인하고, 없으면 해당 테스트만 건너뜁니다. DB 접속은 하지 않습니다.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from tibero_client.config import TiberoConfig
from tibero_client.db import make_client
from tibero_client.db.pytibero_driver import PyTiberoClient
from tibero_client.errors import ConfigError

HAS_PYTIBERO = importlib.util.find_spec("pytibero") is not None
requires_pytibero = pytest.mark.skipif(not HAS_PYTIBERO, reason="pytibero 미설치")


def make_config(**overrides) -> TiberoConfig:
    base = {
        "host": "10.0.0.1",
        "port": 4030,
        "dbname": "tibero",
        "user": "scott",
        "password": "tiger",
        "driver": "pytibero",
    }
    return TiberoConfig(**{**base, **overrides})


# ── 팩토리 / 설정 ───────────────────────────────────────────────────────
def test_factory_returns_pytibero_client():
    assert isinstance(make_client(make_config()), PyTiberoClient)


def test_masked_shows_backend():
    assert "pytibero/tbcli" in make_config(pytibero_backend="tbcli").masked()


def test_validate_accepts_pytibero():
    make_config().validate()  # 예외가 없어야 함


def test_validate_rejects_unknown_backend():
    with pytest.raises(ConfigError, match="TIBERO_PYTIBERO_BACKEND"):
        make_config(pytibero_backend="jdbc").validate()


def test_validate_rejects_missing_tbcli_library(tmp_path):
    config = make_config(pytibero_backend="tbcli", tbcli_library=tmp_path / "libtbcli.so")

    with pytest.raises(ConfigError, match="libtbcli.so"):
        config.validate()


def test_validate_allows_absent_tbcli_library():
    """경로를 비워두면 pytibero 기본 탐색에 맡깁니다."""
    make_config(pytibero_backend="tbcli", tbcli_library=None).validate()


def test_jdbc_jar_not_required_for_pytibero(tmp_path):
    """pytibero 경로에서는 존재하지 않는 jar 경로가 있어도 통과해야 합니다."""
    make_config(jdbc_jar=tmp_path / "absent.jar").validate()


# ── connect() 인자 구성 ─────────────────────────────────────────────────
def _captured_kwargs(monkeypatch, config: TiberoConfig) -> dict:
    import tibero_client.db.pytibero_driver as module

    captured: dict = {}

    class FakeConnection:
        native_connection = type("N", (), {"timeout": None})()

        def setdecoding(self, *_a, **_k) -> None: ...

        def setencoding(self, *_a, **_k) -> None: ...

    def fake_connect(**kwargs):
        captured.update(kwargs)
        return FakeConnection()

    monkeypatch.setattr(
        module, "_import_pytibero", lambda: type("M", (), {"connect": staticmethod(fake_connect)})
    )
    # pyodbc 백엔드의 인코딩 설정은 pyodbc 상수를 필요로 하므로 무력화
    monkeypatch.setattr(module, "configure_pyodbc_encoding", lambda *_a, **_k: None)

    PyTiberoClient(config).connect()
    return captured


def test_connect_uses_host_port_when_no_dsn(monkeypatch):
    kwargs = _captured_kwargs(monkeypatch, make_config(odbc_driver_name="Tibero 7 ODBC Driver"))

    assert kwargs["host"] == "10.0.0.1"
    assert kwargs["port"] == 4030
    assert kwargs["database"] == "tibero"
    assert kwargs["driver"] == "Tibero 7 ODBC Driver"
    assert kwargs["backend"] == "pyodbc"
    assert kwargs["autocommit"] is False
    assert "dsn" not in kwargs


def test_connect_prefers_dsn_when_set(monkeypatch):
    kwargs = _captured_kwargs(monkeypatch, make_config(odbc_dsn="TIBERO_PROD"))

    assert kwargs["dsn"] == "TIBERO_PROD"
    assert "host" not in kwargs
    assert "driver" not in kwargs


def test_connect_passes_tbcli_library(monkeypatch, tmp_path):
    library = tmp_path / "libtbcli.so"
    library.write_bytes(b"")

    kwargs = _captured_kwargs(
        monkeypatch, make_config(pytibero_backend="tbcli", tbcli_library=library)
    )

    assert kwargs["backend"] == "tbcli"
    assert kwargs["tbcli_library"] == str(library)


def test_connect_forwards_login_timeout(monkeypatch):
    kwargs = _captured_kwargs(monkeypatch, make_config(connect_timeout=7))

    assert kwargs["login_timeout"] == 7


# ── 실제 pytibero 패키지 계약 ───────────────────────────────────────────
@requires_pytibero
def test_real_pytibero_uses_qmark_paramstyle():
    """공통 조회 계층이 `?` 바인딩을 쓰므로 이 값이 바뀌면 전부 깨집니다."""
    import pytibero

    assert pytibero.paramstyle == "qmark"
    assert pytibero.apilevel == "2.0"


@requires_pytibero
def test_real_pytibero_connect_accepts_our_kwargs():
    """우리가 넘기는 인자 이름이 pytibero.connect 시그니처와 맞는지 확인."""
    import inspect

    import pytibero

    parameters = inspect.signature(pytibero.connect).parameters
    for name in (
        "host", "port", "database", "user", "password",
        "dsn", "driver", "backend", "tbcli_library",
        "autocommit", "login_timeout",
    ):
        assert name in parameters, f"pytibero.connect 에 {name} 인자가 없습니다"


@requires_pytibero
def test_real_pytibero_requires_pyodbc_backend():
    """pytibero 는 자체 프로토콜이 아니라 pyodbc/tbcli 위의 래퍼입니다."""
    from importlib.metadata import requires

    assert any("pyodbc" in dep for dep in (requires("pytibero") or []))
