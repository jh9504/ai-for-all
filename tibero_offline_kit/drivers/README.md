# drivers/

Tibero JDBC 드라이버 jar 를 여기에 둡니다.

**이 jar 는 TmaxData 상용 제품에 포함된 파일이라 이 kit 에 넣어 배포할 수 없습니다.**
사내 Tibero 서버나 설치 미디어에서 직접 복사해 오세요.

## 어디서 가져오나

Tibero 서버 또는 클라이언트가 설치된 장비에서:

```bash
ls $TB_HOME/client/lib/jar/
# tibero7-jdbc.jar   (Tibero 7)
# tibero6-jdbc.jar   (Tibero 6)

cp $TB_HOME/client/lib/jar/tibero7-jdbc.jar /경로/tibero_offline_kit/drivers/
```

## 버전 확인

```bash
unzip -p tibero7-jdbc.jar META-INF/MANIFEST.MF
```

## .env 설정

```
TIBERO_JDBC_JAR=./drivers/tibero7-jdbc.jar
TIBERO_JDBC_CLASS=com.tmax.tibero.jdbc.TbDriver
```

드라이버 클래스명은 Tibero 6/7 모두 `com.tmax.tibero.jdbc.TbDriver` 로 같습니다.
접속 URL 형식도 동일합니다:

```
jdbc:tibero:thin:@<호스트>:<포트>:<SID>
예) jdbc:tibero:thin:@10.0.0.1:4030:tibero
```

## ODBC 를 쓸 경우

jar 대신 `$TB_HOME/client/lib/libtbodbc.so` 가 필요하며,
`conf/odbcinst.ini.sample` 을 참고해 unixODBC 에 등록합니다.
