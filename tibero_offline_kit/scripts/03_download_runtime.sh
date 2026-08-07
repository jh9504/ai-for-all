#!/usr/bin/env bash
#
# [인터넷 되는 곳에서 실행 / 선택] 런타임 자체를 tar.gz 로 받아둡니다.
#
# 왜 필요한가:
#   - Ubuntu 22.04/24.04 기본 저장소에는 Python 3.13 이 없습니다(각각 3.10 / 3.12).
#     폐쇄망에 3.13 이 없다면 이 정적 빌드를 풀어서 쓰는 게 가장 확실합니다.
#   - JRE 도 apt 대신 tar.gz 로 가져가면 배포판 의존성이 사라집니다.
#
#   ./scripts/03_download_runtime.sh
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${ROOT}/runtime"
mkdir -p "${OUT}"

echo "== Python 3.13 정적 빌드 (python-build-standalone) ============="
if [ -n "${PYTHON_TARBALL_URL:-}" ]; then
  URL="${PYTHON_TARBALL_URL}"
else
  # 최신 릴리스에서 3.13 x86_64 linux-gnu install_only 자산을 찾습니다.
  URL="$(curl -fsSL https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest \
    | grep -o 'https://[^"]*cpython-3\.13\.[0-9]*+[0-9]*-x86_64-unknown-linux-gnu-install_only\.tar\.gz' \
    | head -1 || true)"
fi

if [ -z "${URL}" ]; then
  echo "  자동 탐색 실패. 아래처럼 URL 을 직접 지정하세요:"
  echo "  PYTHON_TARBALL_URL=https://github.com/astral-sh/python-build-standalone/releases/download/<태그>/cpython-3.13.x+<날짜>-x86_64-unknown-linux-gnu-install_only.tar.gz \\"
  echo "    ./scripts/03_download_runtime.sh"
else
  echo "  ${URL}"
  curl -fSL --retry 3 -o "${OUT}/python-3.13-linux-x86_64.tar.gz" "${URL}"
fi

echo
echo "== Eclipse Temurin JRE 17 (JDBC 용) ============================"
JRE_URL="${JRE_URL:-https://api.adoptium.net/v3/binary/latest/17/ga/linux/x64/jre/hotspot/normal/eclipse}"
echo "  ${JRE_URL}"
curl -fSL --retry 3 -o "${OUT}/jre-17-linux-x64.tar.gz" "${JRE_URL}" \
  || echo "  (실패 — 사내 승인된 JRE 를 직접 ${OUT}/ 에 넣어주세요)"

echo
ls -lh "${OUT}"
cat > "${OUT}/README.md" <<'MD'
# runtime/

폐쇄망에 Python 3.13 이나 JRE 가 없을 때만 쓰는 tar.gz 들입니다.
이미 설치돼 있다면 이 디렉터리는 지우고 반입해도 됩니다.

## Python 3.13

    tar xzf python-3.13-linux-x86_64.tar.gz -C /opt
    /opt/python/bin/python3 --version
    /opt/python/bin/python3 -m venv ~/venvs/tibero

압축을 풀면 `python/` 디렉터리가 생기며, 별도 빌드 없이 바로 실행됩니다.

## JRE 17 (JDBC 경로에서만 필요)

    mkdir -p /opt/jre17 && tar xzf jre-17-linux-x64.tar.gz -C /opt/jre17 --strip-components=1
    export JAVA_HOME=/opt/jre17
    export PATH="$JAVA_HOME/bin:$PATH"
    java -version

`JAVA_HOME` 을 잡아두면 JPype 가 libjvm.so 를 자동으로 찾습니다.
MD
echo "runtime/README.md 생성됨"
