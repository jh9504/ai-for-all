# 근처 역 도착 알림 (Android 개인용 앱) 명세

## 1. 만들 것

버튼을 한 번 누르면, 현재 위치에서 가장 가까운 수도권 지하철역을 찾아 그 역의 실시간 도착 정보를 알림으로 띄우는 앱.

- 사용자는 1명(본인), 갤럭시 폰. 플레이스토어 배포 없음. USB로 직접 설치.
- 광고, 로그인, 서버, 분석 도구 없음.
- 자동 감지(위치 상시 확인)는 만들지 않는다. **버튼을 눌렀을 때만** 동작한다.

### 완료 기준

1. 홈 화면 위젯 버튼(1x1, 누르기 쉬운 크기)을 누르면 몇 초 안에 알림이 뜬다.
2. 상단바 빠른 설정 타일을 눌러도 똑같이 동작한다.
3. 앱이 완전히 종료된 상태에서도 1, 2가 동작한다.
4. 앱 아이콘을 열면 권한 상태와 "지금 확인" 버튼이 있는 간단한 화면이 나온다.
5. 9장의 테스트가 모두 통과한다.

## 2. 기술 제안

- Kotlin, Gradle Kotlin DSL, minSdk 31, targetSdk는 설치된 최신 안정 버전.
- 위젯: AppWidgetProvider 또는 Glance. 타일: TileService.
- 위젯과 타일은 **투명 Activity**를 띄우고, 그 Activity가 위치 확인, API 호출, 알림 표시를 끝낸 뒤 스스로 닫히는 구조를 권한다. 앱이 화면에 있는 동안 위치를 쓰므로 "항상 허용" 위치 권한이 필요 없을 것으로 본다. Android 14 이상의 타일은 PendingIntent를 받는 `startActivityAndCollapse`를 써야 하는 것으로 안다. 두 가지 모두 공식 문서로 확인하고 진행할 것.
- 위치: `FusedLocationProviderClient.getCurrentLocation`(높은 정확도), 제한 시간 8초. 실패하면 2분 이내의 마지막 위치를 쓰고, 그것도 없으면 "위치를 찾지 못했어요" 알림.
- 권한: 정확한 위치, 알림(POST_NOTIFICATIONS), 인터넷. 앱 첫 화면에서 요청한다.
- 역 찾기와 문구 만들기는 Android에 의존하지 않는 순수 Kotlin으로 분리하고, 현재 시각을 인자로 받아 단위 테스트가 가능하게 한다.

## 3. API 키

- 키는 코드, 이 문서, git에 넣지 않는다. `local.properties`에서 읽어 BuildConfig로 전달한다.
- `local.properties`가 `.gitignore`에 있는지 확인한다.

```
SEOUL_API_KEY=여기에_키
```

## 4. 서울시 실시간 도착 API

```
GET http://swopenapi.seoul.go.kr/api/subway/{KEY}/json/realtimeStationArrival/0/30/{역이름 URL 인코딩}
```

- **http로 호출해 동작을 확인했다.** Android는 기본으로 http를 막으므로 `network_security_config`에서 이 호스트 하나만 허용한다.
- 하루 1,000건 제한. 버튼을 연속으로 눌러도 5초 안에는 다시 호출하지 않는다.
- 정상 응답은 `errorMessage.code`가 `INFO-000`이고 `realtimeArrivalList` 배열이 있다. 데이터가 없으면 이 배열이 없을 수 있다.
- 방향별로 보통 2대까지만 온다.

| 필드 | 뜻 | 예 |
|---|---|---|
| subwayId | 호선 코드 | 1003 |
| updnLine | 상행/하행, 2호선은 내선/외선 | 상행 |
| trainLineNm | 행선지와 다음 역 방면 | 대화행 - 약수방면 |
| bstatnNm | 종착역 | 대화 |
| barvlDt | 도착까지 남은 초(문자열). 0이면 정보 없음 | 390 |
| arvlMsg2 | 안내 문구 | 6분 30초 후 (신사), [8]번째 전역 (개봉) |
| arvlCd | 0 진입, 1 도착, 2 출발, 3 전역 출발, 4 전역 진입, 5 전역 도착, 99 운행 중 | 99 |
| btrainSttus | 일반, 급행 등 | 일반 |
| recptnDt | 정보가 만들어진 시각(한국 시간) | 2026-12-30 09:47:25 |

### 실제로 겪은 함정

- `recptnDt`가 현재보다 늦다. 도착 시각은 **recptnDt + barvlDt**로 계산하고, 남은 시간은 거기서 현재 시각을 뺀다. barvlDt를 그대로 보여주면 틀린다.
- 1호선은 시청역에서 `barvlDt`가 0으로 왔다. 이때는 arvlCd와 arvlMsg2로 표시한다.
- 떠난 것으로 보이는 열차가 "시청 도착"으로 남아 있었다. 그래서 오래된 항목은 버린다(6장).

## 5. 가까운 역 찾기

- `stations.json`을 앱 자원으로 넣는다. 568개 항목, `name`(표시용), `apiName`(API 호출용), `lat`, `lon`.
- 화면에는 `name`, API에는 `apiName`을 쓴다. 천호는 `천호(풍납토성)`처럼 API 이름이 다르다.
- `양평`, `신촌`은 서로 다른 두 역이라 항목이 두 개씩 있다. 이름으로 중복 제거하지 않는다.
- 직선거리로 가장 가까운 역을 고른다. 2km 안에 없으면 "근처에 역이 없어요".
- 좌표 출처는 OpenStreetMap(ODbL)이다. 앱 화면 아래에 `역 좌표: © OpenStreetMap contributors`를 표시한다.
- 인천 1·2호선, 김포골드라인, 용인·의정부경전철만 지나는 역은 뺐다.

## 6. 도착 정보 처리 규칙

항목마다 `지난 시간 = 현재 - recptnDt`를 구한 뒤 차례로 적용한다.

1. barvlDt가 0보다 크면 도착 시각과 남은 분(내림)을 구한다. 남은 분이 음수면 버리고, 0이면 "곧 도착".
2. barvlDt가 0이고 arvlCd가 2이거나 지난 시간이 15분을 넘으면 버린다.
3. arvlCd 0, 1: 지난 시간이 90초를 넘으면 버리고, 아니면 "지금 도착".
4. arvlCd 3, 4, 5: 180초를 넘으면 버리고, 아니면 "곧 도착".
5. 그 밖에는 `[8]번째 전역`에서 숫자를 뽑아 "8역 전". 숫자가 없으면 arvlMsg2 그대로.

호선과 방면이 같은 것끼리 묶고, 호선 코드 순으로 정렬하고, 묶음마다 2대까지만 보여준다.

## 7. 알림 모양

- 제목 `근처 지하철`, 펼친 알림(BigTextStyle), 항상 같은 알림 ID로 덮어쓴다.
- 갤럭시에서 알림 본문이 **10줄에서 잘리는 것을 확인했다.** 그래서 방면 수에 따라 형식을 바꾼다.

방면 2개 이하(2026-12-30 09:48:00 기준):

```
📍 금호역
🟠 3호선 약수 방면
09:48 · 곧 도착 (대화행)
09:53 · 5분 남음 (대화행)
🟠 3호선 옥수 방면
09:48 · 곧 도착 (오금행)
09:52 · 4분 남음 (오금행)
```

방면 3~4개(2026-12-31 11:08:20 기준):

```
📍 시청역
🔵 1호선 종각 방면
양주행 지금 도착 · 동두천행 8역 전
🔵 1호선 서울 방면
용산행 지금 도착
🟢 2호선 충정로 방면
11:12 성수행 3분 · 11:17 성수행 8분
🟢 2호선 을지로입구 방면
11:09 성수행 1분 · 11:14 성수행 6분
```

방면 5개 이상은 한 줄에 하나씩, 남은 시간만:

```
🔵 1호선 시청 방면 2분, 7분
```

호선 표시:

| 코드 | 표시 | 코드 | 표시 | 코드 | 표시 |
|---|---|---|---|---|---|
| 1001 | 🔵 1호선 | 1008 | 🔴 8호선 | 1075 | 🟡 수인분당선 |
| 1002 | 🟢 2호선 | 1009 | 🟡 9호선 | 1077 | 🔴 신분당선 |
| 1003 | 🟠 3호선 | 1032 | 🟣 GTX-A | 1081 | 🔵 경강선 |
| 1004 | 🔵 4호선 | 1063 | 🟢 경의중앙선 | 1092 | 🟢 우이신설선 |
| 1005 | 🟣 5호선 | 1065 | 🔵 공항철도 | 1093 | 🟢 서해선 |
| 1006 | 🟤 6호선 | 1067 | 🟢 경춘선 | 1094 | 🔵 신림선 |
| 1007 | 🟢 7호선 | | | | |

실패했을 때도 반드시 알림을 띄운다: 위치 실패, 인터넷 연결 실패, 근처 역 없음, `실시간 정보가 없어요`, API 오류(코드 포함, 키는 노출 금지).

## 8. 참고 구현 (JavaScript)

6장과 7장의 규칙을 구현해 예시 데이터로 확인한 코드다. 설명과 다르면 이 코드를 따른다. `LINE`은 7장 표와 같다.

```js
function read(t, now) {
  var made = new Date(t.recptnDt.replace(" ", "T") + "+09:00").getTime();
  var old = (now - made) / 1000;
  var sec = Number(t.barvlDt);
  var code = String(t.arvlCd);
  var fast = t.btrainSttus && t.btrainSttus !== "일반" ? " " + t.btrainSttus : "";
  var r = { to: t.bstatnNm + "행" + fast, clock: "", left: "" };
  if (sec) {
    var at = made + sec * 1000;
    var min = Math.floor((at - now) / 60000);
    if (min < 0) return null;
    r.clock = new Date(at + 9 * 3600000).toISOString().substr(11, 5);
    r.left = min < 1 ? "곧 도착" : min + "분";
    return r;
  }
  if (code === "2" || old > 900) return null;
  if (code === "0" || code === "1") {
    if (old > 90) return null;
    r.left = "지금 도착";
    return r;
  }
  if (code === "3" || code === "4" || code === "5") {
    if (old > 180) return null;
    r.left = "곧 도착";
    return r;
  }
  var n = parseInt(String(t.arvlMsg2).replace("[", ""), 10);
  r.left = n ? n + "역 전" : t.arvlMsg2;
  return r;
}
try {
  var st = STATION_API_NAME_URLENCODED;
  var data = PARSED_RESPONSE_JSON;
  if (st !== "none" && !data) throw new Error("res 변수가 비어 있어요");
  var list = (st !== "none" && data.realtimeArrivalList) || [];
  var now = Date.now();
  var groups = new Map();
  for (var i = 0; i < list.length; i++) {
    var t = list[i];
    var way = String(t.trainLineNm).split(" - ").at(1) || t.updnLine;
    way = way.replace(/\(.*/, "").trim().replace(/방면$/, " 방면");
    var head = (LINE[t.subwayId] || "🚇") + " " + way;
    var r = read(t, now);
    if (!r) continue;
    if (!groups.has(head)) groups.set(head, { id: Number(t.subwayId), rows: [] });
    var g = groups.get(head);
    if (g.rows.length < 2) g.rows.push(r);
  }
  var all = Array.from(groups).sort(function (a, b) { return a.at(1).id - b.at(1).id; });
  var parts = all.map(function (e) {
    var head = e.at(0), rows = e.at(1).rows;
    if (all.length > 4) return head + " " + rows.map(function (r) { return r.left; }).join(", ");
    var lines = rows.map(function (r) {
      return all.length > 2
        ? (r.clock ? r.clock + " " : "") + r.to + " " + r.left
        : (r.clock ? r.clock + " · " : "") + r.left + (/분$/.test(r.left) ? " 남음" : "") + " (" + r.to + ")";
    });
    return head + "\n" + lines.join(all.length > 2 ? " · " : "\n");
  });
  out = st === "none" ? "근처에 역이 없어요" : "📍 " + decodeURIComponent(st).replace(/\(.*/, "").replace(/역$/, "") + "역\n" +
    (parts.length ? parts.join("\n") : "실시간 정보가 없어요");
} catch (e) {
  out = "조회 실패: " + e.message;
}
```

## 9. 테스트

역 찾기:

| 위도, 경도 | 기대 결과 |
|---|---|
| 37.5482, 127.0160 | 금호 |
| 37.5546, 126.9706 | 서울 |
| 37.5385, 127.1235 | 천호 (apiName은 천호(풍납토성)) |
| 37.5257, 126.8863 | 양평 (영등포구) |
| 35.1796, 129.0756 | 근처에 역 없음 (부산) |

도착 정보 (실제 응답에서 필요한 필드만 남긴 것). 현재 시각 2026-12-30 09:48:00, 결과는 7장의 첫 번째 예시와 같아야 한다.

```json
{"errorMessage":{"status":200,"code":"INFO-000"},"realtimeArrivalList":[
{"subwayId":"1003","updnLine":"상행","trainLineNm":"대화행 - 약수방면","barvlDt":"90","bstatnNm":"대화","arvlMsg2":"전역 도착","arvlCd":"5","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"},
{"subwayId":"1003","updnLine":"상행","trainLineNm":"대화행 - 약수방면","barvlDt":"390","bstatnNm":"대화","arvlMsg2":"6분 30초 후 (신사)","arvlCd":"99","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"},
{"subwayId":"1003","updnLine":"하행","trainLineNm":"오금행 - 옥수방면","barvlDt":"90","bstatnNm":"오금","arvlMsg2":"전역 도착","arvlCd":"5","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"},
{"subwayId":"1003","updnLine":"하행","trainLineNm":"오금행 - 옥수방면","barvlDt":"300","bstatnNm":"오금","arvlMsg2":"5분 후 (충무로)","arvlCd":"99","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"}
]}
```

추가로 확인할 경우: `realtimeArrivalList`가 없는 응답, 빈 응답, arvlCd 1이면서 7분 지난 항목(버려져야 함), arvlCd 1이면서 40초 지난 항목("지금 도착").

## 10. 진행 순서

1. 역 찾기와 문구 만들기를 순수 Kotlin으로 만들고 9장 테스트 통과.
2. API 호출과 알림을 붙여 앱 화면의 "지금 확인"으로 동작 확인.
3. 홈 화면 위젯, 빠른 설정 타일 추가.
4. 연결된 폰에 설치하고, 앱을 종료한 상태에서 위젯과 타일 확인.
