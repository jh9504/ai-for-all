#!/usr/bin/env bash
#
# [인터넷 되는 곳에서 실행] 반입용 zip 을 만듭니다.
#
#   ./scripts/04_make_zip.sh
#
# .env(실제 계정정보), out/, __pycache__ 는 제외합니다.
# 보안 검토용으로 파일 목록과 SHA256 을 함께 남깁니다.
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="tibero_offline_kit_$(date +%Y%m%d)"
DEST="${ROOT}/../${NAME}.zip"

cd "${ROOT}/.."
rm -f "${DEST}"

zip -r -q "${DEST}" "$(basename "${ROOT}")" \
  -x '*/.env' \
  -x '*/__pycache__/*' \
  -x '*/.pytest_cache/*' \
  -x '*/out/*' \
  -x '*/.git/*'

echo "생성: ${DEST}"
echo "크기: $(du -h "${DEST}" | cut -f1)"
echo "SHA256: $(sha256sum "${DEST}" | cut -d' ' -f1)"
echo
echo "포함된 항목:"
unzip -l "${DEST}" | tail -n +4 | head -n -2 | awk '{print "  " $4}' | sed 's|^  [^/]*/||' | sort -u | head -60
