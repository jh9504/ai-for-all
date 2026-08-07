"""DB 없이 돌릴 수 있는 테스트용 가짜 드라이버.

폐쇄망에 반입한 뒤 실제 Tibero 없이도 코드가 살아있는지 확인할 수 있습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tibero_client.config import TiberoConfig  # noqa: E402
from tibero_client.db.base import BaseTiberoClient  # noqa: E402


class FakeCursor:
    def __init__(self, connection: FakeConnection) -> None:
        self._conn = connection
        self.description: list[tuple[str, ...]] | None = None
        self.rowcount = -1
        self._rows: list[tuple[Any, ...]] = []
        self._position = 0
        self.closed = False

    def execute(self, sql: str, params: list[Any] | None = None) -> None:
        self._conn.executed.append((" ".join(sql.split()), list(params or [])))
        if self._conn.raise_on_execute:
            raise RuntimeError(self._conn.raise_on_execute)

        columns, rows = self._conn.result
        self.description = [(name,) for name in columns]
        self._rows = list(rows)
        self._position = 0
        self.rowcount = len(self._rows)

    def fetchone(self) -> tuple[Any, ...] | None:
        if self._position >= len(self._rows):
            return None
        row = self._rows[self._position]
        self._position += 1
        return row

    def fetchmany(self, size: int) -> list[tuple[Any, ...]]:
        chunk = self._rows[self._position : self._position + size]
        self._position += len(chunk)
        return chunk

    def fetchall(self) -> list[tuple[Any, ...]]:
        chunk = self._rows[self._position :]
        self._position = len(self._rows)
        return chunk

    def close(self) -> None:
        self.closed = True


class FakeConnection:
    def __init__(self) -> None:
        self.result: tuple[list[str], list[tuple[Any, ...]]] = ([], [])
        self.executed: list[tuple[str, list[Any]]] = []
        self.raise_on_execute: str | None = None
        self.committed = 0
        self.rolled_back = 0
        self.closed = False

    def cursor(self) -> FakeCursor:
        return FakeCursor(self)

    def commit(self) -> None:
        self.committed += 1

    def rollback(self) -> None:
        self.rolled_back += 1

    def close(self) -> None:
        self.closed = True


class FakeClient(BaseTiberoClient):
    def __init__(self, config: TiberoConfig, connection: FakeConnection) -> None:
        super().__init__(config)
        self._fake = connection

    def _connect(self) -> FakeConnection:
        return self._fake


@pytest.fixture
def config() -> TiberoConfig:
    return TiberoConfig(
        host="10.0.0.1",
        port=4030,
        dbname="tibero",
        user="scott",
        password="tiger",
        fetch_size=2,
    )


@pytest.fixture
def connection() -> FakeConnection:
    return FakeConnection()


@pytest.fixture
def client(config: TiberoConfig, connection: FakeConnection) -> FakeClient:
    return FakeClient(config, connection)
