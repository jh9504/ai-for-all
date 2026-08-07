"""대량 조회 → CSV/Excel 내보내기.

수백만 건을 `query()` 로 한 번에 받으면 메모리가 터집니다. `iter_rows()` 로
스트리밍하면서 바로 파일에 흘려보내세요.

실행: python examples/03_bulk_export.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tibero_client import make_client, setup_logging  # noqa: E402
from tibero_client.service import group_count, rows_to_csv, rows_to_excel  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent.parent / "out"

SQL = """
SELECT TABLE_NAME, NUM_ROWS, TABLESPACE_NAME
  FROM USER_TABLES
 ORDER BY TABLE_NAME
"""


def main() -> None:
    setup_logging()

    with make_client() as db:
        # 1) 스트리밍 CSV — 메모리에 전체를 올리지 않습니다
        written = rows_to_csv(db.iter_rows(SQL), OUT_DIR / "tables.csv")
        print(f"CSV {written}행")

        # 2) Excel 은 openpyxl 특성상 전체를 메모리에 올립니다. 수만 건 이하에서만.
        rows = db.query(SQL)
        rows_to_excel(rows, OUT_DIR / "tables.xlsx", sheet_name="tables")

        # 3) 배치 단위 처리 — 건별 후속 작업(파일 분할, API 전송 등)에 유용
        for index, batch in enumerate(db.iter_batches(SQL, size=100), start=1):
            print(f"배치 {index}: {len(batch)}건")

        # 4) 파이썬에서 집계 (가능하면 DB GROUP BY 가 더 빠릅니다)
        print("테이블스페이스별 건수:", group_count(rows, "TABLESPACE_NAME"))


if __name__ == "__main__":
    main()
