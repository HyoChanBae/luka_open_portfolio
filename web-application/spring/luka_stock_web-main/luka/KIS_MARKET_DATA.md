# 한국투자증권 시세 연결

현재가, USD/KRW 환율, 국내·해외 일별 가격 차트는 한국투자증권 Open API를 사용합니다. 인증·시세 요청은 Java 서버에서 처리합니다. 브라우저에는 앱키, 앱시크리트, 접근토큰을 전달하지 않습니다.

## 설정

기본 설정 파일은 사용자 홈 디렉터리의 ~/KIS/config/kis_devlp.yaml입니다. 설정 파일은 프로젝트 밖에 보관합니다.

다른 경로에서 실행하려면 다음 중 하나를 설정합니다.

- 환경변수 `KIS_CONFIG_DIR`: 설정 파일을 포함한 **디렉터리**
- JVM 시스템 속성 `-Dkis.config.dir=...`: 동일한 디렉터리, 환경변수보다 우선

공식 설정 형식의 `my_app`, `my_sec`를 실전 시세 인증에 사용하며, `prod`는 `https://openapi.koreainvestment.com:9443`이어야 합니다. 시세 조회에는 계좌번호가 필요하지 않습니다. 주문·잔고 조회 API는 사용하지 않습니다.

외부 설정 폴더의 `KISyyyyMMdd_prod` 및 기존 `KISyyyyMMdd` 토큰 파일에서 유효한 토큰을 읽어 재사용합니다. 새 토큰은 프로세스 메모리와 실행 디렉터리 아래 `target/kis-cache/`에 보관합니다. 외부 설정 폴더의 파일은 수정하지 않습니다. 토큰 캐시는 Git에서 제외되는 `target/` 안에 있으며 접근토큰이 포함되므로 공유하지 않아야 합니다.

앱키를 변경했다면 서버를 재시작합니다. 설정은 최초 시세 조회 때 읽으므로 설정 파일이 없는 상태에서도 시세와 무관한 서버 기능은 시작할 수 있습니다.

## 데이터 해석

- 기존 화면의 원화·달러 자산 범위에 맞춰 국내 KRX와 미국 NASDAQ·NYSE·AMEX 시세를 지원합니다. 미국 종목은 거래소와 종목코드를 한국투자증권 시세 API에 맞게 변환합니다. 거래소가 없는 미국 티커는 세 거래소를 순서대로 확인하며, 명시한 거래소는 다른 거래소로 바꾸지 않습니다.
- 현재가 응답의 `asOf`는 사용 중인 현재가 API가 체결시각을 제공하지 않으므로 **서버의 조회시각**입니다. 화면의 조회시각을 실제 체결시각으로 해석하지 않아야 합니다. 해외 시세는 한국투자증권의 시세 제공 권한·시장에 따라 지연될 수 있습니다.
- USD/KRW는 해외주식 현재가 상세 응답의 `t_rate`(원화 환산 적용환율)를 사용합니다. 은행에서 즉시 거래 가능한 환전 매매가격을 의미하지 않습니다.
- 차트의 날짜는 API가 제공하는 해당 시장의 거래일이며 과거 가격은 수정주가입니다. 당일 일봉은 장중에 변할 수 있습니다. 조회 기간이 한 응답의 최대 건수를 넘으면 이전 날짜로 이동하면서 과거 일봉을 이어서 조회합니다. 전체 기간은 KIS가 보유한 데이터 범위이며 상장일부터의 데이터가 항상 제공되는 것은 아닙니다.
- 기본 1년 차트는 표시 여유분을 포함한 약 18개월만 먼저 조회합니다. 더 오래된 시세는 5년 또는 전체 기간을 선택합니다. 전체 기간은 최초 조회에 시간이 걸릴 수 있습니다.
- 현재가·환율 캐시는 60초이며 차트 캐시는 15분입니다. 여러 화면에서 동시에 요청해도 공유 클라이언트가 인증 발급과 호출 간격을 조정합니다.
- API 오류, 잘못된 종목코드, 빈 응답은 오류 또는 데이터 없음으로 처리합니다. 다른 공급자의 가격이나 합성 가격을 대신 반환하지 않습니다.

## 실행 및 검증

JDK 17 이상과 Maven이 필요합니다. `luka` 디렉터리에서 아래 Maven 명령을 실행합니다.

```text
mvn test-compile dependency:build-classpath -Dmdep.outputFile=target/kis-classpath.txt
```

이 프로젝트의 Java 검증 코드는 `main` 메서드를 가진 `*Checks` 클래스입니다. `mvn test`만으로 해당 검증 본문이 실행되는 것은 아닙니다. Windows PowerShell에서:

```powershell
$kisCp = 'target/test-classes;target/classes;' + (Get-Content -Raw target/kis-classpath.txt).Trim()
java -cp $kisCp com.example.service.KisApiClientChecks
java -cp $kisCp com.example.service.StockCurrentPriceChecks
java -cp $kisCp com.example.service.StockPriceHistoryServiceChecks
```

실제 계정의 시세 API를 호출하는 검증은 현재가·차트 검증 클래스에 `--live`를 추가합니다. 네트워크 연결과 유효한 KIS 설정이 필요하며, 조회만 수행합니다.

```powershell
java -cp $kisCp com.example.service.KisLiveMarketDataChecks --live
java -cp $kisCp com.example.service.StockPriceHistoryServiceChecks --live-full
```

첫 번째 검증은 국내·미국 8종목의 현재가와 최신 일봉, 원본 응답, 1년치 OHLCV, 원화 환산 및 캐시를 확인합니다. 공개 시세 응답만 `target/kis-live-*.json`에 저장합니다. 두 번째 검증은 API에서 제공하는 전체 기간의 연속 조회를 확인합니다.

JavaScript 테스트는 저장소 루트에서 `node --test luka/src/test/js/*.test.cjs`를 실행합니다.

### 공식 예제

- [인증 및 토큰 관리](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/kis_auth.py)
- [국내 현재가](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/domestic_stock/inquire_price)
- [국내 기간별 시세](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/domestic_stock/inquire_daily_itemchartprice)
- [해외 현재가 상세](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/overseas_stock/price_detail)
- [해외 기간별 시세](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/overseas_stock/dailyprice)
