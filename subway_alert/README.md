# 근처 지하철

버튼을 한 번 누르면 가장 가까운 수도권 지하철역의 실시간 도착 정보를 알림으로 보여주는 개인용 Android 앱. 자세한 규칙은 [SPEC.md](SPEC.md).

## 설치

준비물: JDK 17 이상, Android SDK(Android Studio를 설치하면 함께 들어온다), USB 디버깅을 켠 폰(Android 12 이상).

1. 이 폴더(`subway_alert`)를 Android Studio로 연다. SDK 위치가 적힌 `local.properties`가 자동으로 생긴다.
2. `local.properties`에 서울시 API 키를 한 줄 추가한다. 이 파일은 `.gitignore`에 있어 커밋되지 않는다.

   ```
   SEOUL_API_KEY=여기에_키
   ```
3. 폰을 연결하고 설치한다.

   ```
   ./gradlew :app:installDebug
   ```
4. 앱을 한 번 열어 위치(**정확한 위치**, "앱 사용 중에만 허용")와 알림을 허용한다.
5. 홈 화면을 길게 눌러 위젯 "근처 지하철"을, 빠른 설정 편집에서 타일 "근처 지하철"을 추가한다.

키를 바꾸면 다시 설치해야 한다. 키는 APK 안에 들어가므로 APK를 다른 사람에게 주지 않는다.

## 테스트

```
./gradlew :core:test
```

## 구조

- `core`: 역 찾기, 응답 해석, 알림 문구. Android에 의존하지 않는 순수 Kotlin이고 현재 시각을 인자로 받는다.
- `app`: 위치, API 호출, 알림, 화면, 위젯, 타일. 위젯과 타일은 투명한 `CheckActivity`를 띄우고, 확인이 끝나면 스스로 닫힌다.

## 알아둘 점

- 최근 앱에서 밀어서 닫은 상태에서는 위젯과 타일이 동작한다. 설정에서 **강제 중지**하면 Android 15부터는 시스템이 위젯을 꺼 두며, 앱을 한 번 열면 다시 켜진다.
- 5초 안에 다시 누르면 API를 부르지 않고 방금 결과를 다시 보여준다.

역 좌표: © OpenStreetMap contributors ([ODbL](https://opendatacommons.org/licenses/odbl/))
