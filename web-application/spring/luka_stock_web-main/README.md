# Luka Trading Platform 웹 애플리케이션

투자 계좌와 포트폴리오, 거래 기록, 투자 시나리오, 시장 보고서를 확인하는 Spring MVC 웹 애플리케이션입니다. JSP로 화면을 렌더링하고 JDBC로 Snowflake에 연결합니다.

## 빌드와 실행

JDK 17과 Maven이 필요합니다. `luka` 디렉터리에서 `mvn package`를 실행하면 WAR가 생성됩니다.

서버를 실행하려면 다음 환경변수를 설정하고 `luka`에서 `mvn jetty:run`을 실행합니다.

| 환경변수 | 설정 |
| --- | --- |
| `SNOWFLAKE_URL` | 데이터베이스와 스키마가 지정된 Snowflake JDBC URL |
| `SNOWFLAKE_USER` | Snowflake 사용자 |
| `SNOWFLAKE_PRIVATE_KEY_FILE` | 소스 트리 밖에 보관한 PKCS#8 개인키 파일 경로 |
| `SNOWFLAKE_PRIVATE_KEY_PASSWORD` | 암호화된 개인키를 사용할 때 필요한 암호 |
| `SNOWFLAKE_DRIVER` | JDBC 드라이버 클래스 선택값 |

마이그레이션 SQL은 `luka/src/main/resources/sql/`에 있습니다. 로그인, 종목 정보, 시장 보고서 등 전체 기능을 실행하려면 해당 기능이 사용하는 기본 테이블과 데이터를 Snowflake에 별도로 준비해야 합니다. 시세 조회 연결 방법은 [한국투자증권 시세 연결](luka/KIS_MARKET_DATA.md)을 참고하세요.

일별 시세 화면은 기본 차트로 종가와 기간별 흐름을 표시합니다. TradingView Advanced Charts 연동에는 사용 권한이 있는 라이브러리가 필요합니다. [TradingView 설치 안내](https://www.tradingview.com/charting-library-docs/latest/quick-start/)
