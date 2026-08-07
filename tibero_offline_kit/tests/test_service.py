"""service 모듈(내보내기/집계) 검증."""

from __future__ import annotations

import csv
from datetime import datetime
from decimal import Decimal

from tibero_client.service import (
    group_count,
    group_sum,
    render_table,
    rows_to_csv,
)

ROWS = [
    {"BRANCH": "0101", "AMT": Decimal("1000.50"), "REG_DT": datetime(2026, 8, 7, 9, 30)},
    {"BRANCH": "0101", "AMT": Decimal("2000.25"), "REG_DT": datetime(2026, 8, 7, 10, 0)},
    {"BRANCH": "0202", "AMT": Decimal("500.00"), "REG_DT": None},
]


def test_rows_to_csv_writes_header_and_rows(tmp_path):
    target = tmp_path / "out.csv"

    written = rows_to_csv(ROWS, target)

    assert written == 3
    with target.open(encoding="utf-8-sig", newline="") as fp:
        records = list(csv.DictReader(fp))

    assert [r["BRANCH"] for r in records] == ["0101", "0101", "0202"]
    assert records[0]["REG_DT"] == "2026-08-07 09:30:00"
    assert records[2]["REG_DT"] == ""  # None 은 빈 문자열


def test_rows_to_csv_accepts_generator(tmp_path):
    target = tmp_path / "gen.csv"

    assert rows_to_csv((row for row in ROWS), target) == 3


def test_rows_to_csv_skips_empty_result(tmp_path):
    target = tmp_path / "empty.csv"

    assert rows_to_csv([], target) == 0
    assert not target.exists()


def test_rows_to_csv_honours_column_subset(tmp_path):
    target = tmp_path / "subset.csv"

    rows_to_csv(ROWS, target, columns=["BRANCH"])

    with target.open(encoding="utf-8-sig") as fp:
        assert fp.readline().strip() == "BRANCH"


def test_group_count():
    assert group_count(ROWS, "BRANCH") == {"0101": 2, "0202": 1}


def test_group_sum_uses_decimal():
    totals = group_sum(ROWS, "BRANCH", "AMT")

    assert totals == {"0101": Decimal("3000.75"), "0202": Decimal("500.00")}
    assert isinstance(totals["0101"], Decimal)


def test_render_table_handles_empty():
    assert render_table([]) == "(결과 없음)"


def test_render_table_truncates():
    rows = [{"N": i} for i in range(100)]

    output = render_table(rows, max_rows=10)

    assert "총 100행 중 10행만 표시" in output
