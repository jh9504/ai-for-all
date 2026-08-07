"""가장 기본: 접속 → SELECT → dict 로 받기.

실행: python examples/01_simple_select.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tibero_client import make_client, setup_logging  # noqa: E402
from tibero_client.service import render_table  # noqa: E402


def main() -> None:
    setup_logging()

    # with 블록을 벗어나면 커넥션이 자동으로 닫힙니다.
    with make_client() as db:
        print("서버 시각:", db.scalar("SELECT SYSDATE FROM DUAL"))
        print("접속 계정:", db.scalar("SELECT USER FROM DUAL"))

        # 결과는 컬럼명 -> 값 의 dict 리스트
        rows = db.query(
            """
            SELECT TABLE_NAME, NUM_ROWS
              FROM USER_TABLES
             ORDER BY TABLE_NAME
            """,
            limit=10,
        )
        print(render_table(rows))

        first = db.query_one("SELECT * FROM USER_TABLES")
        if first:
            print("\n첫 행의 컬럼들:", list(first.keys()))


if __name__ == "__main__":
    main()
