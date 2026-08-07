"""커넥션 풀 + 멀티스레드 조회.

JDBC(JPype) 를 스레드에서 쓸 때 주의점: 스레드마다 JVM attach 가 필요합니다.
`ensure_jvm()` 이 그 처리를 해주며, 풀에서 커넥션을 빌릴 때 자동으로 불립니다.

실행: python examples/04_pool_and_threads.py
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tibero_client import load_config, setup_logging  # noqa: E402
from tibero_client.db.pool import TiberoConnectionPool  # noqa: E402

QUERIES = [
    "SELECT COUNT(*) AS CNT FROM USER_TABLES",
    "SELECT COUNT(*) AS CNT FROM USER_TAB_COLUMNS",
    "SELECT COUNT(*) AS CNT FROM USER_INDEXES",
    "SELECT COUNT(*) AS CNT FROM USER_VIEWS",
]


def main() -> None:
    setup_logging()
    config = load_config()

    with TiberoConnectionPool(config, size=config.pool_size) as pool:

        def run(sql: str) -> tuple[str, object]:
            # JDBC 라면 여기서 스레드가 JVM 에 attach 됩니다.
            if config.driver == "jdbc":
                from tibero_client.db.jdbc import ensure_jvm

                ensure_jvm(config)

            with pool.lease() as db:
                return sql, db.scalar(sql)

        with ThreadPoolExecutor(max_workers=config.pool_size) as executor:
            for sql, value in executor.map(run, QUERIES):
                print(f"{value!s:>8}  <-  {sql}")


if __name__ == "__main__":
    main()
