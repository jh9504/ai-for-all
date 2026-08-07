#!/usr/bin/env bash
#
# [인터넷 되는 곳에서 실행] 반입용 zip 을 만듭니다.
#
#   ./scripts/04_make_zip.sh              # 한 덩어리
#   SPLIT_MB=25 ./scripts/04_make_zip.sh  # 25MB 넘으면 2개로 분할
#
# 메일/USB 용량 제한에 걸리면 SPLIT_MB 를 주세요. 덩치 큰 휠(numpy/pandas 등)만
# 2번 파일로 빼기 때문에, **1번 파일만으로도 DB 조회는 전부 동작합니다.**
#
# .env(실제 계정정보), out/, __pycache__ 는 제외합니다.
# 보안 검토용으로 파일 목록과 SHA256 을 함께 남깁니다.
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE="$(basename "${ROOT}")"
NAME="tibero_offline_kit_$(date +%Y%m%d)"
SPLIT_MB="${SPLIT_MB:-0}"
# 이 크기를 넘는 휠은 분할 시 2번 파일로 보냅니다.
HEAVY_MB="${HEAVY_MB:-8}"

cd "${ROOT}/.."

COMMON_EXCLUDES=(-x '*/.env' -x '*/__pycache__/*' -x '*/.pytest_cache/*' -x '*/out/*' -x '*/.git/*')

report() {
  echo "생성: $1"
  echo "  크기  : $(du -h "$1" | cut -f1)"
  echo "  파일수: $(unzip -l "$1" | tail -1 | awk '{print $2}')"
  echo "  SHA256: $(sha256sum "$1" | cut -d' ' -f1)"
}

# 덩치 큰 휠 목록 (경로는 zip 내부 기준)
mapfile -t HEAVY < <(
  find "${BASE}/wheelhouse" -name '*.whl' -size +${HEAVY_MB}M -printf '%p\n' 2>/dev/null | sort
)

if [ "${SPLIT_MB}" -eq 0 ] || [ ${#HEAVY[@]} -eq 0 ]; then
  DEST="${NAME}.zip"
  rm -f "${DEST}"
  zip -r -q "${DEST}" "${BASE}" "${COMMON_EXCLUDES[@]}"
  report "$(pwd)/${DEST}"
else
  PART1="${NAME}_1_core.zip"
  PART2="${NAME}_2_wheels.zip"
  rm -f "${PART1}" "${PART2}"

  # 1번: 덩치 큰 휠을 뺀 전부 (코드 + 핵심 휠) → 이것만으로 조회 가능
  EXCLUDE_HEAVY=()
  for whl in "${HEAVY[@]}"; do EXCLUDE_HEAVY+=(-x "${whl}"); done
  zip -r -q "${PART1}" "${BASE}" "${COMMON_EXCLUDES[@]}" "${EXCLUDE_HEAVY[@]}"

  # 2번: 덩치 큰 휠만 (같은 wheelhouse/ 경로 유지 → 풀면 그대로 합쳐짐)
  zip -q "${PART2}" "${HEAVY[@]}"

  report "$(pwd)/${PART1}"
  echo
  report "$(pwd)/${PART2}"
  echo
  echo "폐쇄망에서 합치는 법 ─ 두 zip 을 '같은 상위 디렉터리'에서 푸세요."
  echo "  (tibero_offline_kit/ 안에서 풀면 경로가 중첩되니 주의)"
  echo
  echo "  mkdir -p ~/work && cd ~/work"
  echo "  unzip ${PART1}      # tibero_offline_kit/ 생성"
  echo "  unzip -o ${PART2}   # 같은 자리에서 → wheelhouse/ 로 병합"
  echo "  ls ${BASE}/wheelhouse/*.whl | wc -l   # $(ls "${BASE}"/wheelhouse/*.whl | wc -l) 이면 정상"
  echo "  cd tibero_offline_kit && ./scripts/05_install_offline.sh"
  echo
  echo "2번을 못 가져갔다면 1번만으로도 설치/조회가 됩니다:"
  echo "  ./scripts/05_install_offline.sh          # requirements.txt (핵심)"
  echo "  # pandas/openpyxl 등 선택 패키지는 2번 파일이 있어야 설치됩니다"
fi
