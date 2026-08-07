#!/usr/bin/env bash
#
# [인터넷 되는 곳에서 실행] pip 패키지를 wheelhouse/ 로 내려받습니다.
#
# 폐쇄망 서버의 아키텍처/파이썬 버전에 맞춰 태그를 지정해 받기 때문에,
# 이 스크립트를 돌리는 PC 의 OS/파이썬 버전은 달라도 됩니다.
#
#   ./scripts/01_download_wheels.sh                 # 필수 + 선택 전부
#   PY_VER=3.13 PLATFORM=manylinux_2_28_x86_64 ./scripts/01_download_wheels.sh
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${ROOT}/wheelhouse"

PY_VER="${PY_VER:-3.13}"
ABI="${ABI:-cp313}"
# 폐쇄망 서버가 오래된 배포판(RHEL7/Ubuntu18 등)이면 manylinux2014 가 안전합니다.
# 최신(RHEL9/Ubuntu22+)이면 manylinux_2_28_x86_64 로 바꿔도 됩니다.
PLATFORM="${PLATFORM:-manylinux2014_x86_64}"
REQ="${REQ:-${ROOT}/requirements-dev.txt}"

mkdir -p "${OUT}"

echo "== pip 패키지 다운로드 =========================================="
echo "  대상 파이썬 : ${PY_VER} (${ABI})"
echo "  대상 플랫폼 : ${PLATFORM}"
echo "  requirements: ${REQ}"
echo "  출력        : ${OUT}"
echo

# --only-binary=:all: 를 줘야 --platform 이 먹습니다(소스 빌드 금지).
python3 -m pip download \
  --requirement "${REQ}" \
  --dest "${OUT}" \
  --only-binary=:all: \
  --python-version "${PY_VER}" \
  --implementation cp \
  --abi "${ABI}" \
  --platform "${PLATFORM}"

# 폐쇄망에서 venv/pip 업그레이드가 필요할 수 있어 함께 담아둡니다.
python3 -m pip download --dest "${OUT}" --only-binary=:all: pip setuptools wheel

echo
echo "== 실제로 받은 목록 (requirements.lock.txt 로 고정) ============"
( cd "${OUT}" && ls -1 *.whl ) | tee "${ROOT}/wheelhouse.manifest.txt"

# 파일명에서 버전을 뽑아 lock 파일 생성 → 폐쇄망에서 동일 버전 재현
python3 - "$OUT" > "${ROOT}/requirements.lock.txt" <<'PY'
import pathlib
import sys

names = []
for whl in sorted(pathlib.Path(sys.argv[1]).glob("*.whl")):
    dist, version, *_ = whl.name.split("-")
    names.append(f"{dist.replace('_', '-')}=={version}")
print("# 01_download_wheels.sh 가 자동 생성. 폐쇄망 설치 시 실제 반입된 버전.")
print("\n".join(sorted(set(names), key=str.lower)))
PY

echo
echo "완료: $(ls -1 "${OUT}"/*.whl | wc -l) 개 휠, $(du -sh "${OUT}" | cut -f1)"
echo "requirements.lock.txt 생성됨"
