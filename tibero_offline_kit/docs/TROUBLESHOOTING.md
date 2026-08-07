# 자주 터지는 오류와 해결

가장 먼저:

```bash
source .venv/bin/activate
python scripts/check_env.py --connect
```

---

## 설치 단계

### `ERROR: Could not find a version that satisfies the requirement ...`

`--no-index` 로 설치하는데 `wheelhouse/` 에 해당 휠이 없다는 뜻입니다.

```bash
ls wheelhouse/ | grep -i <패키지명>
```

없으면 외부망에서 다시 받아야 합니다. 있는데도 실패하면 **파일명의 태그**를 보세요.
`cp313` 이 아니면 파이썬 버전이 안 맞는 겁니다.

```bash
python -c "import sys, sysconfig; print(sys.version_info, sysconfig.get_platform())"
```

`3.13` 이 아니라면 → `runtime/README.md` 로 3.13 을 먼저 설치하고
`PYTHON=/opt/python/bin/python3 ./scripts/05_install_offline.sh`.

### `is not a supported wheel on this platform`

플랫폼 태그 불일치입니다. 서버가 최신 배포판이면:

```bash
PLATFORM=manylinux_2_28_x86_64 ./scripts/01_download_wheels.sh   # 외부망에서 다시
```

서버 glibc 확인: `ldd --version`
(2.17 이상 → manylinux2014, 2.28 이상 → manylinux_2_28 도 가능)

### `dpkg: dependency problems prevent configuration of ...`

`debs/` 에 의존 패키지가 빠졌거나 OS 버전이 다릅니다.

```bash
cat /etc/os-release      # 폐쇄망 서버
```

이 버전과 **동일한** 환경에서 `02_download_apt.sh` 를 다시 돌리세요.
도커가 가장 편합니다:

```bash
docker run --rm -v "$PWD:/w" -w /w ubuntu:22.04 bash scripts/02_download_apt.sh
```

---

## JDBC 경로

### `JVMNotFoundException: No JVM shared library file (libjvm.so) found`

JPype 가 JVM 을 못 찾습니다.

```bash
# 1) java 가 있는지
which java && java -version

# 2) JAVA_HOME 을 JRE 루트로 (bin 상위)
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH="$JAVA_HOME/bin:$PATH"

# 3) 실제 libjvm.so 위치 확인
find "$JAVA_HOME" -name 'libjvm.so' 2>/dev/null
```

`.bashrc` 나 `.env` 에 `JAVA_HOME` 을 넣어 고정하세요.

### `java.lang.ClassNotFoundException: com.tmax.tibero.jdbc.TbDriver`

jar 경로가 틀렸거나 파일이 깨졌습니다.

```bash
ls -l drivers/
unzip -l drivers/tibero7-jdbc.jar | grep TbDriver
```

`.env` 의 `TIBERO_JDBC_JAR` 이 실제 파일을 가리키는지 확인하세요.
상대경로는 프로젝트 루트 기준입니다.

### `OSError: JVM is already started`

한 프로세스에서 JVM 은 한 번만 뜹니다(재시작 불가). 노트북/대화형 셸에서
설정을 바꿔가며 여러 번 접속하면 납니다. **프로세스를 새로 띄우세요.**

### 스레드에서 조회하면 죽거나 멈춤

JPype 는 스레드마다 JVM attach 가 필요합니다.

```python
from tibero_client.db.jdbc import ensure_jvm
ensure_jvm(config)   # 각 워커 스레드 시작 시 1회
```

`examples/04_pool_and_threads.py` 참고.

### 조회는 되는데 값이 `java.lang.String` 같은 객체로 나옴

`db/jdbc.py` 의 `_normalize()` 가 변환을 담당합니다. 새로운 타입을 만나면
그 함수에 분기를 추가하세요. CLOB/BLOB/BigDecimal/Timestamp 는 이미 처리돼 있습니다.

---

## ODBC 경로

### `Data source name not found and no default driver specified`

unixODBC 에 드라이버가 등록되지 않았습니다.

```bash
odbcinst -j          # 설정 파일 위치
odbcinst -q -d       # 등록된 드라이버 목록
odbcinst -q -s       # 등록된 DSN 목록

sudo odbcinst -i -d -f conf/odbcinst.ini.sample
```

`.env` 의 `TIBERO_ODBC_DRIVER_NAME` 이 `odbcinst -q -d` 출력의 `[이름]` 과
정확히 일치해야 합니다.

### `Can't open lib '.../libtbodbc.so' : file not found`

파일은 있는데 **의존 라이브러리**가 없는 경우가 대부분입니다.

```bash
ldd /home/tibero/tibero7/client/lib/libtbodbc.so | grep 'not found'

export TB_HOME=/home/tibero/tibero7
export LD_LIBRARY_PATH=$TB_HOME/client/lib:$LD_LIBRARY_PATH
```

`libaio.so.1 not found` 이면 → `apt install libaio1` (또는 `libaio1t64`).

---

## pytibero 경로

### `InterfaceError: pyodbc is required to use pytibero`

`pytibero` 는 자체 프로토콜이 아니라 **pyodbc 위의 래퍼**입니다. pyodbc 와
unixODBC, Tibero ODBC 드라이버가 모두 있어야 합니다.

```bash
pip install --no-index --find-links=./wheelhouse pyodbc
odbcinst -q -d          # Tibero 드라이버가 목록에 있어야 함
```

ODBC 준비가 부담이면 네이티브 백엔드로 우회할 수 있습니다:

```
TIBERO_PYTIBERO_BACKEND=tbcli
TIBERO_TBCLI_LIBRARY=/home/tibero/tibero7/client/lib/libtbcli.so
```

### `Data source name not found` (pytibero + pyodbc 백엔드)

pytibero 의 드라이버 이름 기본값은 **`Tibero 7 ODBC Driver`** 인데,
이 킷의 `conf/odbcinst.ini.sample` 은 섹션명이 `[Tibero]` 입니다. 둘을 맞추세요.

```bash
odbcinst -q -d          # 실제 등록된 이름 확인 (예: [Tibero])
```

```
# .env — 위 출력과 정확히 일치시킵니다
TIBERO_ODBC_DRIVER_NAME=Tibero
```

### `unsupported backend: ...`

`TIBERO_PYTIBERO_BACKEND` 는 `pyodbc` 또는 `tbcli` 만 됩니다. `jdbc` 를 쓰려면
백엔드가 아니라 `TIBERO_DRIVER=jdbc` 로 지정하세요.

### tbcli 백엔드에서 libtbcli.so 적재 실패

```bash
ls -l $TB_HOME/client/lib/libtbcli.so
ldd $TB_HOME/client/lib/libtbcli.so | grep 'not found'
export LD_LIBRARY_PATH=$TB_HOME/client/lib:$LD_LIBRARY_PATH
```

`libaio.so.1 not found` 이면 → `apt install libaio1` (또는 `libaio1t64`).

### pytibero 백엔드에서 한글이 깨진다

`tbcli` 백엔드에는 `setdecoding`/`setencoding` 이 없어 `TIBERO_ODBC_ENCODING`
설정이 적용되지 않습니다(이 킷은 pyodbc 백엔드일 때만 적용합니다).
tbcli 에서 한글이 깨지면 클라이언트 캐릭터셋 환경변수를 맞추세요.

```bash
export TB_NLS_LANG=MSWIN949     # 또는 UTF8 — DB 캐릭터셋과 동일하게
```

---

## 접속/조회

### 한글이 깨진다 (`???` 또는 모지바케)

DB 캐릭터셋과 클라이언트 인코딩이 다릅니다. 먼저 DB 쪽을 확인:

```sql
SELECT * FROM V$NLS_PARAMETERS WHERE PARAMETER LIKE '%CHARACTERSET%';
```

- `MSWIN949` / `EUC-KR` → `.env` 에 `TIBERO_ODBC_ENCODING=cp949`
- `UTF8` → `TIBERO_ODBC_ENCODING=utf-8`

JDBC 는 드라이버가 알아서 UTF-16 으로 주고받으므로 대개 문제가 없지만,
JVM 기본 인코딩을 못 박아두면 안전합니다:

```
TIBERO_JVM_ARGS=-Dfile.encoding=UTF-8
```

CSV 를 Windows Excel 로 열 때 깨진다면 인코딩이 아니라 BOM 문제입니다.
`rows_to_csv()` 기본값 `utf-8-sig` 를 그대로 쓰세요. 사내 표준이 cp949 라면
`--encoding cp949`.

### 접속이 한참 걸리다 실패

방화벽에서 4030 이 막혔을 가능성이 큽니다.

```bash
# 포트 열림 확인 (nc 가 없으면 아래 파이썬 한 줄)
nc -zv <IP> 4030
python -c "import socket;s=socket.create_connection(('<IP>',4030),5);print('OK');s.close()"
```

여기서 실패하면 파이썬 문제가 아니라 네트워크 문제입니다. 방화벽 담당자에게
**출발지 서버 IP → 대상 IP:4030 TCP** 허용을 요청하세요.

### `TBR-15027: Table or view does not exist` 인데 테이블은 분명히 있음

접속 계정에 권한이 없거나 스키마(owner)가 다릅니다.

```sql
SELECT USER FROM DUAL;
SELECT OWNER, TABLE_NAME FROM ALL_TABLES WHERE TABLE_NAME = 'CUST';
```

다른 스키마면 `SCOTT.CUST` 처럼 소유자를 붙이거나 시노님을 만드세요.

### 대량 조회에서 메모리 부족 / OOM

`query()` 는 결과를 전부 메모리에 올립니다. `iter_rows()` / `iter_batches()` 로
바꾸고 `TIBERO_FETCH_SIZE` 를 조절하세요.

```python
for row in db.iter_rows("SELECT * FROM TRAN_HIST"):
    ...
```

JDBC 라면 JVM 힙도 같이 키워야 합니다: `TIBERO_JVM_ARGS=-Xmx2048m`

### 쿼리가 안 끝난다

`.env` 의 `TIBERO_QUERY_TIMEOUT` 은 **ODBC 에서만** 적용됩니다
(pyodbc 의 `connection.timeout`). JDBC 경로는 JayDeBeApi 구조상 문장 단위
타임아웃을 걸 수 없으니, 긴 쿼리는 DB 쪽 리소스 플랜이나 `ROWNUM` 제한으로
방어하세요.

---

## 그래도 안 되면

`check_env.py` 출력 전체와 아래를 함께 정리해 문의하세요.

```bash
python scripts/check_env.py --connect 2>&1 | tee check_env.log
pip list
cat /etc/os-release
java -version 2>&1
```
