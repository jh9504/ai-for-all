# RHEL / CentOS / Rocky 계열 반입

폐쇄망 서버가 Red Hat 계열이면 `02_download_apt.sh` 대신 아래를 쓰세요.
**pip 휠(`wheelhouse/`)은 배포판과 무관하므로 그대로 재사용합니다.**

## 패키지 이름 대응

| Debian/Ubuntu | RHEL 계열 |
|---|---|
| `openjdk-17-jre-headless` | `java-17-openjdk-headless` |
| `unixodbc` | `unixODBC` |
| `unixodbc-dev` | `unixODBC-devel` |
| `libaio1` | `libaio` |

## 외부망에서 rpm 받기

폐쇄망 서버와 **같은 메이저 버전**(RHEL 8 ↔ 8, 9 ↔ 9)에서 실행해야 합니다.
도커로 맞추는 게 가장 확실합니다.

```bash
mkdir -p rpms

# RHEL 9 / Rocky 9 기준
docker run --rm -v "$PWD/rpms:/rpms" rockylinux:9 bash -c '
  dnf install -y --downloadonly --downloaddir=/rpms \
    java-17-openjdk-headless unixODBC unixODBC-devel libaio
'

# RHEL 8 / Rocky 8 이면
docker run --rm -v "$PWD/rpms:/rpms" rockylinux:8 bash -c '
  dnf install -y --downloadonly --downloaddir=/rpms \
    java-17-openjdk-headless unixODBC unixODBC-devel libaio
'
```

`rpms/` 디렉터리를 kit 안에 두면 `04_make_zip.sh` 가 함께 말아줍니다.

## 폐쇄망에서 설치

```bash
# 1) rpm 먼저 (의존성까지 한 번에)
sudo dnf install -y --disablerepo='*' ./rpms/*.rpm
#   또는 dnf 가 거부하면:
#   sudo rpm -Uvh --nodeps ./rpms/*.rpm

# 2) 나머지는 동일
./scripts/05_install_offline.sh
```

`05_install_offline.sh` 는 `debs/` 가 없으면 apt 단계를 알아서 건너뛰므로
그대로 실행하면 됩니다.

## Python 3.13

RHEL 8/9 기본 파이썬은 3.6 / 3.9 라 3.13 이 없습니다.
`03_download_runtime.sh` 로 받은 정적 빌드를 쓰는 게 가장 빠릅니다.

```bash
tar xzf runtime/python-3.13-linux-x86_64.tar.gz -C /opt
PYTHON=/opt/python/bin/python3 ./scripts/05_install_offline.sh
```

이 빌드는 glibc 2.17+ 에서 동작하므로 RHEL 7 이상이면 문제 없습니다.
