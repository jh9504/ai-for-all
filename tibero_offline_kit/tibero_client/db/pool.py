"""아주 단순한 스레드 안전 커넥션 풀.

JayDeBeApi/pyodbc 모두 풀링 기능이 없어서, 배치나 웹 요청에서 매번 접속하는 비용을
줄이려면 이런 게 하나 필요합니다. 규모가 커지면 SQLAlchemy 로 갈아타세요.
"""

from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Iterator
from contextlib import contextmanager

from ..config import TiberoConfig
from .base import BaseTiberoClient

log = logging.getLogger(__name__)


class TiberoConnectionPool:
    """고정 크기 풀. `lease()` 로 빌리고 컨텍스트 종료 시 반납합니다."""

    def __init__(self, config: TiberoConfig, size: int | None = None) -> None:
        from . import make_client  # 순환 import 회피

        self._config = config
        self._size = size or config.pool_size
        self._factory = lambda: make_client(config)
        self._idle: queue.LifoQueue[BaseTiberoClient] = queue.LifoQueue(maxsize=self._size)
        self._created = 0
        self._lock = threading.Lock()
        self._closed = False

    @contextmanager
    def lease(self, timeout: float = 30.0) -> Iterator[BaseTiberoClient]:
        client = self._acquire(timeout)
        try:
            yield client
        except Exception:
            # 커넥션이 깨졌을 수 있으니 풀에 되돌리지 않고 버립니다.
            self._discard(client)
            raise
        else:
            self._release(client)

    def _acquire(self, timeout: float) -> BaseTiberoClient:
        if self._closed:
            raise RuntimeError("이미 닫힌 풀입니다")

        try:
            return self._idle.get_nowait()
        except queue.Empty:
            pass

        with self._lock:
            if self._created < self._size:
                self._created += 1
                log.debug("풀 커넥션 신규 생성 (%d/%d)", self._created, self._size)
                return self._factory().connect()

        # 정원이 찼으면 반납을 기다립니다.
        try:
            return self._idle.get(timeout=timeout)
        except queue.Empty as exc:
            raise TimeoutError(f"{timeout}초 안에 가용 커넥션을 얻지 못했습니다") from exc

    def _release(self, client: BaseTiberoClient) -> None:
        if self._closed:
            client.close()
            return
        try:
            self._idle.put_nowait(client)
        except queue.Full:  # pragma: no cover - 정상 흐름에선 발생하지 않음
            self._discard(client)

    def _discard(self, client: BaseTiberoClient) -> None:
        client.close()
        with self._lock:
            self._created -= 1

    def close(self) -> None:
        self._closed = True
        while True:
            try:
                self._idle.get_nowait().close()
            except queue.Empty:
                break
        with self._lock:
            self._created = 0

    def __enter__(self) -> TiberoConnectionPool:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()
