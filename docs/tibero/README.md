# 폐쇄망 WSL(Ubuntu 24.04 / Python 3.13)에 Tibero 드라이버 설치

대상 환경

| 항목 | 값 |
| --- | --- |
| OS | Ubuntu 24.04 LTS (noble), x86_64 |
| 실행 형태 | WSL2 (WSL1은 권장하지 않음 — 아래 §6 참고) |
| Python | 3.13.13 (CPython, `cp313`) |
| 네트워크 | 폐쇄망 (인터넷 불가, 사내 Tibero 서버만 접근 가능) |

---

## 1. 무엇을 설치해야 하는가

Python에서 Tibero에 붙는 경로는 4계층입니다. **폐쇄망에서는 4개 모두 오프라인으로 반입**해야 합니다.

```
  app (SQLAlchemy / raw SQL)
        │
   [4] pyodbc 5.3.0                (PyPI cp313 wheel)
        │  ← libodbc.so.2 를 동적 링크
   [3] unixODBC 2.3.12             (Ubuntu noble .deb)
        │  ← odbcinst.ini 로 드라이버 로드
   [2] libtbodbc.so  (Tibero ODBC) ┐
   [1] libtbcli.so   (tbCLI)       ┘ Tibero Client — TmaxSoft 에서만 조달 가능
        │
   Tibero 서버 (기본 포트 8629)
```

검증된 사실 몇 가지:

- **pyodbc 5.3.0 은 cp313 manylinux x86_64 휠을 제공합니다.** 컴파일 불필요.
  (`pyodbc-5.3.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`,
  요구 glibc 2.28 — Ubuntu 24.04 는 glibc 2.39 이므로 충족)
- **하지만 그 휠은 unixODBC 를 내장하지 않습니다.** `objdump -p` 로 확인한 NEEDED 목록:
  `libodbc.so.2`, `libstdc++.so.6`, `libm.so.6`, `libgcc_s.so.1`, `libpthread.so.0`, `libc.so.6`.
  → **`libodbc2` 패키지(.deb)를 반드시 먼저 설치**해야 `import pyodbc` 가 성공합니다.
- **Tibero Client 는 PyPI/apt 어디에도 없습니다.** TmaxSoft 기술지원 포털(technet / 고객 지원
  포털)에서 계약 계정으로 받아야 하는 유일한 구성요소이며, **DB 서버와 메이저 버전을 맞춰야**
  합니다 (Tibero 6 서버 → Tibero 6 client, Tibero 7 서버 → Tibero 7 client).

### 선택: SQLAlchemy 를 쓸 경우

이 리포지토리는 SQLAlchemy 를 씁니다(`doctor_assistant/app/database.py`). Tibero 용 dialect 는
`sqlalchemy-tibero` 가 있습니다.

> ⚠️ **버전 제약**: `sqlalchemy-tibero==1.4.56` 의 의존성은 `SQLAlchemy>=1,<2` 입니다.
> 그리고 **SQLAlchemy 1.4.54(1.4 계열 마지막 릴리스)는 cp313 휠을 제공하지 않습니다** — sdist 뿐입니다.
> 폐쇄망에서 sdist 빌드를 피하려면 `DISABLE_SQLALCHEMY_CEXT=1` 을 주어 순수 파이썬으로 설치하세요
> (설치 스크립트가 자동으로 처리합니다). C 확장 없이도 기능은 동일하며 성능만 약간 낮습니다.
>
> SQLAlchemy 2.x 를 유지해야 한다면 dialect 없이 **pyodbc 를 직접 쓰는 방식**을 택하십시오.
> 두 방식 모두 아래에서 다룹니다.

---

## 2. 외부망(인터넷 되는 PC)에서 번들 만들기

`scripts/tibero/01-fetch-bundle.sh` 를 **Ubuntu 24.04 x86_64 환경**에서 실행합니다.
(.deb 는 배포판/릴리스가 정확히 일치해야 하므로, 외부망 PC 가 Ubuntu 24.04 가 아니면
스크립트에 내장된 Docker 모드를 쓰세요.)

> 스크립트는 `apt-get install --download-only` 대신 **의존성 클로저를 직접 계산해
> `apt-get download`** 로 받습니다. 전자는 *수집용 PC 에 이미 설치된 패키지를 조용히
> 건너뛰어* 번들이 불완전해지고, 그 사실을 폐쇄망에 들어가서야 알게 되기 때문입니다.
> 받은 개수가 기대치와 다르면 스크립트가 즉시 실패합니다.

```bash
# 방법 A: 외부망 PC 자체가 Ubuntu 24.04 인 경우
./scripts/tibero/01-fetch-bundle.sh

# 방법 B: 그 외 OS (Docker 필요) — noble 컨테이너 안에서 수집
./scripts/tibero/01-fetch-bundle.sh --docker
```

결과물: `tibero-offline-bundle-<날짜>.tar.gz` (약 10 MB, Tibero Client 제외)

```
tibero-offline-bundle/
├── debs/                    # unixODBC 및 의존성 10개 (~600 KB)
│   ├── libodbc2_2.3.12-1ubuntu0.24.04.1_amd64.deb
│   ├── libodbcinst2_...deb
│   ├── libodbccr2_...deb
│   ├── libltdl7_...deb            (unixODBC 가 드라이버를 dlopen 할 때 사용)
│   ├── unixodbc-common_...deb
│   ├── unixodbc_...deb            (isql / iusql CLI)
│   ├── odbcinst_...deb            (odbcinst CLI — 24.04 에서는 별도 패키지!)
│   ├── unixodbc-dev_...deb
│   ├── libaio1t64_...deb          (Tibero client 런타임 의존성)
│   └── libnsl2_...deb             (Tibero client 런타임 의존성)
├── wheels/                  # cp313 전용
│   ├── pyodbc-5.3.0-cp313-...manylinux_2_28_x86_64.whl
│   ├── sqlalchemy_tibero-1.4.56-py3-none-any.whl
│   ├── sqlalchemy-1.4.54.tar.gz   (cp313 휠이 없어 sdist. 크기 대부분을 차지)
│   ├── setuptools-*.whl           ┐ 폐쇄망에서 위 sdist 를
│   └── wheel-*.whl                ┘ 빌드하는 데 필요
├── SHA256SUMS
└── MANIFEST.txt
```

### Tibero Client 는 별도로 받아 번들에 넣기

TmaxSoft 포털에서 아래 조건으로 받아 `tibero-offline-bundle/tibero-client/` 에 넣습니다.

- 플랫폼: **Linux x86_64 (64bit)**
- 종류: **Client** (서버 전체 패키지도 가능하지만 client 만으로 충분)
- 버전: **DB 서버와 동일 메이저/FS 버전**
  (서버에서 `SELECT * FROM V$VERSION;` 또는 `tbboot -v` 로 확인)

파일명 예: `tibero7-client-FS01-linux64-######.tar.gz`

> 클라이언트는 `license.xml` 이 필요 없습니다. 라이선스는 서버 측 구성요소입니다.

반입 후 번들 재압축:

```bash
tar czf tibero-offline-bundle-final.tar.gz tibero-offline-bundle/
sha256sum tibero-offline-bundle-final.tar.gz   # 반입 심사용 해시
```

---

## 3. 폐쇄망 WSL 에서 설치

```bash
tar xzf tibero-offline-bundle-final.tar.gz
cd tibero-offline-bundle

sudo ../scripts/tibero/02-install-offline.sh \
    --bundle . \
    --tb-home /opt/tibero/tibero7 \
    --venv /home/$USER/.venvs/tibero
```

스크립트가 하는 일:

1. `dpkg -i debs/*.deb` — unixODBC + libaio1t64 + libnsl2 설치 (apt 없이)
2. Tibero client 압축 해제 → `$TB_HOME`, `libtbodbc.so` 존재 여부 검증
3. `/etc/odbcinst.ini` 에 `[Tibero]` 드라이버 등록
4. `/etc/profile.d/tibero.sh` 에 환경변수 배치
5. venv 에 `pip install --no-index --find-links wheels/` 로 pyodbc(+dialect) 설치

수동으로 하고 싶다면 §4~§5 를 그대로 따라 하면 됩니다.

---

## 4. 설정

### 4.1 환경변수 (`/etc/profile.d/tibero.sh`)

```sh
export TB_HOME=/opt/tibero/tibero7
export PATH="$TB_HOME/client/bin:$PATH"
export LD_LIBRARY_PATH="$TB_HOME/client/lib:$LD_LIBRARY_PATH"

# 클라이언트 문자셋. 서버 캐릭터셋과 맞출 것 (UTF8 / MSWIN949 등)
export TB_NLS_LANG=UTF8

# pyodbc 5.x + Tibero 7 조합에서 로그인 실패를 막는 핵심 변수.
# 설정하지 않으면 인증 단계에서 실패합니다.
export TBCLI_WCHAR_TYPE=UCS2

export ODBCSYSINI=/etc          # odbcinst.ini 위치
export ODBCINI="$HOME/.odbc.ini" # 사용자 DSN 파일 (DSN 방식 쓸 때만)
```

적용: `source /etc/profile.d/tibero.sh` (새 셸부터는 자동)

> `TBCLI_WCHAR_TYPE=UCS2` 는 pyodbc 5.x 에서 Tibero 7 로그인이 실패하는 알려진 이슈의 해결책입니다.
> `sqlalchemy-tibero` dialect 는 import 시 이 값을 `os.environ.setdefault` 로 자동 설정하지만
> (`TB_NLS_LANG=UTF8`, `TBCLI_COMPAT_ALCHEMY=YES` 도 함께), **pyodbc 를 직접 쓸 때는
> 직접 export 해야 합니다.**

### 4.2 ODBC 드라이버 등록 (`/etc/odbcinst.ini`)

```ini
[Tibero]
Description = Tibero ODBC Driver
Driver      = /opt/tibero/tibero7/client/lib/libtbodbc.so
Setup       = /opt/tibero/tibero7/client/lib/libtbodbc.so
FileUsage   = 1
```

확인:

```bash
odbcinst -q -d          # → [Tibero] 가 나와야 함
odbcinst -j             # 드라이버 매니저가 읽는 경로 확인
```

### 4.3 접속 정보 — 두 가지 방식

**(A) DSN-less (권장, 설정 파일 최소)**

`tbdsn.tbr`/`odbc.ini` 없이 연결 문자열에 전부 넣습니다.

```
DRIVER={Tibero};Server=10.0.0.10;Port=8629;Database=tibero;UID=사용자;PWD=비밀번호
```

**(B) DSN 방식** — `tbsql` 등 다른 Tibero 도구와 접속 정보를 공유하고 싶을 때

`$TB_HOME/client/config/tbdsn.tbr`:

```
TIBERO_DSN=(
    (INSTANCE=(HOST=10.0.0.10)
              (PORT=8629)
              (DB_NAME=tibero)
    )
)
```

`~/.odbc.ini`:

```ini
[TIBERO_DSN]
Description = Tibero
Driver      = Tibero
SID         = TIBERO_DSN
```

> ⚠️ `odbc.ini` 의 키 이름(`SID` 등)은 Tibero 클라이언트 버전에 따라 다를 수 있습니다.
> 반입한 클라이언트의 `$TB_HOME/client/config/` 아래 샘플 파일과 동봉된 tbCLI 가이드를
> 반드시 대조하십시오. (A) 방식은 이 불확실성이 없습니다.

---

## 5. 검증 — 아래로 갈수록 상위 계층

계층별로 순서대로 확인해야 어디서 깨졌는지 바로 압니다.

```bash
# [1] Tibero client 자체 (ODBC 무관) — 여기서 실패하면 네트워크/client 문제
tbsql 사용자/비밀번호@TIBERO_DSN

# [2] unixODBC → Tibero 드라이버 로딩
isql -v TIBERO_DSN 사용자 비밀번호
#   또는 DSN-less:
isql -v -k "DRIVER={Tibero};Server=10.0.0.10;Port=8629;Database=tibero;UID=u;PWD=p"

# [3] pyodbc 로딩 (libodbc.so.2 링크 확인)
python -c "import pyodbc; print(pyodbc.version, pyodbc.drivers())"
#   → 5.3.0 ['Tibero']

# [4] 실제 쿼리 + SQLAlchemy
python scripts/tibero/verify_tibero.py \
    --host 10.0.0.10 --port 8629 --database tibero \
    --user 사용자 --password 비밀번호
```

### 애플리케이션 코드에서 쓰기

**pyodbc 직접 (SQLAlchemy 2.x 유지 가능)**

```python
import os
os.environ.setdefault("TBCLI_WCHAR_TYPE", "UCS2")
os.environ.setdefault("TB_NLS_LANG", "UTF8")

import pyodbc

conn = pyodbc.connect(
    "DRIVER={Tibero};Server=10.0.0.10;Port=8629;Database=tibero;"
    "UID=사용자;PWD=비밀번호"
)
cur = conn.cursor()
cur.execute("SELECT 1 FROM DUAL")
print(cur.fetchone())
```

**SQLAlchemy dialect (SQLAlchemy 1.4 필요)**

```python
from sqlalchemy import create_engine

# DSN-less
engine = create_engine(
    "tibero+pyodbc://사용자:비밀번호@10.0.0.10:8629/tibero?driver=Tibero"
)

# DSN 방식 (host 자리에 DSN 이름, database 생략)
engine = create_engine("tibero+pyodbc://사용자:비밀번호@TIBERO_DSN")
```

URL 파싱 규칙은 `sqlalchemy_tibero/pyodbc.py::create_connect_args` 기준입니다:
`database` 없이 `host` 만 주면 DSN 접속으로, 둘 다 주면 `DRIVER={...};Server=;Port=;Database=`
형태의 DSN-less 접속 문자열로 조립됩니다.

---

## 6. WSL 특유의 함정

| 증상 | 원인 / 해결 |
| --- | --- |
| Tibero client 실행 시 `Permission denied` 또는 이상한 동작 | `/mnt/c/...` (Windows 드라이브)에 압축을 풀었을 때. DrvFs 는 실행권한/심볼릭링크 처리가 다릅니다. **반드시 `/opt` 나 `$HOME` 등 리눅스 파일시스템에 설치**하세요. |
| 서버 접속 타임아웃 | WSL2 는 NAT 뒤에 있습니다. 사내망 Tibero 가 Windows 호스트에서만 보이면 Windows 11 의 미러 모드를 켜세요 — `%USERPROFILE%\.wslconfig` 에 `[wsl2]` / `networkingMode=mirrored` 후 `wsl --shutdown`. |
| 호스트명 해석 실패 | 사내 DNS 가 WSL 에 전파되지 않는 경우. `/etc/wsl.conf` 에 `[network]` / `generateResolvConf=false` 후 `/etc/resolv.conf` 를 사내 DNS 로 고정하거나, `/etc/hosts` 에 Tibero 서버를 직접 등록. |
| WSL1 에서 client 오작동 | WSL1 은 syscall 에뮬레이션이라 `libaio`/스레딩 동작이 다릅니다. `wsl.exe -l -v` 로 확인 후 `wsl --set-version <배포판> 2`. |
| 재부팅 후 환경변수 소실 | `/etc/profile.d/tibero.sh` 는 로그인 셸에서만 읽힙니다. VS Code Remote/서비스 실행 시에는 `~/.bashrc` 또는 systemd unit 의 `Environment=` 에도 넣으세요. |

---

## 7. 트러블슈팅

**`ImportError: libodbc.so.2: cannot open shared object file`**
→ `libodbc2` .deb 미설치. `dpkg -l | grep libodbc2` 확인 후 `sudo dpkg -i debs/libodbc2_*.deb`.

**`[unixODBC][Driver Manager]Can't open lib '.../libtbodbc.so' : file not found`**
→ 파일은 있는데 이 메시지가 뜬다면 대개 **의존 라이브러리**가 없는 것입니다. 진짜 원인 확인:
```bash
ldd /opt/tibero/tibero7/client/lib/libtbodbc.so | grep "not found"
```
`libaio.so.1` 이 없다고 나오면 — Ubuntu 24.04 는 `libaio1t64` 로 이름이 바뀌면서 `.so.1` 대신
`.so.1t64` 를 설치합니다. 심볼릭 링크로 해결:
```bash
sudo ln -s /usr/lib/x86_64-linux-gnu/libaio.so.1t64 /usr/lib/x86_64-linux-gnu/libaio.so.1
sudo ldconfig
```
`libnsl.so.1` 이 없다면 `libnsl2` .deb 설치.

**로그인 단계에서 실패 (Tibero 7 + pyodbc 5.x)**
→ `TBCLI_WCHAR_TYPE=UCS2` 미설정. 파이썬 프로세스 **import 이전에** 설정되어야 합니다.

**한글이 깨짐**
→ `TB_NLS_LANG` 을 서버 캐릭터셋에 맞추세요. 서버 확인:
`SELECT * FROM V$NLS_PARAMETERS WHERE PARAMETER LIKE '%CHARACTERSET%';`

**`pip install` 이 인터넷에 나가려 함**
→ `--no-index --find-links` 를 빠뜨린 경우입니다. 아예 봉인하려면:
```bash
export PIP_NO_INDEX=1
export PIP_FIND_LINKS=/path/to/wheels
```

---

## 8. 대안: JDBC 경로 (ODBC 가 막힐 때)

Tibero client 조달이 어렵거나 네이티브 라이브러리 의존성이 계속 깨지면, **JDBC 드라이버 jar
하나 + JVM** 으로 가는 경로가 반입 심사도 단순하고 의존성도 적습니다.

필요한 것 (모두 cp313 지원 확인됨):

| 구성요소 | 버전 | 비고 |
| --- | --- | --- |
| OpenJDK | 17 (`openjdk-17-jre-headless` .deb) | tbJDBC 는 JDK 8+ 요구 |
| `tibero7-jdbc-17.jar` | 서버 버전 대응 | TmaxSoft 포털. JDK 별 jar 이 분리 제공됨 (`-8`, `-11`, `-17`) |
| `JPype1` | 1.7.1 | `jpype1-1.7.1-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl` 존재 |
| `JayDeBeApi` | 1.2.3 | `py3-none-any` (순수 파이썬) |

```python
import jaydebeapi

conn = jaydebeapi.connect(
    "com.tmax.tibero.jdbc.TbDriver",
    "jdbc:tibero:thin:@10.0.0.10:8629:tibero",
    ["사용자", "비밀번호"],
    "/opt/tibero/jdbc/tibero7-jdbc-17.jar",
)
```

단점: JVM 이 프로세스에 상주하고, SQLAlchemy dialect 가 없어 ORM 을 쓰려면 raw SQL 로
내려가야 합니다. 그래서 **1순위는 ODBC, 2순위가 JDBC** 입니다.

---

## 참고

- [tbCLI and ODBC — TmaxTibero Docs](https://docs.tibero.com/tibero/en/topics/development/tbcli-guide/tbcli-and-odbc)
- [unixODBC – Tibero Integration Guide (Linux)](https://support.tibero.com/hc/en-us/articles/14622849919759-unixODBC-Tibero-Integration-Guide-Linux)
- [Login to Tibero7 fails with pyodbc 5.x, works with 4.x — pyodbc Discussion #1371](https://github.com/mkleehammer/pyodbc/discussions/1371)
- [sqlalchemy-tibero — PyPI](https://pypi.org/project/sqlalchemy-tibero/) / [GitHub](https://github.com/ybjeon01/sqlalchemy-tibero)
- [Introduction to Tibero JDBC — TmaxTibero Docs](https://docs.tmaxtibero.com/tibero/en/topics/development/jdbc-developers-guide/introduction-to-tibero-jdbc)
- [pyodbc — GitHub](https://github.com/mkleehammer/pyodbc)
