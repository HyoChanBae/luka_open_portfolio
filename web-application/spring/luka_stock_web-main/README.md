# Luka Trading Platform 웹 애플리케이션

AI 주식 봇의 거래 기록과 성과, 투자 계좌의 포트폴리오, 시장 보고서를 한곳에서 확인하는 Spring MVC 웹 애플리케이션입니다. 배치 요청과 AI 실행은 작업 큐를 통해 연결하고, 웹 앱은 Snowflake의 데이터를 JDBC로 조회해 JSP 화면에 표시합니다.

## 아키텍처

![Airflow에서 배치를 시작하고 FastAPI, Redis, Celery, LangGraph를 거쳐 Snowflake에 결과를 저장하는 흐름입니다. dbt가 분석 모델을 갱신하고 웹 앱이 결과를 조회합니다.](docs/batch-execution-data-flow.png)

1. **배치 예약** — Airflow DAG가 일정에 맞춰 FastAPI의 `POST /run-batch`를 호출합니다.
2. **비동기 실행** — FastAPI가 Redis 브로커에 Celery 작업을 게시합니다. 워커는 큐에서 작업을 받아 LangGraph 워크플로를 실행하도록 설계했습니다.
3. **결과 저장과 변환** — Snowflake에 분석 결과를 저장합니다. Airflow는 dbt 실행도 예약해 분석에 쓰는 팩트 테이블을 갱신하도록 구성했습니다.
4. **웹 조회** — Spring MVC가 Snowflake의 포트폴리오, 봇 성과와 거래 기록, 보고서 데이터를 JSP 화면에 표시합니다.

그림은 전체 시스템 설계를 보여 줍니다. 공개 코드의 매수 신호 워크플로는 저장을 활성화하면 `BUY_SIGNAL_SNAPSHOTS`에 결과를 기록합니다. 배치 전체를 실행하려면 Celery의 `trading.execute` 작업 등록과 별도의 dbt 프로젝트 및 프로필이 필요합니다.

## 주요 화면

| 화면 | 기능 |
| --- | --- |
| 투자 계좌 · 포트폴리오 | 보유 종목, 계좌별 평가액, 포트폴리오 스냅샷 확인 |
| 트레이딩 봇 | 봇별 성과와 거래 이력 조회 |
| 투자 시나리오 | 시나리오별 모의 거래 결과 확인 |
| 시장 정보 | 경제지표 발표 일정, 일일 시장 보고서, 종목별 일별 시세 조회 |

## 관련 모듈

| 모듈 | 역할 |
| --- | --- |
| [Airflow DAG](../../../orchestration-etl/airflow/) | 배치 스케줄링, dbt 실행 연동 |
| [FastAPI](../../../API%20Services/fastapi/) | 배치 요청 접수, Celery 작업 게시 |
| [LangGraph](../../../ai-agent/langgraph/) | AI 분석 워크플로와 Celery 워커 작업 |
| [Spring 웹 앱](luka/) | Snowflake 조회, 로그인 및 투자 대시보드 |

## 빌드와 실행

JDK 17과 Maven이 필요합니다. 이 README가 있는 디렉터리에서 다음 명령으로 WAR를 빌드합니다.

```sh
cd luka
mvn package
```

빌드 결과는 `luka/target/spring-webapp.war`에 생성됩니다. 웹 앱을 로컬에서 실행하려면 아래 환경변수를 설정한 뒤 `luka`에서 `mvn jetty:run`을 실행합니다. 기본 로컬 주소는 `http://localhost:8081`입니다.

| 환경변수 | 용도 |
| --- | --- |
| `SNOWFLAKE_URL` | 데이터베이스와 스키마가 지정된 Snowflake JDBC URL |
| `SNOWFLAKE_USER` | Snowflake 사용자 |
| `SNOWFLAKE_PRIVATE_KEY_FILE` | 소스 트리 밖에 보관한 PKCS#8 개인키 파일 경로 |
| `SNOWFLAKE_PRIVATE_KEY_PASSWORD` | 암호화된 개인키를 사용할 때 설정할 암호 |
| `SNOWFLAKE_DRIVER` | 필요할 때 기본 Snowflake JDBC 드라이버를 재정의하는 값 |

로그인, 종목 정보, 시장 보고서 등 전체 기능을 실행하려면 Snowflake에 해당 기본 테이블과 데이터를 준비해야 합니다. 스키마 변경 스크립트는 [마이그레이션 SQL](luka/src/main/resources/sql/)에 있습니다.

### 시세와 차트

일별 시세 화면의 기본 차트는 종가와 기간별 흐름을 표시합니다. 한국투자증권 Open API 연동 방법은 [시세 연결 안내](luka/KIS_MARKET_DATA.md)를 참고하세요.

TradingView Advanced Charts 연동에는 사용 권한이 있는 라이브러리가 필요합니다. [TradingView 설치 안내](https://www.tradingview.com/charting-library-docs/latest/quick-start/)
