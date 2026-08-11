#!/usr/bin/env bash
#
# 02-install-offline.sh — 폐쇄망 WSL(Ubuntu 24.04 x86_64)에서 root 로 실행.
#
# 01-fetch-bundle.sh 가 만든 번들 + TmaxSoft Tibero Client 로
# unixODBC / Tibero ODBC 드라이버 / pyodbc 를 인터넷 없이 설치합니다.
#
#   sudo ./02-install-offline.sh \
#        --bundle ./tibero-offline-bundle \
#        --tb-home /opt/tibero/tibero7 \
#        --venv "$HOME/.venvs/tibero"
#
# 옵션:
#   --bundle DIR     번들 디렉터리 (필수)
#   --tb-home DIR    Tibero Client 설치 위치 (기본: /opt/tibero/tibero7)
#   --venv DIR       pyodbc 를 설치할 venv (미지정 시 python 패키지 설치 생략)
#   --python BIN     사용할 python (기본: python3.13 → python3 순으로 탐색)
#   --with-dialect   sqlalchemy-tibero + SQLAlchemy 1.4 도 설치
#   --skip-client    Tibero Client 압축 해제 단계 생략 (이미 설치된 경우)
#
set -euo pipefail

BUNDLE=""
TB_HOME=/opt/tibero/tibero7
VENV=""
PYTHON_BIN=""
WITH_DIALECT=0
SKIP_CLIENT=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --bundle)       BUNDLE="$2"; shift 2 ;;
        --tb-home)      TB_HOME="$2"; shift 2 ;;
        --venv)         VENV="$2"; shift 2 ;;
        --python)       PYTHON_BIN="$2"; shift 2 ;;
        --with-dialect) WITH_DIALECT=1; shift ;;
        --skip-client)  SKIP_CLIENT=1; shift ;;
        -h|--help)      sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *)              echo "알 수 없는 옵션: $1" >&2; exit 2 ;;
    esac
done

log()  { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m경고:\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m오류:\033[0m %s\n' "$*" >&2; exit 1; }

[[ -n "$BUNDLE" ]] || die "--bundle 을 지정하세요."
[[ -d "$BUNDLE" ]] || die "번들 디렉터리를 찾을 수 없습니다: $BUNDLE"
[[ $EUID -eq 0 ]] || die "root 권한이 필요합니다 (sudo)."
BUNDLE="$(cd "$BUNDLE" && pwd)"

# 실제 사용자 (sudo 로 실행된 경우 원 사용자)
REAL_USER="${SUDO_USER:-root}"

# --------------------------------------------------------------------------
# 0) 무결성 확인
# --------------------------------------------------------------------------
if [[ -f "$BUNDLE/SHA256SUMS" ]]; then
    log "번들 체크섬 검증"
    (cd "$BUNDLE" && sha256sum -c SHA256SUMS --quiet) \
        || die "체크섬 불일치. 반입 과정에서 파일이 손상되었을 수 있습니다."
else
    warn "SHA256SUMS 가 없어 무결성 검증을 건너뜁니다."
fi

# WSL 파일시스템 경고 — DrvFs 에 설치하면 실행권한/링크가 깨집니다
case "$TB_HOME" in
    /mnt/*) die "TB_HOME 이 Windows 드라이브(/mnt/...)입니다. 실행권한 문제로 동작하지 않습니다. /opt 또는 \$HOME 아래를 지정하세요." ;;
esac

# --------------------------------------------------------------------------
# 1) unixODBC 및 의존성 .deb 설치
# --------------------------------------------------------------------------
log "unixODBC 및 의존 패키지 설치 (dpkg)"
shopt -s nullglob
debs=("$BUNDLE"/debs/*.deb)
shopt -u nullglob
[[ ${#debs[@]} -gt 0 ]] || die "$BUNDLE/debs 에 .deb 가 없습니다."
# 한 번에 넘겨 dpkg 가 의존 순서를 스스로 풀게 함
dpkg -i "${debs[@]}" || die "dpkg 설치 실패. 위 로그의 미충족 의존성을 확인하세요."

ldconfig
command -v odbcinst >/dev/null || die "odbcinst 를 찾을 수 없습니다. unixodbc 설치를 확인하세요."
log "$(odbcinst --version 2>/dev/null || echo unixODBC) 설치 완료"

# Ubuntu 24.04 는 libaio 를 t64 로 제공합니다. Tibero client 는 libaio.so.1 을 찾으므로 링크 보강.
if [[ -e /usr/lib/x86_64-linux-gnu/libaio.so.1t64 && ! -e /usr/lib/x86_64-linux-gnu/libaio.so.1 ]]; then
    log "libaio.so.1 -> libaio.so.1t64 심볼릭 링크 생성 (Ubuntu 24.04 t64 전환 대응)"
    ln -s libaio.so.1t64 /usr/lib/x86_64-linux-gnu/libaio.so.1
    ldconfig
fi

# --------------------------------------------------------------------------
# 2) Tibero Client 설치
# --------------------------------------------------------------------------
if [[ $SKIP_CLIENT -eq 0 ]]; then
    shopt -s nullglob
    tarballs=("$BUNDLE"/tibero-client/*.tar.gz "$BUNDLE"/tibero-client/*.tgz)
    shopt -u nullglob
    [[ ${#tarballs[@]} -gt 0 ]] || die \
"$BUNDLE/tibero-client/ 에 Tibero Client 압축파일이 없습니다.
TmaxSoft 기술지원 포털에서 'Linux x86_64 Client' 를 서버와 동일 버전으로 받아 넣으세요.
이미 설치되어 있다면 --skip-client 를 사용하세요."
    [[ ${#tarballs[@]} -eq 1 ]] || die "tibero-client/ 에 압축파일이 여러 개입니다: ${tarballs[*]}"

    log "Tibero Client 압축 해제 → $TB_HOME"
    mkdir -p "$TB_HOME"
    # 압축 안에 최상위 디렉터리(tibero7/ 등)가 있는 경우가 많아 한 겹 벗겨냅니다.
    top_level_dirs=$(tar tzf "${tarballs[0]}" | awk -F/ 'NF>1 {print $1}' | sort -u | wc -l)
    if [[ "$top_level_dirs" -eq 1 ]]; then
        tar xzf "${tarballs[0]}" -C "$TB_HOME" --strip-components=1
    else
        tar xzf "${tarballs[0]}" -C "$TB_HOME"
    fi
    chown -R "$REAL_USER":"$(id -gn "$REAL_USER")" "$TB_HOME" 2>/dev/null || true
fi

ODBC_LIB="$TB_HOME/client/lib/libtbodbc.so"
[[ -f "$ODBC_LIB" ]] || die \
"libtbodbc.so 를 찾을 수 없습니다: $ODBC_LIB
압축 해제된 실제 경로를 확인하고 --tb-home 을 조정하세요:
  find $TB_HOME -name 'libtbodbc.so'"
chmod 755 "$ODBC_LIB"

log "Tibero ODBC 드라이버 의존성 확인"
missing=$(LD_LIBRARY_PATH="$TB_HOME/client/lib" ldd "$ODBC_LIB" | grep "not found" || true)
if [[ -n "$missing" ]]; then
    warn "다음 라이브러리가 없습니다. 해결하기 전에는 드라이버가 로드되지 않습니다:"
    printf '%s\n' "$missing" >&2
else
    log "의존성 모두 충족"
fi

# --------------------------------------------------------------------------
# 3) odbcinst.ini 드라이버 등록
# --------------------------------------------------------------------------
log "/etc/odbcinst.ini 에 [Tibero] 등록"
TEMPLATE=$(mktemp)
cat > "$TEMPLATE" <<EOF
[Tibero]
Description = Tibero ODBC Driver
Driver      = $ODBC_LIB
Setup       = $ODBC_LIB
FileUsage   = 1
EOF
# odbcinst -i 는 기존 항목을 보존하며 병합합니다 (-r 은 stdin 에서 읽기)
odbcinst -i -d -f "$TEMPLATE" >/dev/null
rm -f "$TEMPLATE"
odbcinst -q -d | grep -q '^\[Tibero\]$' \
    || die "드라이버 등록에 실패했습니다. /etc/odbcinst.ini 를 직접 확인하세요."

# --------------------------------------------------------------------------
# 4) 환경변수 프로파일
# --------------------------------------------------------------------------
log "/etc/profile.d/tibero.sh 작성"
cat > /etc/profile.d/tibero.sh <<EOF
# Tibero client 환경 — 02-install-offline.sh 가 생성 ($(date -Iseconds))
export TB_HOME="$TB_HOME"
export PATH="\$TB_HOME/client/bin:\$PATH"
export LD_LIBRARY_PATH="\$TB_HOME/client/lib:\${LD_LIBRARY_PATH:-}"

# 클라이언트 문자셋. 서버 캐릭터셋과 맞출 것 (UTF8 / MSWIN949 등)
export TB_NLS_LANG=UTF8

# pyodbc 5.x + Tibero 7 조합의 로그인 실패를 막는 핵심 변수.
export TBCLI_WCHAR_TYPE=UCS2

export ODBCSYSINI=/etc
export ODBCINI="\${HOME}/.odbc.ini"
EOF
chmod 644 /etc/profile.d/tibero.sh

# --------------------------------------------------------------------------
# 5) Python 패키지
# --------------------------------------------------------------------------
if [[ -n "$VENV" ]]; then
    if [[ -z "$PYTHON_BIN" ]]; then
        PYTHON_BIN=$(command -v python3.13 || command -v python3) \
            || die "python3 을 찾을 수 없습니다. --python 으로 지정하세요."
    fi
    py_ver=$("$PYTHON_BIN" -c 'import sys; print("%d.%d" % sys.version_info[:2])')
    [[ "$py_ver" == "3.13" ]] || warn \
        "번들 휠은 cp313 전용인데 $PYTHON_BIN 은 $py_ver 입니다. 설치가 실패할 수 있습니다."

    if [[ ! -d "$VENV" ]]; then
        log "venv 생성: $VENV"
        sudo -u "$REAL_USER" "$PYTHON_BIN" -m venv "$VENV" \
            || die "venv 생성 실패. python3-venv 가 필요할 수 있습니다 (.deb 로 반입)."
    fi

    log "pyodbc 설치 (오프라인)"
    sudo -u "$REAL_USER" env \
        PIP_NO_INDEX=1 PIP_FIND_LINKS="$BUNDLE/wheels" \
        "$VENV/bin/pip" install --no-index --find-links "$BUNDLE/wheels" pyodbc

    if [[ $WITH_DIALECT -eq 1 ]]; then
        # SQLAlchemy 1.4.54 는 cp313 휠이 없어 sdist 빌드로 들어갑니다.
        # DISABLE_SQLALCHEMY_CEXT=1 이면 C 확장을 건너뛰어 컴파일러 없이 설치됩니다.
        log "sqlalchemy-tibero + SQLAlchemy 1.4 설치 (C 확장 비활성화)"
        sudo -u "$REAL_USER" env \
            PIP_NO_INDEX=1 PIP_FIND_LINKS="$BUNDLE/wheels" \
            DISABLE_SQLALCHEMY_CEXT=1 \
            "$VENV/bin/pip" install --no-index --find-links "$BUNDLE/wheels" \
            sqlalchemy-tibero
    fi

    log "pyodbc 임포트 확인"
    if sudo -u "$REAL_USER" "$VENV/bin/python" -c \
        'import pyodbc; print("pyodbc", pyodbc.version, "drivers:", pyodbc.drivers())'
    then :; else
        die "pyodbc 임포트 실패. libodbc.so.2 설치 여부를 확인하세요 (dpkg -l | grep libodbc2)."
    fi
fi

# --------------------------------------------------------------------------
log "설치 완료"
cat <<EOF

다음 단계:

  1) 새 셸을 열거나 환경변수를 적용:
       source /etc/profile.d/tibero.sh

  2) 계층별로 순서대로 검증 (실패 지점이 곧 원인):
       tbsql 사용자/비밀번호@DSN이름
       isql -v -k "DRIVER={Tibero};Server=<호스트>;Port=8629;Database=<DB>;UID=<u>;PWD=<p>"
$( [[ -n "$VENV" ]] && echo "       $VENV/bin/python scripts/tibero/verify_tibero.py --host <호스트> --database <DB> --user <u> --password <p>" )

  3) 문제가 생기면 docs/tibero/README.md §7 트러블슈팅 참고.
EOF
