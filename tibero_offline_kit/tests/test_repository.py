"""TiberoRepository SQL 생성 검증."""

from __future__ import annotations

import pytest

from tibero_client.repository import TiberoRepository, quote_identifier


@pytest.fixture
def repo(client):
    return TiberoRepository(client)


def test_quote_identifier_uppercases():
    assert quote_identifier("cust_no") == "CUST_NO"


@pytest.mark.parametrize(
    "bad",
    ["CUST; DROP TABLE X", "1TABLE", "", "CUST NO", "CUST'--", "테이블"],
)
def test_quote_identifier_rejects_injection(bad):
    with pytest.raises(ValueError):
        quote_identifier(bad)


def test_select_by_builds_bound_where(repo, connection):
    connection.result = (["CUST_NO"], [("001",)])

    repo.select_by("cust", {"branch_cd": "0101", "stat": "A"}, columns=["cust_no"], limit=10)

    sql, params = connection.executed[-1]
    assert sql == "SELECT CUST_NO FROM CUST WHERE BRANCH_CD = ? AND STAT = ?"
    assert params == ["0101", "A"]


def test_select_by_rejects_bad_table(repo):
    with pytest.raises(ValueError):
        repo.select_by("CUST; DELETE FROM CUST")


def test_fetch_page_uses_rownum_window(repo, connection):
    connection.result = (["TABLE_NAME", "RNUM"], [("A", 11), ("B", 12)])

    rows = repo.fetch_page("SELECT TABLE_NAME FROM USER_TABLES ORDER BY 1", page=3, size=5)

    sql, params = connection.executed[-1]
    assert "ROWNUM" in sql
    assert params == [15, 10]  # upper = 3*5, lower = 2*5
    # 내부용 RNUM 컬럼은 결과에서 제거됩니다
    assert all("RNUM" not in row for row in rows)


@pytest.mark.parametrize("page,size", [(0, 10), (1, 0), (-1, 5)])
def test_fetch_page_validates_arguments(repo, page, size):
    with pytest.raises(ValueError):
        repo.fetch_page("SELECT 1 FROM DUAL", page=page, size=size)


def test_count_binds_params(repo, connection):
    connection.result = (["CNT"], [(3,)])

    assert repo.count("CUST", "REG_DT >= ?", ["20260101"]) == 3

    sql, params = connection.executed[-1]
    assert sql == "SELECT COUNT(*) AS CNT FROM CUST WHERE REG_DT >= ?"
    assert params == ["20260101"]


def test_describe_table_filters_by_owner(repo, connection):
    connection.result = (["COLUMN_NAME"], [("CUST_NO",)])

    repo.describe_table("cust", owner="scott")

    sql, params = connection.executed[-1]
    assert "ALL_TAB_COLUMNS" in sql
    assert params == ["SCOTT", "CUST"]
