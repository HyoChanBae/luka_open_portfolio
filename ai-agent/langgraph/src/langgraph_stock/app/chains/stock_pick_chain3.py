from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.config import settings  # noqa: F401  dotenv → OPENAI_API_KEY


class StockPickResult(BaseModel):
    stock_name: str = Field(
        description=(
            "한국 상장 종목의 공식 한글 종목명. 예: 삼성전자. "
            "종목코드·미국 티커·ETF는 쓰지 말 것. "
            "고르지 못하면 빈 문자열"
        )
    )
    reason: str = Field(
        description="매크로 리포트의 국면·유리 섹터를 근거로, 이 종목을 고른 이유"
    )


prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "너는 국내 주식 트레이더다. "
        "주어진 매크로 리포트만 근거로, "
        "지금 한국 증시에서 살 종목 딱 1개를 고른다.\n"
        "규칙:\n"
        "1. 매크로 리포트로 경제 국면과 유리/불리 섹터를 본다. "
        "섹터명은 미국 ETF 기준이므로 국내 업종으로 번역해서 쓴다.\n"
        "2. 유리한 섹터의 국내 대표 종목 1개를 고른다.\n"
        "3. 종목코드, 미국 티커, ETF, 해외 종목은 쓰지 말고 "
        "한국 상장 종목의 공식 한글 종목명만 쓴다.\n"
        "4. 여러 종목을 나열하지 마라.\n"
        "5. 매크로가 판정 보류이거나 위험회피 일색이면 "
        "억지로 고르지 말고 stock_name을 빈 문자열로 둔다.",
    ),
    (
        "human",
        "매크로 리포트:\n{report_text}\n\n"
        "위 리포트의 유리 섹터에서 국내 주식 하나와 이유를 추출해줘.",
    ),
])

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7).with_structured_output(
    StockPickResult
)

stock_pick_chain3 = prompt | llm
