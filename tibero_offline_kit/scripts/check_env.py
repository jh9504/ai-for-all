#!/usr/bin/env python3
"""폐쇄망 환경 점검 스크립트.

의존성이 하나도 안 깔린 상태에서도 돌아가야 하므로 표준 라이브러리만 씁니다.

    python scripts/check_env.py            # 구성만 점검
    python scripts/check_env.py --connect  # 실제 Tibero 접속까지 시도
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

OK = "  [OK]  "
WARN = "  [경고] "
FAIL = "  [실패] "


def section(title: str) -> None:
    print(f"\n── {title} " + "─" * max(0, 56 - len(title)))


def check_python() -> bool:
    section("Python")
    version = sys.version_info
    print(f"  버전   : {platform.python_version()} ({sys.executable})")
    print(f"  플랫폼 : {platform.system()} {platform.machine()}")
    print(f"  venv   : {'예' if sys.prefix != sys.base_prefix else '아니오'}")

    if (version.major, version.minor) == (3, 13):
        print(OK + "Python 3.13 확인")
        return True
    print(WARN + f"3.13 이 아닙니다 ({platform.python_version()}). cp313 휠은 설치되지 않습니다.")
    return False


def check_packages() -> bool:
    section("파이썬 패키지")
    required = ["jpype", "jaydebeapi", "dotenv", "yaml"]
    optional = ["pyodbc", "pytibero", "pandas", "openpyxl", "tabulate", "rich", "pytest"]

    missing_required = []
    for name in required + optional:
        found = importlib.util.find_spec(name) is not None
        tag = "필수" if name in required else "선택"
        print(f"{OK if found else (FAIL if name in required else WARN)}{name:<12} ({tag})")
        if not found and name in required:
            missing_required.append(name)

    if missing_required:
        print(f"\n  → pip install --no-index --find-links={ROOT}/wheelhouse -r requirements.txt")
        return False
    return True


def check_java() -> bool:
    """JDBC 경로에 필요한 JRE 점검."""
    section("Java (JDBC 경로)")

    java_home = os.environ.get("JAVA_HOME", "")
    print(f"  JAVA_HOME: {java_home or '(미설정)'}")

    java_bin = shutil.which("java")
    if not java_bin and java_home:
        candidate = Path(java_home) / "bin" / "java"
        java_bin = str(candidate) if candidate.exists() else None

    if not java_bin:
        print(FAIL + "java 실행파일을 찾을 수 없습니다.")
        print("       → apt: openjdk-17-jre-headless / 또는 runtime/README.md 참고")
        return False

    try:
        result = subprocess.run(
            [java_bin, "-version"], capture_output=True, text=True, timeout=20, check=False
        )
        # JAVA_TOOL_OPTIONS 가 설정돼 있으면 "Picked up ..." 줄이 먼저 나옵니다.
        lines = (result.stderr or result.stdout).strip().splitlines()
        banner = next((line for line in lines if "version" in line), lines[0])
        print(OK + f"{java_bin} — {banner.strip()}")
    except (OSError, subprocess.SubprocessError, IndexError) as exc:
        print(FAIL + f"java -version 실행 실패: {exc}")
        return False

    # JPype 가 libjvm.so 를 찾을 수 있는지가 실제 관건입니다.
    if importlib.util.find_spec("jpype") is not None:
        try:
            import jpype

            print(OK + f"libjvm: {jpype.getDefaultJVMPath()}")
        except Exception as exc:  # noqa: BLE001
            print(FAIL + f"JPype 가 libjvm.so 를 못 찾습니다: {exc}")
            print("       → JAVA_HOME 을 JRE 루트로 설정하세요.")
            return False
    return True


def check_jdbc_jar() -> bool:
    section("Tibero JDBC 드라이버")
    configured = os.environ.get("TIBERO_JDBC_JAR", "./drivers/tibero7-jdbc.jar")
    jar = Path(configured)
    if not jar.is_absolute():
        jar = (ROOT / jar).resolve()

    if jar.is_file():
        print(OK + f"{jar} ({jar.stat().st_size // 1024} KB)")
        return True

    found = sorted((ROOT / "drivers").glob("*.jar"))
    if found:
        print(WARN + f"{jar} 는 없지만 drivers/ 에 다른 jar 가 있습니다: {[f.name for f in found]}")
        print("       → .env 의 TIBERO_JDBC_JAR 경로를 맞춰주세요.")
        return False

    print(FAIL + f"{jar} 없음")
    print("       → cp $TB_HOME/client/lib/jar/tibero7-jdbc.jar drivers/")
    return False


def check_odbc() -> bool:
    section("ODBC (선택 경로)")
    odbcinst = shutil.which("odbcinst")
    if not odbcinst:
        print(WARN + "unixODBC 미설치 (JDBC 만 쓸 거면 무시해도 됩니다)")
        return True

    for args, label in (
        (["-j"], "설정 파일 위치"),
        (["-q", "-d"], "등록된 드라이버"),
        (["-q", "-s"], "등록된 DSN"),
    ):
        result = subprocess.run(
            [odbcinst, *args], capture_output=True, text=True, timeout=20, check=False
        )
        output = (result.stdout or "").strip() or "(없음)"
        print(f"  {label}:")
        for line in output.splitlines():
            print(f"    {line}")

    print("  " + ("→ Tibero 드라이버가 위 목록에 없으면 conf/odbcinst.ini.sample 참고"))
    return True


def check_pytibero() -> bool:
    """pytibero 경로 점검 (선택)."""
    section("pytibero (선택 경로)")
    if importlib.util.find_spec("pytibero") is None:
        print(WARN + "pytibero 미설치 (JDBC/ODBC 만 쓸 거면 무시해도 됩니다)")
        return True

    try:
        import pytibero

        print(OK + f"pytibero {pytibero.__version__} (paramstyle={pytibero.paramstyle})")
    except Exception as exc:  # noqa: BLE001
        print(FAIL + f"pytibero import 실패: {exc}")
        return False

    backend = os.environ.get("TIBERO_PYTIBERO_BACKEND", "pyodbc").lower()
    print(f"  백엔드 : {backend}")
    if backend == "pyodbc":
        has_pyodbc = importlib.util.find_spec("pyodbc") is not None
        print((OK if has_pyodbc else FAIL) + "pyodbc (pytibero 의 pyodbc 백엔드가 요구)")
        print("       → unixODBC + libtbodbc.so 등록도 함께 필요합니다.")
        return has_pyodbc

    library = os.environ.get("TIBERO_TBCLI_LIBRARY", "")
    if library:
        exists = Path(library).is_file()
        print((OK if exists else FAIL) + f"libtbcli.so: {library}")
        return exists
    print(WARN + "TIBERO_TBCLI_LIBRARY 미지정 — pytibero 기본 탐색 경로에 의존합니다.")
    print("       → 보통 $TB_HOME/client/lib/libtbcli.so")
    return True


def check_env_file() -> bool:
    section(".env 설정")
    env_path = ROOT / ".env"
    if not env_path.is_file():
        print(FAIL + f"{env_path} 없음 → cp .env.example .env 후 값을 채우세요.")
        return False

    print(OK + str(env_path))
    if importlib.util.find_spec("dotenv") is None:
        print(WARN + "python-dotenv 미설치로 내용 검증은 건너뜁니다.")
        return True

    sys.path.insert(0, str(ROOT))
    try:
        from tibero_client.config import load_config

        config = load_config()
        print(f"  {config.masked()}")
        if config.driver == "jdbc":
            print(f"  JDBC URL: {config.jdbc_url}")
        config.validate()
        print(OK + "설정 유효")
        return True
    except Exception as exc:  # noqa: BLE001
        print(FAIL + str(exc))
        return False


def check_connect() -> bool:
    section("Tibero 접속 테스트")
    sys.path.insert(0, str(ROOT))
    try:
        from tibero_client import make_client

        with make_client() as db:
            print(f"  SYSDATE: {db.scalar('SELECT SYSDATE FROM DUAL')}")
            print(f"  USER   : {db.scalar('SELECT USER FROM DUAL')}")
        print(OK + "접속 성공")
        return True
    except Exception as exc:  # noqa: BLE001
        print(FAIL + f"{type(exc).__name__}: {exc}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="폐쇄망 Tibero 환경 점검")
    parser.add_argument("--connect", action="store_true", help="실제 DB 접속까지 시도")
    args = parser.parse_args()

    print("=" * 62)
    print(" Tibero 폐쇄망 환경 점검")
    print("=" * 62)

    results = {
        "Python": check_python(),
        "패키지": check_packages(),
        "Java": check_java(),
        "JDBC jar": check_jdbc_jar(),
        "ODBC": check_odbc(),
        "pytibero": check_pytibero(),
        ".env": check_env_file(),
    }
    if args.connect:
        results["접속"] = check_connect()

    section("요약")
    for name, passed in results.items():
        print(f"  {'통과' if passed else '확인필요'}  {name}")

    failed = [name for name, passed in results.items() if not passed]
    if failed:
        print(f"\n  확인이 필요한 항목: {', '.join(failed)}")
        print("  (JDBC 만 쓴다면 ODBC 항목은, ODBC 만 쓴다면 Java/jar 항목은 무시해도 됩니다)")
        return 1

    print("\n  모든 항목 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
