# LangGraph Stock

## 실행 설정

연동에 필요한 접속 정보와 API 키는 환경 변수 또는 프로젝트 루트의 로컬 `.env`에
설정합니다. KIS 인증 정보는 로컬 `~/KIS/config/kis_devlp.yaml`에서 읽습니다.
Snowflake에서 `src/langgraph_stock/app/db/ddl.sql`을 실행할 때는 앱의
`SNOWFLAKE_DATABASE`, `SNOWFLAKE_SCHEMA`와 같은 데이터베이스와 스키마를 선택합니다.

거래를 기록하는 매수 그래프에는 해당 전략의 `TRADING_BUY1_BOT_ID`부터
`TRADING_BUY5_BOT_ID` 중 필요한 값을 양의 정수로 설정합니다. Jev 호스팅 키를
사용하는 경우 `JEV_API_URL`에 발급받은 서비스의 요청 주소를 설정합니다.

## 매수 신호 서비스

`buy_signal_service.py`는 yfinance에서 시장·종목·기업 데이터를 수집하고,
시장, 종목, 기업, 계좌 점수를 순서대로 계산하고 위험 제한을 적용한 뒤
결과를 Snowflake의 `BUY_SIGNAL_SNAPSHOTS` 테이블에
스냅샷으로 저장합니다. 테이블이 없으면 첫 저장 시 자동으로 생성합니다.

PowerShell 실행 예시:

```powershell
$env:PYTHONPATH = "src\langgraph_stock"
.\.venv\Scripts\python.exe -m app.services.buy_signal_service `
  --symbol NVDA
```

Git Bash에서는 다음처럼 실행합니다.

```bash
export PYTHONPATH=src/langgraph_stock
uv run python -m app.services.buy_signal_service --symbol NVDA
```

`--symbol`만 지정하면 개인 계좌 데이터는 알 수 없으므로 계좌 점수는 중립값
10점을 적용하고 계좌 위험 제한은 실행하지 않습니다. 실제 계좌 정보까지
반영하려면 세 값을 함께 지정합니다.

```bash
uv run python -m app.services.buy_signal_service --symbol NVDA \
  --current-weight 5 \
  --target-weight 10 \
  --cash-ratio 25 \
  --max-weight 15 \
  --portfolio-drawdown -6.5
```

DB 테이블만 먼저 생성하려면 `--init-db`, DB에 저장하지 않고 계산만 확인하려면
`--no-save`를 사용합니다.

```powershell
.\.venv\Scripts\python.exe -m app.services.buy_signal_service --init-db
.\.venv\Scripts\python.exe -m app.services.buy_signal_service `
  --symbol NVDA --no-save
```

Python 코드에서는 다음처럼 호출할 수 있습니다.

```python
from app.services.buy_signal_service import execute_buy_signal_logic

result = execute_buy_signal_logic(payload)
```

과거 데이터 재현이나 별도 데이터 공급이 필요하면 기존 `--input` 옵션과
[buy_signal_input.example.json](buy_signal_input.example.json)을 사용할 수 있습니다.

## Supabase 구매 데이터 동기화

일반 및 시나리오 구매 LangGraph가 `STOCK_PICKS`, `STOCK_ORDERS`, `BOT_TRADE`
계열 데이터를 Snowflake에 저장하면 동일한 ID와 값을 Supabase 기존 테이블에도
INSERT합니다. 체결가 갱신은 `BOT_TRADE`, `BOT_TRADE_SENARIO`에도 UPDATE됩니다.

`SUPABASE_URL`, `SUPABASE_SCHEMA`와 `SUPABASE_SECRET_KEY`,
`SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_ANON_KEY` 중 하나가 필요합니다.
서버 키가 있으면 anon 키보다 우선 사용합니다. 동기화에 사용하는 키에는 대상
테이블의 쓰기 권한이 필요합니다. Supabase 저장 실패는 오류로 처리됩니다.
