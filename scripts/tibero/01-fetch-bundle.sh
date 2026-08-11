#!/usr/bin/env bash
#
# 01-fetch-bundle.sh — 외부망(인터넷 가능)에서 실행.
#
# 폐쇄망 WSL(Ubuntu 24.04 x86_64 / Python 3.13)에 Tibero 드라이버를 설치하기 위한
# 오프라인 번들을 만듭니다. Tibero Client 자체는 TmaxSoft 에서만 받을 수 있으므로
# 이 스크립트에 포함되지 않습니다 — 완료 후 안내대로 직접 넣어 주세요.
#
#   ./01-fetch-bundle.sh              # 이 PC 가 Ubuntu 24.04 x86_64 인 경우
#   ./01-fetch-bundle.sh --docker     # 그 외 OS (Docker 로 noble 컨테이너에서 수집)
#
set -euo pipefail

PY_VERSION=3.13
PY_ABI=cp313
PLATFORM=manylinux_2_28_x86_64

PYODBC_VERSION=5.3.0
SQLALCHEMY_TIBERO_VERSION=1.4.56
SQLALCHEMY_VERSION=1.4.54          # sqlalchemy-tibero 는 SQLAlchemy<2 를 요구
JPYPE_VERSION=1.7.1
JAYDEBEAPI_VERSION=1.2.3

APT_PACKAGES=(
    unixodbc          # isql / iusql CLI — 진단에 필수
    odbcinst          # odbcinst CLI. Ubuntu 24.04 에서는 unixodbc 와 별도 패키지다.
    unixodbc-dev      # 소스 빌드가 필요해질 경우 대비
    libaio1t64        # Tibero client 런타임 의존성
    libnsl2           # Tibero client 런타임 의존성
)

OUT_DIR=${OUT_DIR:-tibero-offline-bundle}
WITH_JDBC=0
USE_DOCKER=0

for arg in "$@"; do
    case "$arg" in
        --docker)   USE_DOCKER=1 ;;
        --with-jdbc) WITH_JDBC=1 ;;
        --out=*)    OUT_DIR="${arg#*=}" ;;
        -h|--help)
            sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
            exit 0 ;;
        *)  echo "알 수 없는 옵션: $arg" >&2; exit 2 ;;
    esac
done

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m오류:\033[0m %s\n' "$*" >&2; exit 1; }

# --------------------------------------------------------------------------
# Docker 모드: noble 컨테이너 안에서 자기 자신을 다시 실행
# --------------------------------------------------------------------------
if [[ $USE_DOCKER -eq 1 ]]; then
    command -v docker >/dev/null || die "docker 가 필요합니다."
    log "ubuntu:24.04 컨테이너에서 번들을 수집합니다."
    docker run --rm \
        -v "$PWD:/work" -w /work \
        -e OUT_DIR="$OUT_DIR" \
        ubuntu:24.04 bash -c '
            set -e
            apt-get update -qq
            apt-get install -y -qq --no-install-recommends \
                ca-certificates curl python3-pip >/dev/null
            bash '"$(basename "$0")"' '"$([[ $WITH_JDBC -eq 1 ]] && echo --with-jdbc)"'
        '
    exit $?
fi

# --------------------------------------------------------------------------
# 사전 점검
# --------------------------------------------------------------------------
if [[ -r /etc/os-release ]]; then
    . /etc/os-release
    if [[ "${VERSION_ID:-}" != "24.04" ]]; then
        cat >&2 <<EOF
경고: 현재 OS 가 Ubuntu 24.04 가 아닙니다 (감지: ${PRETTY_NAME:-unknown}).
      .deb 는 배포판 릴리스가 정확히 일치해야 합니다.
      --docker 옵션으로 다시 실행하는 것을 권장합니다.
EOF
        read -r -p "그래도 계속할까요? [y/N] " ans
        [[ "$ans" == [yY] ]] || exit 1
    fi
fi
[[ "$(uname -m)" == "x86_64" ]] || die "x86_64 환경에서 실행해야 합니다 (현재: $(uname -m))."
command -v apt-get >/dev/null || die "apt-get 이 없습니다. --docker 를 사용하세요."

PIP=$(command -v pip3 || command -v pip) || die "pip 가 필요합니다."

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"/{debs,wheels,tibero-client}

# --------------------------------------------------------------------------
# 1) unixODBC 및 의존성 .deb
#
# `apt-get install --download-only` 는 **이미 설치된 패키지를 건너뜁니다**.
# 수집용 PC 에 unixODBC 일부가 깔려 있으면 번들이 조용히 불완전해지고,
# 폐쇄망에서 의존성 오류로 터집니다. 그래서:
#   (a) apt-cache depends --recurse 로 의존성 클로저를 직접 계산하고
#   (b) apt-get download 로 설치 여부와 무관하게 내려받습니다.
# 클로저에는 libc6/libgcc-s1 같은 기반 패키지도 섞이는데, 이들은
# Priority: required/important 라 Ubuntu 24.04 에 항상 존재하므로 제외합니다.
# --------------------------------------------------------------------------
log "unixODBC 의존성 클로저 계산"
apt-get update -qq

closure=$(apt-cache depends --recurse \
    --no-recommends --no-suggests --no-conflicts \
    --no-breaks --no-replaces --no-enhances --no-pre-depends \
    "${APT_PACKAGES[@]}" 2>/dev/null | grep -E '^[a-z0-9]' | sort -u)
[[ -n "$closure" ]] || die "의존성 클로저를 계산하지 못했습니다."

to_download=()
for pkg in $closure; do
    prio=$(apt-cache show "$pkg" 2>/dev/null | awk -F': ' '/^Priority:/{print $2; exit}')
    case "$prio" in
        required|important) ;;                 # 기반 패키지 — 항상 설치되어 있음
        *)                  to_download+=("$pkg") ;;
    esac
done
log "수집 대상 ${#to_download[@]}개: ${to_download[*]}"

ARCHIVE_DIR="$(cd "$OUT_DIR/debs" && pwd)"
( cd "$ARCHIVE_DIR" && apt-get download "${to_download[@]}" ) \
    || die "apt-get download 실패. universe 저장소가 활성화되어 있는지 확인하세요."

deb_count=$(find "$ARCHIVE_DIR" -name '*.deb' | wc -l)
[[ $deb_count -eq ${#to_download[@]} ]] \
    || die ".deb 개수 불일치 (기대 ${#to_download[@]}, 실제 $deb_count). 번들이 불완전합니다."
log ".deb ${deb_count}개 수집 완료"

# --------------------------------------------------------------------------
# 2) Python 휠 (cp313 전용으로 고정 — 실행 PC 의 파이썬 버전과 무관하게 받습니다)
# --------------------------------------------------------------------------
log "pyodbc ${PYODBC_VERSION} (cp313 manylinux) 수집"
"$PIP" download --dest "$OUT_DIR/wheels" \
    --only-binary=:all: \
    --platform "$PLATFORM" \
    --python-version "$PY_VERSION" \
    --implementation cp --abi "$PY_ABI" \
    "pyodbc==${PYODBC_VERSION}"

log "sqlalchemy-tibero ${SQLALCHEMY_TIBERO_VERSION} + SQLAlchemy ${SQLALCHEMY_VERSION} 수집"
# 둘 다 아키텍처 무관: dialect 는 py3-none-any, SQLAlchemy 1.4 는 cp313 휠이 없어 sdist.
"$PIP" download --dest "$OUT_DIR/wheels" --no-deps \
    "sqlalchemy-tibero==${SQLALCHEMY_TIBERO_VERSION}"
"$PIP" download --dest "$OUT_DIR/wheels" --no-deps --no-binary=:all: \
    "SQLAlchemy==${SQLALCHEMY_VERSION}"
# SQLAlchemy 1.4 sdist 를 빌드하려면 폐쇄망에도 setuptools/wheel 이 필요합니다.
"$PIP" download --dest "$OUT_DIR/wheels" --no-deps setuptools wheel

if [[ $WITH_JDBC -eq 1 ]]; then
    log "JDBC 대안 경로용 휠 수집 (JPype1 / JayDeBeApi)"
    "$PIP" download --dest "$OUT_DIR/wheels" --no-deps \
        --only-binary=:all: \
        --platform manylinux_2_28_x86_64 \
        --python-version "$PY_VERSION" \
        --implementation cp --abi "$PY_ABI" \
        "JPype1==${JPYPE_VERSION}"
    "$PIP" download --dest "$OUT_DIR/wheels" --no-deps \
        "JayDeBeApi==${JAYDEBEAPI_VERSION}"
    log "openjdk-17-jre-headless .deb 수집"
    jdk_closure=$(apt-cache depends --recurse \
        --no-recommends --no-suggests --no-conflicts \
        --no-breaks --no-replaces --no-enhances --no-pre-depends \
        openjdk-17-jre-headless 2>/dev/null | grep -E '^[a-z0-9]' | sort -u)
    jdk_pkgs=()
    for pkg in $jdk_closure; do
        prio=$(apt-cache show "$pkg" 2>/dev/null | awk -F': ' '/^Priority:/{print $2; exit}')
        case "$prio" in
            required|important) ;;
            *)                  jdk_pkgs+=("$pkg") ;;
        esac
    done
    ( cd "$ARCHIVE_DIR" && apt-get download "${jdk_pkgs[@]}" ) \
        || die "JDK .deb 수집 실패."
fi

# --------------------------------------------------------------------------
# 3) 매니페스트 + 체크섬 (반입 심사 제출용)
# --------------------------------------------------------------------------
log "매니페스트 및 체크섬 생성"
{
    echo "Tibero 오프라인 번들"
    echo "생성일시 : $(date -Iseconds)"
    echo "대상     : Ubuntu 24.04 LTS x86_64 / Python ${PY_VERSION} (${PY_ABI}) / WSL2"
    echo "생성환경 : ${PRETTY_NAME:-unknown}"
    echo
    echo "== .deb =="
    (cd "$OUT_DIR" && find debs -name '*.deb' | sort)
    echo
    echo "== python wheels/sdist =="
    (cd "$OUT_DIR" && find wheels -type f | sort)
    echo
    echo "== 별도 반입 필요 (이 번들에 미포함) =="
    echo "tibero-client/  <- TmaxSoft 포털에서 받은 Linux x86_64 Client 압축파일"
    echo "                   서버와 동일 메이저/FS 버전이어야 함"
} > "$OUT_DIR/MANIFEST.txt"

(cd "$OUT_DIR" && find debs wheels -type f -print0 | sort -z \
    | xargs -0 sha256sum > SHA256SUMS)

cat > "$OUT_DIR/tibero-client/README.txt" <<'EOF'
이 디렉터리에 TmaxSoft 기술지원 포털에서 받은 Tibero Client 압축파일을 넣으십시오.

  - 플랫폼 : Linux x86_64 (64bit)
  - 종류   : Client
  - 버전   : DB 서버와 동일 메이저/FS 버전
             (서버에서 SELECT * FROM V$VERSION; 또는 tbboot -v 로 확인)

파일명 예: tibero7-client-FS01-linux64-######.tar.gz

클라이언트는 license.xml 이 필요 없습니다 (라이선스는 서버 측 구성요소).
EOF

STAMP=$(date +%Y%m%d)
TARBALL="tibero-offline-bundle-${STAMP}.tar.gz"
tar czf "$TARBALL" "$OUT_DIR"

log "완료: $TARBALL"
echo
echo "  크기      : $(du -h "$TARBALL" | cut -f1)"
echo "  SHA256    : $(sha256sum "$TARBALL" | cut -d' ' -f1)"
echo
echo "다음 단계:"
echo "  1) $OUT_DIR/tibero-client/ 에 TmaxSoft Client 압축파일을 넣고 재압축"
echo "       tar czf tibero-offline-bundle-final.tar.gz $OUT_DIR/"
echo "  2) 폐쇄망 WSL 로 반입 후:"
echo "       sudo ./02-install-offline.sh --bundle <풀어놓은 번들 경로>"
