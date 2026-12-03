# Luka Trading Platform

AI 주식 분석 배치와 일별 시세 모델링, 투자 대시보드를 연결한 포트폴리오 프로젝트입니다. 투자 계좌와 보유 종목, 봇의 거래 기록과 성과, 시장 보고서를 Spring 웹 애플리케이션에서 확인할 수 있습니다.

## 아키텍처

![Airflow, FastAPI, Redis, Celery, LangGraph, Snowflake, dbt와 웹 애플리케이션을 연결하는 배치 데이터 흐름](web-application/spring/luka_stock_web-main/docs/batch-execution-data-flow.png)

1. Airflow가 배치를 예약하고 FastAPI가 Redis를 통해 작업을 큐에 등록합니다.
2. Celery 워커가 LangGraph 분석 작업을 처리합니다. Snowflake에 분석 결과와 시세 데이터를 저장합니다.
3. dbt가 일봉을 정제하고 종목별 수익률, 이동평균, 변동성을 계산합니다.
4. Spring MVC 웹 앱이 Snowflake에 있는 포트폴리오, 봇 거래, 시장 데이터를 조회해 화면에 표시합니다.

그림은 전체 시스템 설계를 보여 줍니다. 배치 전체를 실행하려면 Snowflake 원천 데이터와 각 모듈의 연결 설정이 필요합니다. 웹 앱 문서에 공개 코드의 실행 범위와 설정을 정리했습니다.

## 구성 요소

| 모듈 | 역할 | 문서 또는 코드 |
| --- | --- | --- |
| FastAPI · Celery | 배치 요청 접수와 큐 등록 | [API 서비스](API%20Services/fastapi/README.md) |
| LangGraph | 매수 신호와 시장 분석 워크플로 | [AI 에이전트](ai-agent/langgraph/README.md) |
| Airflow | 배치 스케줄링과 dbt 실행 연동 | [Airflow DAG](orchestration-etl/airflow/dags/) |
| dbt · Snowflake | 일별 시세 정제와 수익률·변동성 모델링 | [dbt 프로젝트](orchestration-etl/dbt/dbt-portfolio/portfolio/README.md) |
| Spring MVC · JSP | 포트폴리오, 봇 성과, 투자 시나리오 및 시장 정보 조회 | [웹 애플리케이션](web-application/spring/luka_stock_web-main/README.md) |

## 실행 안내

웹 앱은 JDK 17과 Maven으로 WAR를 빌드합니다. 웹 앱 문서에서 Snowflake 연결에 필요한 환경변수와 로컬 실행 방법을 확인할 수 있습니다. dbt 문서에는 일봉 원천의 컬럼과 키, Snowflake 프로필, 모델 빌드 명령이 있습니다.
