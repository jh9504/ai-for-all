"""커맨드라인 도구.

    python -m tibero_client.cli ping
    python -m tibero_client.cli tables --owner SCOTT
    python -m tibero_client.cli describe CUST
    python -m tibero_client.cli query "SELECT * FROM CUST WHERE BRANCH_CD = ?" -p 0101
    python -m tibero_client.cli export "SELECT * FROM TRAN_HIST" -o out/tran.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .db import make_client
from .errors import TiberoClientError
from .logging_conf import setup_logging
from .repository import TiberoRepository
from .service import render_table, rows_to_csv, rows_to_excel


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tibero-client",
        description="Tibero 조회 CLI (폐쇄망용)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--env-file", help=".env 경로 (기본: 프로젝트 루트의 .env)")
    parser.add_argument("--log-level", default=None, help="DEBUG/INFO/WARNING")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("ping", help="접속 확인 (SELECT 1 FROM DUAL)")

    tables = sub.add_parser("tables", help="테이블 목록")
    tables.add_argument("--owner", help="스키마 소유자 (생략 시 접속 계정)")

    describe = sub.add_parser("describe", help="테이블 컬럼 구조")
    describe.add_argument("table")
    describe.add_argument("--owner")

    query = sub.add_parser("query", help="SELECT 실행 후 콘솔 출력")
    _add_sql_args(query)
    query.add_argument("--limit", type=int, default=50, help="가져올 최대 행 수 (기본 50)")

    export = sub.add_parser("export", help="SELECT 결과를 CSV/XLSX 로 저장")
    _add_sql_args(export)
    export.add_argument("-o", "--output", required=True, help="출력 파일 (.csv 또는 .xlsx)")
    export.add_argument(
        "--encoding", default="utf-8-sig", help="CSV 인코딩 (기본 utf-8-sig, 사내표준이면 cp949)"
    )

    return parser


def _add_sql_args(parser: argparse.ArgumentParser) -> None:
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("sql", nargs="?", help="실행할 SELECT 문")
    source.add_argument("-f", "--sql-file", help="SQL 이 담긴 파일 경로")
    parser.add_argument(
        "-p", "--param", action="append", default=[], dest="params",
        help="바인드 파라미터(?) 값. 순서대로 여러 번 지정",
    )


def _resolve_sql(args: argparse.Namespace) -> str:
    if args.sql_file:
        return Path(args.sql_file).read_text(encoding="utf-8")
    return args.sql


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)

    try:
        config = load_config(args.env_file)

        if args.command == "ping":
            with make_client(config) as db:
                ok = db.ping()
            print(f"{config.masked()}\n접속 {'성공' if ok else '실패'}")
            return 0 if ok else 1

        with make_client(config) as db:
            repo = TiberoRepository(db)

            if args.command == "tables":
                print(render_table(repo.list_tables(args.owner), max_rows=500))
                return 0

            if args.command == "describe":
                rows = repo.describe_table(args.table, args.owner)
                if not rows:
                    print(f"테이블을 찾을 수 없습니다: {args.table}", file=sys.stderr)
                    return 1
                print(render_table(rows, max_rows=500))
                return 0

            sql = _resolve_sql(args)

            if args.command == "query":
                rows = db.query(sql, args.params or None, limit=args.limit)
                print(render_table(rows, max_rows=args.limit))
                print(f"\n{len(rows)}행")
                return 0

            if args.command == "export":
                output = Path(args.output)
                if output.suffix.lower() == ".xlsx":
                    written = rows_to_excel(db.query(sql, args.params or None), output)
                else:
                    # CSV 는 스트리밍이라 대량 결과도 메모리에 다 안 올립니다.
                    written = rows_to_csv(
                        db.iter_rows(sql, args.params or None), output, encoding=args.encoding
                    )
                print(f"{output} 저장 완료 ({written}행)")
                return 0

        return 1

    except TiberoClientError as exc:
        print(f"[오류] {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\n중단됨", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
