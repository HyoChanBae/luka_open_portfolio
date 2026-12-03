# Luka Stock dbt Portfolio

Luka Stock의 종목별 일봉 데이터를 Snowflake에서 정제하고, 수익률과 이동평균, 변동성을 분석할 수 있는 일별 팩트 테이블로 모델링합니다.

## 데이터 흐름

```mermaid
flowchart LR
    raw["STOCK_PRICES_DAILY"] --> staging["stg_stock_prices_daily"]
    staging --> returns["int_stock_daily_returns"]
    returns --> performance["fct_stock_daily_performance"]
```

| 모델 | 결과 | 주요 로직 |
| --- | --- | --- |
| `stg_stock_prices_daily` | 뷰 | 티커를 대문자로 정규화하고 일봉의 날짜, 가격, 거래량 타입을 통일합니다. |
| `int_stock_daily_returns` | 뷰 | 종목별로 1·5·20거래일 전 종가를 기준으로 수익률을 계산합니다. |
| `fct_stock_daily_performance` | 테이블 | 일봉과 수익률에 20거래일 종가 이동평균 및 일별 수익률의 표본 표준편차를 추가합니다. |

원천 테이블 `STOCK_PRICES_DAILY`에는 `ticker`, `trade_date`, `open_price`, `high_price`, `low_price`, `close_price`, `volume`이 필요합니다. 모델의 행 기준은 정규화한 티커와 거래일의 조합이며, 원천은 각 종목을 티커로 고유하게 식별해야 합니다. 스테이징에서 비어 있는 티커와 날짜, 0 이하의 가격, 음수 또는 누락된 거래량을 제외합니다.

수익률은 소수로 저장합니다. 예를 들어 `0.02`는 2%입니다. 계산 기간은 각 종목에 관측된 거래일을 기준으로 합니다. 이동평균에는 종가 20개가, 비연율화 변동성에는 일별 수익률 20개에 해당하는 종가 21개가 필요합니다. 관측치가 부족한 기간의 지표는 `NULL`입니다.

## Snowflake 연결과 실행

상위 프로젝트의 dbt Core 및 Snowflake 어댑터 1.7 환경을 사용합니다. [Airflow Cosmos DAG](../../../airflow/dags/dag_with_dbt.py)와 동일한 `portfolio` 프로필과 `dw` 타깃을 사용합니다.

저장소 외부의 `profiles.yml`에 연결을 설정합니다. 다음은 키 페어 인증을 사용하는 예시입니다.

```yaml
portfolio:
  target: dw
  outputs:
    dw:
      type: snowflake
      account: "{{ env_var('LUKA_SNOWFLAKE_ACCOUNT') }}"
      user: "{{ env_var('LUKA_SNOWFLAKE_USER') }}"
      role: "{{ env_var('LUKA_SNOWFLAKE_ROLE') }}"
      warehouse: "{{ env_var('LUKA_SNOWFLAKE_WAREHOUSE') }}"
      database: "{{ env_var('LUKA_SNOWFLAKE_DATABASE') }}"
      schema: "{{ env_var('LUKA_SNOWFLAKE_SCHEMA') }}"
      private_key_path: "{{ env_var('LUKA_SNOWFLAKE_PRIVATE_KEY_PATH') }}"
      private_key_passphrase: "{{ env_var('DBT_ENV_SECRET_LUKA_SNOWFLAKE_KEY_PASSPHRASE', '') }}"
      threads: 4
```

결과 모델은 프로필의 `database`와 `schema`에 생성됩니다. 원천 일봉이 다른 곳에 있다면 `LUKA_STOCK_SOURCE_DATABASE`와 `LUKA_STOCK_SOURCE_SCHEMA`로 원천 위치를 지정합니다. Snowflake 실행 역할에는 원천 조회 권한과 대상 스키마에 뷰 및 테이블을 생성할 권한이 필요합니다.

이 README가 있는 디렉터리에서 실행합니다.

```sh
dbt parse --target dw
dbt build --target dw --select +fct_stock_daily_performance
```

`dbt build`는 모델과 함께 티커 및 거래일의 필수값, 티커·거래일 조합의 중복, OHLC 가격의 상하 관계를 검사합니다.
