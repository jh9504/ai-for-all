"""자주 쓰는 SELECT 패턴 모음.

Tibero 는 Oracle 호환 문법을 따르므로 데이터 딕셔너리(ALL_TABLES 등)와 ROWNUM
페이징이 그대로 통합니다.

**중요**: 값은 반드시 `?` 바인드 파라미터로 넘기세요. 문자열 포매팅으로 SQL 을
만들면 SQL 인젝션이 됩니다. 테이블/컬럼명처럼 바인드가 불가능한 자리는
`quote_identifier()` 로 검증한 뒤에만 끼워 넣습니다.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from .db.base import BaseTiberoClient, Row

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_$#]{0,127}$")


def quote_identifier(name: str) -> str:
    """테이블/컬럼명이 안전한 식별자인지 검증하고 대문자로 정규화."""
    if not _IDENTIFIER.match(name):
        raise ValueError(f"허용되지 않는 식별자입니다: {name!r}")
    return name.upper()


class TiberoRepository:
    """조회 전용 헬퍼. 클라이언트를 주입받아 씁니다."""

    def __init__(self, client: BaseTiberoClient) -> None:
        self.db = client

    # ── 메타데이터 ──────────────────────────────────────────────────────
    def list_tables(self, owner: str | None = None) -> list[Row]:
        """접근 가능한 테이블 목록. owner 를 주면 해당 스키마만."""
        if owner:
            return self.db.query(
                """
                SELECT OWNER, TABLE_NAME, NUM_ROWS
                  FROM ALL_TABLES
                 WHERE OWNER = ?
                 ORDER BY TABLE_NAME
                """,
                [owner.upper()],
            )
        return self.db.query(
            "SELECT TABLE_NAME, NUM_ROWS FROM USER_TABLES ORDER BY TABLE_NAME"
        )

    def describe_table(self, table: str, owner: str | None = None) -> list[Row]:
        """컬럼 구조 조회."""
        if owner:
            return self.db.query(
                """
                SELECT COLUMN_ID, COLUMN_NAME, DATA_TYPE, DATA_LENGTH,
                       DATA_PRECISION, DATA_SCALE, NULLABLE
                  FROM ALL_TAB_COLUMNS
                 WHERE OWNER = ? AND TABLE_NAME = ?
                 ORDER BY COLUMN_ID
                """,
                [owner.upper(), table.upper()],
            )
        return self.db.query(
            """
            SELECT COLUMN_ID, COLUMN_NAME, DATA_TYPE, DATA_LENGTH,
                   DATA_PRECISION, DATA_SCALE, NULLABLE
              FROM USER_TAB_COLUMNS
             WHERE TABLE_NAME = ?
             ORDER BY COLUMN_ID
            """,
            [table.upper()],
        )

    def count(self, table: str, where: str = "", params: Sequence[Any] | None = None) -> int:
        """건수 조회. where 는 개발자가 작성한 리터럴만 넣고 값은 params 로."""
        sql = f"SELECT COUNT(*) AS CNT FROM {quote_identifier(table)}"
        if where:
            sql += f" WHERE {where}"
        return int(self.db.scalar(sql, params) or 0)

    # ── 조회 ───────────────────────────────────────────────────────────
    def select_by(
        self,
        table: str,
        filters: Mapping[str, Any] | None = None,
        *,
        columns: Sequence[str] | None = None,
        order_by: str | None = None,
        limit: int | None = None,
    ) -> list[Row]:
        """등가 조건 기반의 간단 조회.

        >>> repo.select_by("CUST", {"BRANCH_CD": "0101"}, columns=["CUST_NO", "NM"], limit=100)
        """
        table_sql = quote_identifier(table)
        column_sql = ", ".join(quote_identifier(c) for c in columns) if columns else "*"

        sql = f"SELECT {column_sql} FROM {table_sql}"
        params: list[Any] = []

        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(f"{quote_identifier(key)} = ?")
                params.append(value)
            sql += " WHERE " + " AND ".join(conditions)

        if order_by:
            sql += f" ORDER BY {quote_identifier(order_by)}"

        return self.db.query(sql, params, limit=limit)

    def fetch_page(
        self,
        sql: str,
        params: Sequence[Any] | None = None,
        *,
        page: int = 1,
        size: int = 100,
    ) -> list[Row]:
        """ROWNUM 기반 페이징 (Oracle/Tibero 공통 관용구).

        page 는 1부터 시작합니다. 원본 SQL 에 ORDER BY 가 있어야 결과가 안정적입니다.
        """
        if page < 1 or size < 1:
            raise ValueError("page 와 size 는 1 이상이어야 합니다")

        upper = page * size
        lower = (page - 1) * size

        paged_sql = f"""
            SELECT * FROM (
                SELECT inner_query.*, ROWNUM AS RNUM
                  FROM ( {sql} ) inner_query
                 WHERE ROWNUM <= ?
            ) WHERE RNUM > ?
        """
        rows = self.db.query(paged_sql, [*(params or []), upper, lower])
        for row in rows:
            row.pop("RNUM", None)
        return rows

    def iter_all(
        self, sql: str, params: Sequence[Any] | None = None, *, batch: int | None = None
    ):
        """대량 조회를 제너레이터로. 수백만 건도 메모리 안 터집니다."""
        yield from self.db.iter_rows(sql, params, size=batch)
