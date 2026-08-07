"""조회 결과를 실제로 '활용'하는 쪽 코드.

CSV/Excel 내보내기, 집계, 콘솔 출력. pandas/openpyxl/tabulate 는 선택 의존성이라
없으면 표준 라이브러리로 대체 동작합니다.
"""

from __future__ import annotations

import csv
import logging
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from .db.base import Row

log = logging.getLogger(__name__)


# ── 내보내기 ────────────────────────────────────────────────────────────
def rows_to_csv(
    rows: Iterable[Row],
    path: str | Path,
    *,
    encoding: str = "utf-8-sig",
    columns: Sequence[str] | None = None,
) -> int:
    """dict 리스트를 CSV 로 저장하고 기록한 행 수를 반환.

    기본 인코딩이 utf-8-sig 인 이유: BOM 이 없으면 Windows Excel 이 한글을 깹니다.
    제너레이터를 그대로 넘길 수 있어 대량 결과도 스트리밍 저장됩니다.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    iterator = iter(rows)
    first = next(iterator, None)
    if first is None:
        log.warning("결과가 비어 CSV 를 만들지 않았습니다: %s", target)
        return 0

    header = list(columns) if columns else list(first.keys())

    with target.open("w", encoding=encoding, newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=header, extrasaction="ignore")
        writer.writeheader()
        count = 0
        for row in (first, *iterator):
            writer.writerow({key: _stringify(row.get(key)) for key in header})
            count += 1

    log.info("CSV 저장 완료: %s (%d행)", target, count)
    return count


def rows_to_excel(
    rows: Iterable[Row],
    path: str | Path,
    *,
    sheet_name: str = "result",
    columns: Sequence[str] | None = None,
) -> int:
    """openpyxl 로 xlsx 저장. 대량이면 CSV 를 권장합니다."""
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        raise RuntimeError(
            "openpyxl 이 없습니다. requirements-extras.txt 를 설치하세요."
        ) from exc

    materialized = list(rows)
    if not materialized:
        log.warning("결과가 비어 Excel 을 만들지 않았습니다: %s", path)
        return 0

    header = list(columns) if columns else list(materialized[0].keys())
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_name[:31]  # 엑셀 시트명 길이 제한
    sheet.append(header)
    for row in materialized:
        sheet.append([_excel_safe(row.get(key)) for key in header])

    workbook.save(target)
    log.info("Excel 저장 완료: %s (%d행)", target, len(materialized))
    return len(materialized)


def rows_to_dataframe(rows: Iterable[Row]) -> Any:
    """pandas DataFrame 변환 (선택 의존성)."""
    try:
        import pandas as pd
    except ImportError as exc:
        raise RuntimeError(
            "pandas 가 없습니다. requirements-extras.txt 를 설치하세요."
        ) from exc
    return pd.DataFrame(list(rows))


# ── 집계 ───────────────────────────────────────────────────────────────
def group_count(rows: Iterable[Row], key: str) -> dict[Any, int]:
    """특정 컬럼 기준 건수 집계. DB 에서 GROUP BY 가 가능하면 그쪽이 항상 빠릅니다."""
    counter: dict[Any, int] = defaultdict(int)
    for row in rows:
        counter[row.get(key)] += 1
    return dict(counter)


def group_sum(rows: Iterable[Row], key: str, value_key: str) -> dict[Any, Decimal]:
    """key 별 value_key 합계. 금액은 float 오차를 피하려고 Decimal 로 누적합니다."""
    totals: dict[Any, Decimal] = defaultdict(Decimal)
    for row in rows:
        raw = row.get(value_key)
        if raw is None:
            continue
        totals[row.get(key)] += raw if isinstance(raw, Decimal) else Decimal(str(raw))
    return dict(totals)


def transform(rows: Iterable[Row], fn: Callable[[Row], Row]) -> list[Row]:
    """행 단위 가공 (컬럼 추가/이름 변경 등)."""
    return [fn(row) for row in rows]


# ── 출력 ───────────────────────────────────────────────────────────────
def render_table(rows: Sequence[Row], *, max_rows: int = 50) -> str:
    """콘솔 표 문자열. tabulate 가 있으면 쓰고, 없으면 직접 정렬합니다."""
    if not rows:
        return "(결과 없음)"

    shown = rows[:max_rows]
    header = list(shown[0].keys())
    body = [[_stringify(row.get(col)) for col in header] for row in shown]

    try:
        from tabulate import tabulate

        table = tabulate(body, headers=header, tablefmt="github")
    except ImportError:
        widths = [
            max(len(header[i]), *(len(line[i]) for line in body)) for i in range(len(header))
        ]
        divider = "-+-".join("-" * w for w in widths)
        lines = [" | ".join(h.ljust(widths[i]) for i, h in enumerate(header)), divider]
        lines += [" | ".join(c.ljust(widths[i]) for i, c in enumerate(line)) for line in body]
        table = "\n".join(lines)

    if len(rows) > max_rows:
        table += f"\n... 총 {len(rows)}행 중 {max_rows}행만 표시"
    return table


# ── 내부 ───────────────────────────────────────────────────────────────
def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, bytes):
        return f"<binary {len(value)}bytes>"
    return str(value)


def _excel_safe(value: Any) -> Any:
    """openpyxl 이 직접 못 쓰는 타입만 문자열로 낮춥니다."""
    if isinstance(value, (bytes, bytearray)):
        return f"<binary {len(value)}bytes>"
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (str, int, float, datetime, date, type(None), bool)):
        return value
    return str(value)
