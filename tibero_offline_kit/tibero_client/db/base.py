"""드라이버 공통 인터페이스.

JDBC(JayDeBeApi)와 ODBC(pyodbc) 모두 DB-API 2.0 + qmark 파라미터 스타일(`?`)이라
조회 로직을 한 곳에 모아둘 수 있습니다. 드라이버별 차이는 `_connect`/`_normalize`
두 훅에서만 흡수합니다.
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Iterator, Sequence
from typing import Any, Self

from ..config import TiberoConfig
from ..errors import QueryError

log = logging.getLogger(__name__)

Row = dict[str, Any]
Params = Sequence[Any] | None


class BaseTiberoClient(ABC):
    """단일 커넥션을 감싸는 조회 클라이언트."""

    def __init__(self, config: TiberoConfig) -> None:
        self.config = config
        self._conn: Any = None

    # ── 드라이버별 훅 ────────────────────────────────────────────────────
    @abstractmethod
    def _connect(self) -> Any:
        """DB-API 커넥션 객체를 반환."""

    def _normalize(self, value: Any) -> Any:
        """드라이버 고유 타입을 파이썬 표준 타입으로 변환."""
        return value

    # ── 수명주기 ────────────────────────────────────────────────────────
    def connect(self) -> Self:
        if self._conn is None:
            started = time.perf_counter()
            self._conn = self._connect()
            log.info(
                "Tibero 접속 완료 (%s, %.0fms) %s",
                self.config.driver,
                (time.perf_counter() - started) * 1000,
                f"{self.config.host}:{self.config.port}/{self.config.dbname}",
            )
        return self

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:  # noqa: BLE001 - 종료 실패는 로그만 남기고 삼킴
                log.warning("커넥션 종료 중 오류", exc_info=True)
            finally:
                self._conn = None

    def __enter__(self) -> Self:
        return self.connect()

    def __exit__(self, *_exc: object) -> None:
        self.close()

    @property
    def raw_connection(self) -> Any:
        """드라이버 원본 커넥션. pandas.read_sql 등에 넘길 때 사용."""
        return self.connect()._conn

    # ── 조회 ────────────────────────────────────────────────────────────
    def query(self, sql: str, params: Params = None, *, limit: int | None = None) -> list[Row]:
        """SELECT 결과 전체를 dict 리스트로 반환.

        건수가 크면 메모리를 그대로 먹으니 `iter_batches` 를 쓰세요.
        """
        with self._cursor(sql, params) as (cur, columns):
            raw = cur.fetchmany(limit) if limit else cur.fetchall()
            return [self._to_row(columns, record) for record in raw]

    def query_one(self, sql: str, params: Params = None) -> Row | None:
        """첫 행만 반환. 없으면 None."""
        with self._cursor(sql, params) as (cur, columns):
            record = cur.fetchone()
            return self._to_row(columns, record) if record is not None else None

    def scalar(self, sql: str, params: Params = None) -> Any:
        """첫 행 첫 컬럼 값만 반환. COUNT(*) 같은 데 씁니다."""
        row = self.query_one(sql, params)
        return next(iter(row.values())) if row else None

    def iter_batches(
        self, sql: str, params: Params = None, *, size: int | None = None
    ) -> Iterator[list[Row]]:
        """대량 조회용. fetch_size 단위로 끊어서 흘려보냅니다."""
        batch_size = size or self.config.fetch_size
        with self._cursor(sql, params) as (cur, columns):
            while True:
                records = cur.fetchmany(batch_size)
                if not records:
                    return
                yield [self._to_row(columns, record) for record in records]

    def iter_rows(self, sql: str, params: Params = None, *, size: int | None = None) -> Iterator[Row]:
        """`iter_batches` 를 한 행씩 펼친 버전."""
        for batch in self.iter_batches(sql, params, size=size):
            yield from batch

    def execute(self, sql: str, params: Params = None, *, commit: bool = True) -> int:
        """INSERT/UPDATE/DELETE/DDL. 영향 행 수를 반환."""
        conn = self.connect()._conn
        cur = conn.cursor()
        try:
            if params:
                cur.execute(sql, list(params))
            else:
                cur.execute(sql)
            affected = cur.rowcount
            if commit:
                conn.commit()
            return affected
        except Exception as exc:
            conn.rollback()
            raise QueryError(f"SQL 실행 실패: {_shorten(sql)}\n  원인: {exc}") from exc
        finally:
            _safe_close(cur)

    def ping(self) -> bool:
        """접속 확인용 가벼운 쿼리."""
        try:
            return self.scalar("SELECT 1 FROM DUAL") is not None
        except Exception:  # noqa: BLE001
            log.warning("ping 실패", exc_info=True)
            return False

    # ── 내부 ────────────────────────────────────────────────────────────
    def _cursor(self, sql: str, params: Params) -> _CursorContext:
        return _CursorContext(self, sql, params)

    def _to_row(self, columns: list[str], record: Sequence[Any]) -> Row:
        return {name: self._normalize(value) for name, value in zip(columns, record, strict=False)}


class _CursorContext:
    """execute → description 파싱 → 정리까지 묶은 컨텍스트 매니저."""

    def __init__(self, client: BaseTiberoClient, sql: str, params: Params) -> None:
        self._client = client
        self._sql = sql
        self._params = params
        self._cur: Any = None

    def __enter__(self) -> tuple[Any, list[str]]:
        conn = self._client.connect()._conn
        self._cur = conn.cursor()
        try:
            started = time.perf_counter()
            if self._params:
                self._cur.execute(self._sql, list(self._params))
            else:
                self._cur.execute(self._sql)
            log.debug("SQL %.0fms | %s", (time.perf_counter() - started) * 1000, _shorten(self._sql))
        except Exception as exc:
            _safe_close(self._cur)
            raise QueryError(f"SQL 실행 실패: {_shorten(self._sql)}\n  원인: {exc}") from exc

        description = self._cur.description or []
        columns = [str(col[0]) for col in description]
        return self._cur, columns

    def __exit__(self, *_exc: object) -> None:
        _safe_close(self._cur)


def _safe_close(cur: Any) -> None:
    if cur is None:
        return
    try:
        cur.close()
    except Exception:  # noqa: BLE001
        pass


def _shorten(sql: str, width: int = 200) -> str:
    flat = " ".join(sql.split())
    return flat if len(flat) <= width else flat[:width] + " ..."
