#!/usr/bin/env bash
#
# [인터넷 되는 곳에서 실행] apt 패키지(.deb)를 의존성까지 debs/ 로 내려받습니다.
#
# ★ 중요 ★
#   .deb 는 배포판/버전이 정확히 같아야 설치됩니다.
#   폐쇄망 서버가 Ubuntu 22.04 면, 이 스크립트도 Ubuntu 22.04 에서 돌려야 합니다.
#   (docker run --rm -v "$PWD:/w" -w /w ubuntu:22.04 bash scripts/02_download_apt.sh 로도 가능)
#
#   폐쇄망이 RHEL/CentOS 계열이면 docs/RHEL.md 를 보세요.
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${ROOT}/debs"

# JDBC 를 쓸 거면 JRE 가, ODBC 를 쓸 거면 unixodbc 가 필요합니다.
# 둘 다 안 쓸 항목은 지워서 반입 용량을 줄이세요.
PACKAGES="${PACKAGES:-
openjdk-17-jre-headless
unixodbc
unixodbc-dev
libaio1
ca-certificates
zip
unzip
}"

mkdir -p "${OUT}"

echo "== apt 패키지 다운로드 ========================================="
. /etc/os-release 2>/dev/null || true
echo "  현재 OS : ${PRETTY_NAME:-unknown}"
echo "  대상 목록: $(echo ${PACKAGES} | tr '\n' ' ')"
echo "  출력     : ${OUT}"
echo "  ※ 폐쇄망 서버 OS 와 위 '현재 OS' 가 일치해야 합니다."
echo

SUDO=""
[ "$(id -u)" -ne 0 ] && SUDO="sudo"

${SUDO} apt-get update

# --download-only + Dir::Cache::archives 조합이면 의존성까지 전부 받아집니다.
# libaio1 은 배포판에 따라 libaio1t64 로 이름이 바뀌었으니 실패해도 계속 진행합니다.
for pkg in ${PACKAGES}; do
  echo "--- ${pkg}"
  ${SUDO} apt-get install -y --download-only --reinstall \
      -o Dir::Cache::archives="${OUT}" "${pkg}" \
    || echo "    (건너뜀: ${pkg} — 이 배포판에 없거나 이름이 다릅니다)"
done

${SUDO} chown -R "$(id -u):$(id -g)" "${OUT}" 2>/dev/null || true
find "${OUT}" -mindepth 1 -maxdepth 1 -type d -exec rm -rf {} + 2>/dev/null || true
rm -f "${OUT}"/lock "${OUT}"/*.bin 2>/dev/null || true

echo
echo "완료: $(ls -1 "${OUT}"/*.deb 2>/dev/null | wc -l) 개 deb, $(du -sh "${OUT}" | cut -f1)"
