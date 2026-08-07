# Tibero 폐쇄망 Python 조회 킷

폐쇄망(인터넷 차단) 서버에서 **Tibero DB 를 SELECT 해서 파이썬으로 활용**하기 위한
설치 파일 + 예제 코드 묶음입니다.

- 대상 파이썬: **3.13** (cp313 휠)
- 대상 서버: **`<IP>:4030`**
- 접속 방식: **JDBC** / **ODBC** / **pytibero** — `.env` 한 줄로 전환

인터넷이 되는 곳에서 이 디렉터리째 zip 으로 말아서 반입한 뒤,
폐쇄망에서 스크립트 하나로 오프라인 설치합니다.

---

## 1. 전체 흐름

```
[인터넷 되는 PC]                              [폐쇄망 서버]
  01_download_wheels.sh   → wheelhouse/
  02_download_apt.sh      → debs/           ─── zip 반입 ──→   05_install_offline.sh
  03_download_runtime.sh  → runtime/                            + Tibero JDBC jar 복사
  04_make_zip.sh          → *.zip                               + .env 작성
                                                                → python -m tibero_client.cli ping
```

반입 담당자가 챙길 것은 **zip 1개 + Tibero JDBC jar 1개** 입니다.
jar 는 상용 파일이라 여기 포함할 수 없고, 사내 Tibero 서버에서 직접 복사해야 합니다
(→ [`drivers/README.md`](drivers/README.md)).

---

## 2. 무엇이 필요한가

### 2-1. pip 라이브러리

| 패키지 | 용도 | 필수 여부 |
|---|---|---|
| `JPype1` | 파이썬 ↔ JVM 브리지 | JDBC 쓰면 필수 |
| `JayDeBeApi` | JDBC 를 DB-API 2.0 으로 감쌈 | JDBC 쓰면 필수 |
| `pyodbc` | ODBC 드라이버 매니저 바인딩 | ODBC 쓰면 필수 |
| `pytibero` | 비공식 Tibero DB-API 2.0 래퍼 (pyodbc/tbcli 백엔드) | pytibero 쓰면 필수 |
| `python-dotenv` | `.env` 로 접속정보 분리 | 필수 |
| `PyYAML` | 설정 파일 파싱 | 필수 |
| `pandas` | 조회 결과 분석 | 선택 |
| `openpyxl` | xlsx 내보내기 | 선택 |
| `tabulate`, `rich` | 콘솔 출력 | 선택 |
| `pytest`, `pytest-mock` | DB 없이 로직 테스트 | 선택 |

> **`pytibero` 에 대하여** — PyPI 에 `pytibero` 라는 **비공식(커뮤니티)** DB-API 2.0
> 커넥터가 있습니다(Apache-2.0). 다만 이건 자체 프로토콜 구현이 아니라
> **`pyodbc` 또는 Tibero 네이티브 `libtbcli.so` 위에 씌운 래퍼**입니다.
> 즉 `pytibero` 를 쓰더라도 **Tibero ODBC 드라이버나 클라이언트 라이브러리는
> 여전히 필요합니다.** 반입 준비물이 줄어들지는 않습니다.
>
> `cx_Oracle`/`oracledb` 는 Tibero 가 Oracle 호환 문법을 지원해도 **접속되지 않습니다**
> (프로토콜이 다름). 시도하지 마세요.

### 2-2. apt-get 패키지

| 패키지 | 용도 | 필수 여부 |
|---|---|---|
| `openjdk-17-jre-headless` | JPype 가 쓸 JVM | JDBC 쓰면 필수 |
| `unixodbc` | ODBC 드라이버 매니저 | ODBC 쓰면 필수 |
| `unixodbc-dev` | pyodbc 를 소스 빌드할 때만 | 대개 불필요 (휠 있음) |
| `libaio1` | Tibero 클라이언트(TAC) 의존성 | ODBC/tbsql 쓰면 필요 |
| `zip`, `unzip` | 반입 파일 압축 해제 | 편의 |

배포판에 따라 `libaio1` → `libaio1t64`, `openjdk-17-*` → `openjdk-11-*` 로
이름이 다를 수 있습니다. `02_download_apt.sh` 는 없는 패키지를 만나면 건너뜁니다.

### 2-3. 그 외

- **Tibero JDBC jar**: `$TB_HOME/client/lib/jar/tibero7-jdbc.jar` (또는 `tibero6-`)
- **(ODBC 선택 시) Tibero 클라이언트**: `libtbodbc.so` + `tbdsn.tbr`
- **(폐쇄망에 3.13 이 없으면) Python 3.13 정적 빌드**: `03_download_runtime.sh` 가 받아옵니다

> Ubuntu 22.04 기본 파이썬은 3.10, 24.04 는 3.12 입니다.
> **폐쇄망에 3.13 이 이미 있는지 먼저 확인**하세요. 없으면 `runtime/` 을 꼭 챙기세요.

---

## 3. 인터넷 되는 곳에서 (반출 준비)

```bash
cd tibero_offline_kit
chmod +x scripts/*.sh

# 1) pip 휠 — 폐쇄망 서버가 구형이면 PLATFORM=manylinux2014_x86_64 (기본값)
./scripts/01_download_wheels.sh

# 2) apt deb — ★ 폐쇄망 서버와 같은 OS 버전에서 실행해야 합니다 ★
#    로컬 OS 가 다르면 도커로:
#    docker run --rm -v "$PWD:/w" -w /w ubuntu:22.04 bash scripts/02_download_apt.sh
./scripts/02_download_apt.sh

# 3) (선택) Python 3.13 / JRE tar.gz
./scripts/03_download_runtime.sh

# 4) zip 생성 (.env 는 자동 제외)
./scripts/04_make_zip.sh
#    메일/USB 용량 제한이 있으면 2개로 분할:
#    SPLIT_MB=25 ./scripts/04_make_zip.sh
```

### zip 이 2개로 분할된 경우

`_1_core.zip` 은 코드 + 핵심 휠, `_2_wheels.zip` 은 덩치 큰 휠(numpy/pandas)입니다.
**두 파일을 같은 상위 디렉터리에서 풀어야** `wheelhouse/` 로 합쳐집니다.

```bash
mkdir -p ~/work && cd ~/work
unzip tibero_offline_kit_YYYYMMDD_1_core.zip     # tibero_offline_kit/ 생성
unzip -o tibero_offline_kit_YYYYMMDD_2_wheels.zip # 같은 자리에서 병합
ls tibero_offline_kit/wheelhouse/*.whl | wc -l    # 27 이면 정상
```

`_2_wheels.zip` 을 못 가져갔어도 **`_1_core.zip` 만으로 DB 조회는 전부 동작합니다.**
`requirements.txt`(JDBC/ODBC 접속에 필요한 전부)가 1번에 들어 있고,
pandas·openpyxl 같은 선택 패키지만 2번에 있습니다.

`01` 실행 후 생기는 `requirements.lock.txt` 가 **실제 반입된 버전 목록**입니다.
보안심사 자료로 쓰기 좋습니다. 파일 해시는 `04` 가 출력합니다.

---

## 4. 폐쇄망 서버에서 (설치)

```bash
unzip tibero_offline_kit_YYYYMMDD.zip
cd tibero_offline_kit
chmod +x scripts/*.sh

# 1) 설치 (apt → venv → pip 오프라인 → 점검)
./scripts/05_install_offline.sh
#    Python 3.13 을 따로 풀었다면:
#    PYTHON=/opt/python/bin/python3 ./scripts/05_install_offline.sh

# 2) JDBC 드라이버 복사
cp $TB_HOME/client/lib/jar/tibero7-jdbc.jar drivers/

# 3) 접속 정보 작성
cp .env.example .env
vi .env        # TIBERO_HOST, TIBERO_PORT=4030, TIBERO_DB, 계정/비밀번호

# 4) 확인
source .venv/bin/activate
python scripts/check_env.py --connect
python -m tibero_client.cli ping
```

`pip install --no-index` 를 쓰기 때문에 설치 중 외부로 나가는 트래픽이 **전혀 없습니다.**

---

## 5. 사용법

### CLI

```bash
python -m tibero_client.cli ping
python -m tibero_client.cli tables --owner SCOTT
python -m tibero_client.cli describe CUST
python -m tibero_client.cli query "SELECT * FROM CUST WHERE BRANCH_CD = ?" -p 0101
python -m tibero_client.cli export "SELECT * FROM TRAN_HIST" -o out/tran.csv
python -m tibero_client.cli export -f queries/monthly.sql -o out/monthly.xlsx
```

### 코드

```python
from tibero_client import make_client, setup_logging

setup_logging()

with make_client() as db:
    # 결과는 컬럼명 -> 값 의 dict 리스트
    rows = db.query(
        "SELECT CUST_NO, NM, AMT FROM CUST WHERE BRANCH_CD = ? AND REG_DT >= ?",
        ["0101", "20260101"],
    )
    for row in rows:
        print(row["CUST_NO"], row["NM"])

    # 수백만 건이면 스트리밍
    for row in db.iter_rows("SELECT * FROM TRAN_HIST"):
        ...
```

### 예제 파일

| 파일 | 내용 |
|---|---|
| `examples/01_simple_select.py` | 접속 → SELECT → dict 로 받기 |
| `examples/02_bind_params.py` | 바인드 파라미터, IN 절, ROWNUM 페이징 |
| `examples/03_bulk_export.py` | 대량 조회 → CSV/Excel 스트리밍 저장 |
| `examples/04_pool_and_threads.py` | 커넥션 풀 + 멀티스레드 (JVM attach 처리) |

### 테스트 (DB 없이 실행 가능)

```bash
pytest
```

가짜 드라이버로 SQL 생성/파라미터 바인딩/에러 처리를 검증합니다.
폐쇄망 반입 직후 코드가 온전한지 확인하는 용도로도 씁니다.

---

## 6. 어느 경로를 고를까

|  | `jdbc` | `odbc` | `pytibero` |
|---|---|---|---|
| 반입 준비물 | JRE + jar 1개 | Tibero 클라이언트 + unixODBC | pytibero + **백엔드 준비물 동일** |
| 백엔드 | JayDeBeApi → JDBC | pyodbc → unixODBC | pyodbc **또는** 네이티브 tbcli |
| 설치 난이도 | 낮음 | 중간 (`odbcinst.ini`, `LD_LIBRARY_PATH`) | 중간 (백엔드에 종속) |
| 메모리 | JVM 만큼 더 씀 (수백 MB) | 가벼움 | 가벼움 |
| 기동 속도 | JVM 기동 오버헤드 | 빠름 | 빠름 |
| 멀티스레드 | 스레드마다 JVM attach 필요 | 신경 쓸 것 없음 | 신경 쓸 것 없음 |
| 지원 | JayDeBeApi/JPype (성숙) | pyodbc (성숙) | 비공식 커뮤니티, 0.2.0 |

세 경로 모두 `paramstyle` 이 qmark(`?`)라 **조회 코드는 완전히 동일**합니다.
`.env` 의 `TIBERO_DRIVER` 한 줄만 바꾸면 됩니다.

**고르는 기준**

- 이미 폐쇄망에 `pytibero` + `pyodbc` 가 깔려 있다 → `TIBERO_DRIVER=pytibero` 그대로 쓰세요.
  단, ODBC 백엔드라면 `libtbodbc.so` 등록이 되어 있어야 합니다(`odbcinst -q -d` 로 확인).
- 완전 신규 구축이고 반입을 최소화하고 싶다 → `jdbc`. jar 하나면 끝입니다.
- Tibero 클라이언트가 이미 깔려 있고 JVM 메모리가 부담 → `odbc` 또는
  `pytibero` + `TIBERO_PYTIBERO_BACKEND=tbcli` (unixODBC 등록 없이 `libtbcli.so` 직접 적재).

> `pytibero` 는 TmaxSoft 공식 제품이 아닌 커뮤니티 프로젝트(0.2.0)입니다.
> 은행 폐쇄망 반입 시 보안심사에서 공급망 항목으로 걸릴 수 있으니,
> 이미 승인받아 설치된 상태인지 먼저 확인하세요. 대안이 필요하면 `jdbc` 경로가
> 기능적으로 동일하게 동작합니다.

---

## 7. 구조

```
tibero_offline_kit/
├── README.md
├── requirements*.txt          # 필수 / 선택 / 개발
├── .env.example               # 접속정보 템플릿
├── pyproject.toml             # pytest, ruff 설정
├── scripts/
│   ├── 01_download_wheels.sh  # [외부] pip 휠 받기
│   ├── 02_download_apt.sh     # [외부] deb 받기
│   ├── 03_download_runtime.sh # [외부] Python 3.13 / JRE tar.gz
│   ├── 04_make_zip.sh         # [외부] 반입 zip 생성
│   ├── 05_install_offline.sh  # [폐쇄망] 오프라인 설치
│   └── check_env.py           # [폐쇄망] 환경 점검
├── tibero_client/
│   ├── config.py              # .env 로딩 + 검증
│   ├── errors.py
│   ├── logging_conf.py
│   ├── repository.py          # 자주 쓰는 SELECT 패턴
│   ├── service.py             # CSV/Excel/집계/출력
│   ├── cli.py
│   └── db/
│       ├── base.py            # 공통 조회 로직 (dict 반환, 스트리밍)
│       ├── jdbc.py            # JPype + JayDeBeApi
│       ├── odbc.py            # pyodbc
│       ├── pytibero_driver.py # pytibero (pyodbc/tbcli 백엔드)
│       └── pool.py            # 커넥션 풀
├── examples/                  # 실행 가능한 예제 4종
├── tests/                     # DB 없이 도는 테스트
├── conf/                      # odbcinst.ini / odbc.ini / tbdsn.tbr 샘플
├── drivers/                   # ★ Tibero JDBC jar 를 여기에 두세요
└── docs/
    ├── TROUBLESHOOTING.md     # 자주 터지는 오류와 해결
    └── RHEL.md                # RHEL/CentOS 계열 반입 방법
```

---

## 8. 보안 유의사항

- **`.env` 는 절대 커밋/반출하지 마세요.** `.gitignore` 와 `04_make_zip.sh` 에서 제외됩니다.
- 비밀번호는 소스에 하드코딩하지 말고 `.env` 또는 사내 비밀관리 체계를 쓰세요.
- SQL 은 **반드시 `?` 바인드 파라미터**로 값을 넘기세요. 문자열 포매팅은 SQL 인젝션입니다.
  테이블/컬럼명처럼 바인드가 안 되는 자리는 `repository.quote_identifier()` 로 검증합니다.
- 반입 전 `requirements.lock.txt` 와 zip SHA256 을 보안팀에 제출하면 심사가 수월합니다.

---

## 9. 문제가 생기면

[`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) 를 먼저 보세요.
`java.lang.ClassNotFoundException`, `libjvm.so not found`, 한글 깨짐,
`ORA-`/`TBR-` 오류, `data source name not found` 등 실제로 자주 겪는 것들을 정리했습니다.

가장 먼저 할 일은 항상:

```bash
python scripts/check_env.py --connect
```
