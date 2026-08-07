"""설정 로딩/검증 테스트."""

from __future__ import annotations

import pytest

from tibero_client.config import TiberoConfig, load_config
from tibero_client.errors import ConfigError


def test_jdbc_url_format(config):
    assert config.jdbc_url == "jdbc:tibero:thin:@10.0.0.1:4030:tibero"


def test_odbc_connection_string_driver_mode(config):
    conn_str = config.odbc_connection_string

    assert "DRIVER={Tibero}" in conn_str
    assert "PORT=4030" in conn_str
    assert "UID=scott" in conn_str


def test_odbc_connection_string_dsn_mode():
    config = TiberoConfig(host="h", user="u", password="p", odbc_dsn="TIBERO_PROD")

    assert config.odbc_connection_string.startswith("DSN=TIBERO_PROD")


def test_masked_hides_password(config):
    assert "tiger" not in config.masked()
    assert "password=***" in config.masked()


def test_repr_hides_password(config):
    assert "tiger" not in repr(config)


def test_validate_reports_missing_fields():
    with pytest.raises(ConfigError) as excinfo:
        TiberoConfig(driver="odbc").validate()

    message = str(excinfo.value)
    assert "TIBERO_HOST" in message
    assert "TIBERO_USER" in message


def test_validate_rejects_unknown_driver():
    config = TiberoConfig(host="h", user="u", password="p", driver="oracle")  # type: ignore[arg-type]

    with pytest.raises(ConfigError, match="TIBERO_DRIVER"):
        config.validate()


def test_validate_requires_existing_jar(tmp_path):
    config = TiberoConfig(
        host="h", user="u", password="p", driver="jdbc", jdbc_jar=tmp_path / "missing.jar"
    )

    with pytest.raises(ConfigError, match="jar"):
        config.validate()


def test_load_config_reads_env(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TIBERO_HOST=10.1.2.3\n"
        "TIBERO_PORT=4030\n"
        "TIBERO_DB=PRODDB\n"
        "TIBERO_USER=batch\n"
        "TIBERO_PASSWORD=secret\n"
        "TIBERO_DRIVER=odbc\n",
        encoding="utf-8",
    )
    for key in ("TIBERO_HOST", "TIBERO_PORT", "TIBERO_DB", "TIBERO_USER", "TIBERO_PASSWORD", "TIBERO_DRIVER"):
        monkeypatch.delenv(key, raising=False)

    config = load_config(env_file)

    assert config.host == "10.1.2.3"
    assert config.port == 4030
    assert config.dbname == "PRODDB"
    assert config.driver == "odbc"


def test_load_config_rejects_non_numeric_port(tmp_path, monkeypatch):
    monkeypatch.setenv("TIBERO_PORT", "사천삼십")

    with pytest.raises(ConfigError, match="TIBERO_PORT"):
        load_config(tmp_path / "nonexistent.env")
