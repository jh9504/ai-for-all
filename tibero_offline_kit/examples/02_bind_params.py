"""바인드 파라미터와 페이징.

JDBC/ODBC 둘 다 `?` 자리표시자를 씁니다. 값은 절대 문자열로 이어붙이지 마세요.

실행: python examples/02_bind_params.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tibero_client import make_client, setup_logging  # noqa: E402
from tibero_client.repository import TiberoRepository  # noqa: E402
from tibero_client.service import render_table  # noqa: E402

TABLE = "USER_TABLES"  # 실제 업무 테이블명으로 바꿔 쓰세요


def main() -> None:
    setup_logging()

    with make_client() as db:
        repo = TiberoRepository(db)

        # 1) 단일 값 바인딩
        rows = db.query(
            "SELECT TABLE_NAME FROM USER_TABLES WHERE TABLE_NAME LIKE ?",
            ["%TAB%"],
            limit=5,
        )
        print("LIKE 조건:", [r["TABLE_NAME"] for r in rows])

        # 2) IN 절은 자리표시자를 개수만큼 만들어야 합니다
        names = ["USER_TABLES", "USER_TAB_COLUMNS"]
        placeholders = ", ".join("?" for _ in names)
        rows = db.query(
            f"SELECT TABLE_NAME FROM USER_TABLES WHERE TABLE_NAME IN ({placeholders})",
            names,
        )
        print("IN 조건:", [r["TABLE_NAME"] for r in rows])

        # 3) 날짜 조건 — 문자열 비교가 필요하면 TO_CHAR/TO_DATE 로 맞춰줍니다
        today = date.today().strftime("%Y%m%d")
        print("오늘 날짜 파라미터 예시:", today)

        # 4) ROWNUM 페이징 (ORDER BY 가 있어야 페이지가 안 흔들립니다)
        page2 = repo.fetch_page(
            "SELECT TABLE_NAME, NUM_ROWS FROM USER_TABLES ORDER BY TABLE_NAME",
            page=2,
            size=5,
        )
        print("\n2페이지:")
        print(render_table(page2))

        # 5) 헬퍼로 등가 조회
        described = repo.describe_table(TABLE)
        print(f"\n{TABLE} 구조:")
        print(render_table(described, max_rows=15))


if __name__ == "__main__":
    main()
