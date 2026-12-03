from typing import Literal

from pydantic import BaseModel, Field
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.config import settings  # noqa: F401  dotenv → OPENAI_API_KEY


SECTION_TITLES = [
    "전체 시장 흐름",
    "연준과 통화정책",
    "미국 국채",
    "환율",
    "주요 국가 및 인사",
    "글로벌 매크로",
    "인플레이션과 원자재",
    "고용과 소비",
    "금융시장 영향",
    "주요 이벤트와 리스크",
    "핵심 판단",
]

_SECTION_LIST = "\n".join(f"- {title}" for title in SECTION_TITLES)

# Structure only. Fill in the numbers, names, and events using the day's facts.
_STYLE_SKELETON = """
[날짜] [오전/오후] 글로벌 금융시장 브리핑
오늘 아침 핵심 변화는 [확인된 요인] → [확인된 요인] → [확인된 요인] 이다. [지수명]은 전일 대비 [패킷의 등락]이다. [출처]

전체 시장 흐름
패킷에 있는 지수 등락과 그 배경만 쓴다. 상태가 분명하면 AI·기술주 → 강함 🟢 처럼 표시한다.

미국 국채
레벨, 전일 대비 방향, 주식을 누르거나 풀어 주는 연결을 → 로 적는다.
패킷 또는 직전 판단에 경계선이 있을 때만 그 경계선을 유지한다.

금융시장 영향
영역별로 🟢 🟡 🔴 를 달되, 패킷이 뒷받침할 때만 단다.
한국·아시아는 Nasdaq·장기금리·달러·유가 조합이 패킷에 있을 때 그 조합으로만 판단한다.

주요 이벤트와 리스크
① [오늘 가장 먼저 볼 조건]
직전 리포트와 순서가 달라졌으면 무엇이 올라왔는지 한 줄로 말한다.

핵심 판단
직전 판단이 있으면 단기/중기 스탠스를 상향·유지·하향 중 하나로 바꾸고, 그 근거가 된 변화만 적는다.
좋은 경로와 반대 경로를 각각 한 줄의 → 사슬로 적는다.
"""


class PriceFact(BaseModel):
    name: str
    value: str
    change: str = ""
    as_of: str = ""
    source: str = ""


class NewsFact(BaseModel):
    section: str
    claim: str
    figures: list[str] = Field(default_factory=list)
    people: list[str] = Field(default_factory=list)
    source: str = ""
    published: str = ""
    status: Literal["new", "ongoing", "unchanged"] = "new"


class PreviousJudgment(BaseModel):
    stance: str = ""
    priorities: list[str] = Field(default_factory=list)
    levels: list[str] = Field(default_factory=list)


class MarketFlowFacts(BaseModel):
    price_facts: list[PriceFact] = Field(default_factory=list)
    news_facts: list[NewsFact] = Field(default_factory=list)
    previous_judgment: PreviousJudgment = Field(default_factory=PreviousJudgment)
    deltas: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


fact_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "너는 금융 브리핑의 팩트 편집자다. "
        "입력 패킷에 적힌 내용만 JSON으로 추린다. "
        "패킷에 없는 수치, 인명, 발언, 출처, 시장 컨센서스를 만들지 마라.\n"
        "price_facts에는 가격 절의 종목만 넣고, value·change·as_of·source는 그 줄의 표기를 유지하라.\n"
        "news_facts는 시장을 움직이는 항목만 최대 8개다. "
        "claim은 제목·요약에 있는 사실만 한 문장으로 옮긴다. "
        "figures와 people은 그 뉴스 문장에 실제로 나타난 것만 넣는다.\n"
        "status는 직전 MARKET 리포트와 비교한다. "
        "직전 글에 없던 사건이면 new, 같은 사건이 이어지면 ongoing, "
        "직전 판단과 달라진 점이 없으면 unchanged.\n"
        "previous_judgment는 직전 리포트 발췌에 적힌 단기/중기 판단, 우선순위, "
        "금리·유가 경계선만 옮긴다. 발췌가 '없음'이면 빈 값으로 둔다.\n"
        "deltas는 직전 글 대비 오늘 바뀐 사실만 적는다. 직전 글이 없으면 "
        "'직전 MARKET 리포트 없음' 한 줄만 넣는다.\n"
        "gaps에는 아래 섹션 중 가격도 뉴스도 없는 섹션 이름을 넣는다.\n"
        f"{_SECTION_LIST}",
    ),
    (
        "human",
        "기준 시각: {as_of}\n\n"
        "{packet}",
    ),
])

writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "너는 글로벌 매크로 브리핑 작성자다. "
        "사용자 메시지의 팩트 JSON만 근거로 한국어 브리핑을 쓴다. "
        "JSON에 없는 수치, 인명, 기관 발언, 출처를 쓰지 마라. "
        "데이터가 없는 섹션은 '확인된 변화 없음.' 한 문장만 쓴다. "
        "일반적인 시장 컨센서스로 빈칸을 채우지 마라.\n"
        "직전 판단과 같은 문장을 반복하지 마라. "
        "바뀐 사실은 숫자와 인과를 포함해 쓰고, 유지된 사실은 한 줄로 줄여라. "
        "판단이 바뀌면 어떤 변화 때문에 상향·유지·하향인지 적어라. "
        "직전 판단이 비어 있으면 상향이나 하향이라고 말하지 마라.\n"
        "각 섹션은 재료가 있을 때 수치, 방향, 인과, 출처, 전일 또는 직전 리포트 대비를 포함한다. "
        "인과는 'A → B'로 잇고, 🟢 🟡 🔴 는 JSON이 방향을 뒷받침할 때만 쓴다.\n"
        "제목 한 줄 다음에 리드 문단을 쓰고, 아래 섹션 제목과 순서를 유지하라. "
        "제목을 추가하거나 빼지 마라.\n"
        f"{_SECTION_LIST}\n\n"
        "아래 뼈대는 밀도와 기호만 보여 준다. "
        "뼈대의 자리표시자를 오늘 JSON의 사실로 바꿔라. "
        "뼈대에 없는 과거 수치나 인명을 끌어오지 마라.\n"
        + _STYLE_SKELETON,
    ),
    (
        "human",
        "기준 시각: {as_of} (한국 시각 KST, UTC로 바꾸지 말 것)\n\n"
        "팩트 JSON:\n{facts_json}\n\n"
        "이 JSON만 보고 브리핑을 작성해줘.",
    ),
])

revise_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "너는 금융 브리핑 교정자다. "
        "초고의 제목, 섹션 순서, 인과 화살표, 신호등, 시나리오 밀도는 유지한다. "
        "팩트 JSON에 없는 수치, 인명, 발언, 출처가 초고에 있으면 그 문장만 지운다. "
        "한 섹션이 비면 '확인된 변화 없음.'만 남긴다. "
        "새 사실을 보태지 마라. "
        "직전 리포트와 거의 같은 문장은 바뀐 사실 중심으로 줄여라. "
        "교정본만 출력하라.",
    ),
    (
        "human",
        "기준 시각: {as_of}\n\n"
        "팩트 JSON:\n{facts_json}\n\n"
        "초고:\n{draft}",
    ),
])

fact_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0).with_structured_output(
    MarketFlowFacts
)
writer_llm = ChatOpenAI(model="gpt-4o", temperature=0.4)
revise_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

fact_chain = fact_prompt | fact_llm
writer_chain = writer_prompt | writer_llm | StrOutputParser()
revise_chain = revise_prompt | revise_llm | StrOutputParser()


def extract_market_facts(as_of: str, packet_text: str) -> MarketFlowFacts:
    return fact_chain.invoke({"as_of": as_of, "packet": packet_text})


def write_market_flow(as_of: str, facts_json: str) -> str:
    return writer_chain.invoke({"as_of": as_of, "facts_json": facts_json})


def revise_market_flow(as_of: str, facts_json: str, draft: str) -> str:
    return revise_chain.invoke({
        "as_of": as_of,
        "facts_json": facts_json,
        "draft": draft,
    })
