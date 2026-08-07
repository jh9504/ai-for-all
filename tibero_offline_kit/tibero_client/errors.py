"""프로젝트 공통 예외."""

from __future__ import annotations


class TiberoClientError(Exception):
    """이 패키지가 발생시키는 모든 예외의 최상위."""


class ConfigError(TiberoClientError):
    """설정(.env) 이 잘못됐거나 비어 있음."""


class DriverNotAvailableError(TiberoClientError):
    """JPype/JayDeBeApi 또는 pyodbc 가 설치/구성되지 않음."""


class ConnectionFailedError(TiberoClientError):
    """DB 접속 실패."""


class QueryError(TiberoClientError):
    """SQL 실행 실패."""
