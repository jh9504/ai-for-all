"""BaseTiberoClient 조회 동작 검증 (실제 DB 불필요)."""

from __future__ import annotations

import pytest

from tibero_client.errors import QueryError


def test_query_returns_dicts(client, connection):
    connection.result = (["CUST_NO", "NM"], [("001", "홍길동"), ("002", "김철수")])

    rows = client.query("SELECT CUST_NO, NM FROM CUST")

    assert rows == [
        {"CUST_NO": "001", "NM": "홍길동"},
        {"CUST_NO": "002", "NM": "김철수"},
    ]


def test_query_passes_bind_params(client, connection):
    connection.result = (["CNT"], [(7,)])

    client.query("SELECT COUNT(*) AS CNT FROM CUST WHERE BRANCH_CD = ?", ["0101"])

    sql, params = connection.executed[-1]
    assert params == ["0101"]
    assert "?" in sql


def test_query_limit_uses_fetchmany(client, connection):
    connection.result = (["N"], [(i,) for i in range(10)])

    rows = client.query("SELECT N FROM T", limit=3)

    assert len(rows) == 3


def test_query_one_returns_none_when_empty(client, connection):
    connection.result = (["N"], [])

    assert client.query_one("SELECT N FROM T") is None


def test_scalar_returns_first_column(client, connection):
    connection.result = (["CNT", "ETC"], [(42, "x")])

    assert client.scalar("SELECT COUNT(*) AS CNT, 'x' AS ETC FROM T") == 42


def test_iter_batches_respects_fetch_size(client, connection):
    connection.result = (["N"], [(i,) for i in range(5)])

    batches = list(client.iter_batches("SELECT N FROM T"))

    # config.fetch_size = 2 → 2, 2, 1
    assert [len(b) for b in batches] == [2, 2, 1]
    assert list(client.iter_rows("SELECT N FROM T")) == [{"N": i} for i in range(5)]


def test_ping_ok(client, connection):
    connection.result = (["1"], [(1,)])

    assert client.ping() is True


def test_ping_false_on_error(client, connection):
    connection.raise_on_execute = "ORA-12541"

    assert client.ping() is False


def test_query_error_wraps_driver_exception(client, connection):
    connection.raise_on_execute = "TBR-15027: table not found"

    with pytest.raises(QueryError) as excinfo:
        client.query("SELECT * FROM NOPE")

    assert "TBR-15027" in str(excinfo.value)


def test_execute_commits_and_returns_rowcount(client, connection):
    connection.result = (["N"], [(1,), (2,)])

    affected = client.execute("UPDATE T SET N = 1")

    assert affected == 2
    assert connection.committed == 1


def test_execute_rolls_back_on_failure(client, connection):
    connection.raise_on_execute = "constraint violated"

    with pytest.raises(QueryError):
        client.execute("UPDATE T SET N = 1")

    assert connection.rolled_back == 1
    assert connection.committed == 0


def test_context_manager_closes_connection(config, connection):
    from conftest import FakeClient

    with FakeClient(config, connection) as db:
        connection.result = (["1"], [(1,)])
        db.scalar("SELECT 1 FROM DUAL")

    assert connection.closed is True
