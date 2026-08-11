#!/usr/bin/env python3
"""Tibero 드라이버 설치 검증 — 계층별로 아래에서 위로 확인합니다.

    python verify_tibero.py --host 10.0.0.10 --database tibero \
                            --user 사용자 --password 비밀번호

    # DSN(tbdsn.tbr + odbc.ini) 방식
    python verify_tibero.py --dsn TIBERO_DSN --user 사용자 --password 비밀번호

어느 단계에서 멈추는지가 곧 원인입니다. 실패한 단계마다 확인할 항목을 함께 출력합니다.
"""

from __future__ import annotations

import argparse
import os
import sys

# Tibero client 는 환경변수를 프로세스 시작 시점에 읽으므로 pyodbc import 보다 먼저 설정합니다.
# pyodbc 5.x + Tibero 7 조합에서 UCS2 가 아니면 로그인 단계에서 실패합니다.
os.environ.setdefault("TBCLI_WCHAR_TYPE", "UCS2")
os.environ.setdefault("TB_NLS_LANG", "UTF8")

OK = "\033[1;32m[ OK ]\033[0m"
NG = "\033[1;31m[FAIL]\033[0m"
INFO = "\033[1;34m[INFO]\033[0m"


def fail(step: str, err: object, hints: list[str]) -> None:
    print(f"{NG} {step}")
    print(f"       {err}")
    print("       확인할 것:")
    for h in hints:
        print(f"         - {h}")
    sys.exit(1)


def step_env() -> None:
    print(f"{INFO} 환경변수")
    for key in (
        "TB_HOME",
        "LD_LIBRARY_PATH",
        "TB_NLS_LANG",
        "TBCLI_WCHAR_TYPE",
        "ODBCSYSINI",
        "ODBCINI",
    ):
        print(f"       {key} = {os.environ.get(key, '(미설정)')}")

    tb_home = os.environ.get("TB_HOME")
    if not tb_home:
        print(
            f"{NG} TB_HOME 이 설정되지 않았습니다. "
            "`source /etc/profile.d/tibero.sh` 를 먼저 실행하세요."
        )
        sys.exit(1)

    driver_so = os.path.join(tb_home, "client", "lib", "libtbodbc.so")
    if not os.path.isfile(driver_so):
        fail(
            "Tibero ODBC 드라이버 파일",
            f"{driver_so} 없음",
            [
                "TB_HOME 경로가 맞는지",
                f"find {tb_home} -name 'libtbodbc.so'",
            ],
        )
    print(f"{OK} 드라이버 파일 존재: {driver_so}")


def step_import():
    try:
        import pyodbc
    except ImportError as e:
        fail(
            "pyodbc 임포트",
            e,
            [
                "libodbc.so.2 설치 여부:  dpkg -l | grep libodbc2",
                "pyodbc 휠이 cp313 용인지 (python -V 와 일치해야 함)",
                "venv 를 활성화했는지",
            ],
        )
    print(f"{OK} pyodbc {pyodbc.version} 임포트")
    return pyodbc


def step_driver_registered(pyodbc) -> None:
    drivers = pyodbc.drivers()
    print(f"{INFO} unixODBC 에 등록된 드라이버: {drivers or '(없음)'}")
    if "Tibero" not in drivers:
        fail(
            "드라이버 등록",
            "odbcinst 에 [Tibero] 항목이 없습니다.",
            [
                "odbcinst -q -d       (등록 목록)",
                "odbcinst -j          (읽고 있는 ini 경로)",
                "ODBCSYSINI 가 odbcinst.ini 가 있는 디렉터리를 가리키는지",
            ],
        )
    print(f"{OK} [Tibero] 드라이버 등록됨")


def build_conn_str(args: argparse.Namespace) -> str:
    if args.dsn:
        return f"DSN={args.dsn};UID={args.user};PWD={args.password}"
    return (
        f"DRIVER={{{args.driver}}};"
        f"Server={args.host};Port={args.port};Database={args.database};"
        f"UID={args.user};PWD={args.password}"
    )


def redact(conn_str: str) -> str:
    return ";".join(
        "PWD=********" if p.upper().startswith("PWD=") else p
        for p in conn_str.split(";")
    )


def step_connect(pyodbc, conn_str: str):
    print(f"{INFO} 접속 문자열: {redact(conn_str)}")
    try:
        conn = pyodbc.connect(conn_str, timeout=10)
    except Exception as e:  # pyodbc.Error 를 포함한 모든 실패를 안내와 함께 보고
        fail(
            "Tibero 접속",
            e,
            [
                "'Can't open lib' → ldd $TB_HOME/client/lib/libtbodbc.so | grep 'not found'",
                "로그인 실패(Tibero 7) → TBCLI_WCHAR_TYPE=UCS2 확인",
                "타임아웃 → WSL2 NAT 문제. .wslconfig 의 networkingMode=mirrored 검토",
                "호스트명 해석 실패 → /etc/hosts 에 서버 직접 등록",
                "먼저 tbsql / isql 로 같은 정보가 되는지 비교",
            ],
        )
    print(f"{OK} 접속 성공")
    return conn


def step_query(conn) -> None:
    cur = conn.cursor()

    cur.execute("SELECT 1 FROM DUAL")
    assert cur.fetchone()[0] == 1
    print(f"{OK} SELECT 1 FROM DUAL")

    try:
        cur.execute("SELECT * FROM V$VERSION")
        cols = [d[0] for d in cur.description]
        for row in cur.fetchall():
            print(f"{INFO} " + ", ".join(f"{c}={v}" for c, v in zip(cols, row)))
    except Exception as e:
        print(f"{INFO} V$VERSION 조회 생략 (권한 부족일 수 있음): {e}")

    # 한글 왕복 — TB_NLS_LANG 이 서버 캐릭터셋과 어긋나면 여기서 깨집니다.
    sample = "한글 인코딩 확인"
    cur.execute("SELECT ? FROM DUAL", sample)
    got = cur.fetchone()[0]
    if got == sample:
        print(f"{OK} 한글 왕복 정상: {got!r}")
    else:
        print(f"{NG} 한글이 깨집니다: 보냄={sample!r} 받음={got!r}")
        print("       → TB_NLS_LANG 을 서버 캐릭터셋에 맞추세요.")
        print("       → 서버: SELECT * FROM V$NLS_PARAMETERS "
              "WHERE PARAMETER LIKE '%CHARACTERSET%';")

    cur.close()


def step_sqlalchemy(args: argparse.Namespace) -> None:
    try:
        import sqlalchemy
    except ImportError:
        print(f"{INFO} SQLAlchemy 미설치 — dialect 검증 생략")
        return

    major = int(sqlalchemy.__version__.split(".")[0])
    if major >= 2:
        print(
            f"{INFO} SQLAlchemy {sqlalchemy.__version__} 설치됨. "
            "sqlalchemy-tibero 는 SQLAlchemy<2 를 요구하므로 dialect 검증을 건너뜁니다. "
            "(pyodbc 직접 사용은 위에서 이미 검증됨)"
        )
        return

    try:
        import sqlalchemy_tibero  # noqa: F401
    except ImportError:
        print(f"{INFO} sqlalchemy-tibero 미설치 — dialect 검증 생략")
        return

    from sqlalchemy import create_engine, text

    if args.dsn:
        url = f"tibero+pyodbc://{args.user}:{args.password}@{args.dsn}"
    else:
        url = (
            f"tibero+pyodbc://{args.user}:{args.password}"
            f"@{args.host}:{args.port}/{args.database}?driver={args.driver}"
        )

    try:
        engine = create_engine(url)
        with engine.connect() as conn:
            assert conn.execute(text("SELECT 1 FROM DUAL")).scalar() == 1
    except Exception as e:
        fail(
            "SQLAlchemy dialect",
            e,
            [
                f"SQLAlchemy 버전: {sqlalchemy.__version__} (1.4.x 여야 함)",
                "URL 형식: tibero+pyodbc://user:pw@host:port/db?driver=Tibero",
                "DSN 방식은 database 없이: tibero+pyodbc://user:pw@DSN이름",
            ],
        )
    print(f"{OK} SQLAlchemy {sqlalchemy.__version__} + tibero+pyodbc dialect")


def main() -> None:
    p = argparse.ArgumentParser(
        description="Tibero 드라이버 설치 검증",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--host", help="Tibero 서버 호스트 (DSN-less 방식)")
    p.add_argument("--port", default="8629", help="기본 8629")
    p.add_argument("--database", help="DB 이름 (DSN-less 방식)")
    p.add_argument("--dsn", help="odbc.ini 의 DSN 이름 (DSN 방식)")
    p.add_argument("--driver", default="Tibero", help="odbcinst.ini 의 드라이버 이름")
    p.add_argument("--user", required=True)
    p.add_argument("--password", required=True)
    args = p.parse_args()

    if not args.dsn and not (args.host and args.database):
        p.error("--dsn 또는 (--host 와 --database) 중 하나는 필요합니다.")

    step_env()
    pyodbc = step_import()
    step_driver_registered(pyodbc)
    conn = step_connect(pyodbc, build_conn_str(args))
    try:
        step_query(conn)
    finally:
        conn.close()
    step_sqlalchemy(args)

    print()
    print(f"{OK} 모든 검증 통과 — Tibero 드라이버가 정상 동작합니다.")


if __name__ == "__main__":
    main()
