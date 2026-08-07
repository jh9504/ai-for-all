#!/usr/bin/env bash
#
# ★ 폐쇄망 서버에서 실행 ★  네트워크를 전혀 쓰지 않습니다.
#
#   unzip tibero_offline_kit_YYYYMMDD.zip
#   cd tibero_offline_kit
#   ./scripts/05_install_offline.sh
#
# 하는 일:
#   1) (선택) debs/ 의 apt 패키지 설치
#   2) venv 생성
#   3) wheelhouse/ 에서 pip 패키지 오프라인 설치
#   4) 환경 점검
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${VENV:-${ROOT}/.venv}"
PYTHON="${PYTHON:-python3}"
REQ="${REQ:-${ROOT}/requirements.txt}"   # 선택 패키지까지면 requirements-extras.txt

echo "=============================================================="
echo " Tibero 폐쇄망 오프라인 설치"
echo "=============================================================="

# ── 1) apt 패키지 ────────────────────────────────────────────────────
if [ -d "${ROOT}/debs" ] && ls "${ROOT}/debs"/*.deb >/dev/null 2>&1; then
  echo
  echo "[1/4] apt 패키지 설치 (debs/)"
  SUDO=""
  [ "$(id -u)" -ne 0 ] && SUDO="sudo"
  # 의존성 순서가 꼬일 수 있어 두 번 돌립니다(1회차 실패분이 2회차에 해결됨).
  ${SUDO} dpkg -i "${ROOT}"/debs/*.deb 2>/dev/null || true
  ${SUDO} dpkg -i "${ROOT}"/debs/*.deb || {
    echo "  ! 일부 패키지가 설치되지 않았습니다. 위 오류를 확인하세요."
    echo "  ! 이미 설치돼 있거나 OS 버전이 다를 수 있습니다."
  }
else
  echo
  echo "[1/4] debs/ 없음 — apt 설치 건너뜀"
fi

# ── 2) venv ─────────────────────────────────────────────────────────
echo
echo "[2/4] 가상환경 생성: ${VENV}"
PY_VERSION="$("${PYTHON}" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
echo "  사용 파이썬: $(command -v "${PYTHON}") (${PY_VERSION})"
if [ "${PY_VERSION}" != "3.13" ]; then
  echo "  ! 경고: 반입한 휠은 3.13(cp313) 전용입니다. 현재는 ${PY_VERSION} 입니다."
  echo "  ! runtime/README.md 를 참고해 Python 3.13 을 먼저 설치하거나,"
  echo "  !   PYTHON=/opt/python/bin/python3 ./scripts/05_install_offline.sh 로 지정하세요."
fi

"${PYTHON}" -m venv "${VENV}"
# shellcheck disable=SC1091
source "${VENV}/bin/activate"

# ── 3) pip 오프라인 설치 ────────────────────────────────────────────
echo
echo "[3/4] pip 패키지 오프라인 설치 (wheelhouse/)"
# --no-index: 외부 저장소를 절대 보지 않음 (폐쇄망 필수)
pip install --no-index --find-links="${ROOT}/wheelhouse" --upgrade pip setuptools wheel
pip install --no-index --find-links="${ROOT}/wheelhouse" -r "${REQ}"

echo
pip list --format=columns

# ── 4) 점검 ─────────────────────────────────────────────────────────
echo
echo "[4/4] 환경 점검"
python "${ROOT}/scripts/check_env.py" || true

cat <<EOF

=============================================================="
 설치 완료
=============================================================="
 다음 단계:
   1. Tibero JDBC jar 를 복사       cp \$TB_HOME/client/lib/jar/tibero7-jdbc.jar ${ROOT}/drivers/
   2. 접속 정보 설정                cp ${ROOT}/.env.example ${ROOT}/.env && vi ${ROOT}/.env
   3. 가상환경 활성화               source ${VENV}/bin/activate
   4. 접속 확인                     python -m tibero_client.cli ping
   5. 조회                          python -m tibero_client.cli query "SELECT SYSDATE FROM DUAL"
EOF
