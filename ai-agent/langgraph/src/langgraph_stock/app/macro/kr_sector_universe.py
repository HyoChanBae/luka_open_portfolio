"""Shortlist representative Korean stocks by macro sector score for Jev Choice."""

from __future__ import annotations

import logging

from app.macro.sector_map import SECTOR_NAMES
from app.repositories.report_repository import fetch_stock_master_listings


logger = logging.getLogger(__name__)

# Representative Korean stocks by sector. Replace each name with the official name from STOCK_MASTER using its six-digit code.
KR_SECTOR_STOCKS: dict[str, list[tuple[str, str]]] = {
    "XLK": [
        ("005930", "삼성전자"),
        ("000660", "SK하이닉스"),
        ("009150", "삼성전기"),
        ("066570", "LG전자"),
    ],
    "XLC": [
        ("035420", "NAVER"),
        ("035720", "카카오"),
        ("259960", "크래프톤"),
    ],
    "XLY": [
        ("005380", "현대차"),
        ("000270", "기아"),
        ("012330", "현대모비스"),
        ("008770", "호텔신라"),
    ],
    "XLF": [
        ("105560", "KB금융"),
        ("055550", "신한지주"),
        ("086790", "하나금융지주"),
        ("032830", "삼성생명"),
    ],
    "XLI": [
        ("034020", "두산에너빌리티"),
        ("009540", "HD한국조선해양"),
        ("012450", "한화에어로스페이스"),
        ("010140", "삼성중공업"),
    ],
    "XLE": [
        ("010950", "S-Oil"),
        ("096770", "SK이노베이션"),
        ("267250", "HD현대"),
    ],
    "XLB": [
        ("005490", "POSCO홀딩스"),
        ("010130", "고려아연"),
        ("051910", "LG화학"),
    ],
    "XLP": [
        ("097950", "CJ제일제당"),
        ("271560", "오리온"),
        ("033780", "KT&G"),
        ("004370", "농심"),
    ],
    "XLV": [
        ("207940", "삼성바이오로직스"),
        ("068270", "셀트리온"),
        ("000100", "유한양행"),
    ],
    "XLU": [
        ("015760", "한국전력"),
        ("036460", "한국가스공사"),
    ],
    "XLRE": [
        ("395400", "SK리츠"),
        ("365550", "ESR켄달스퀘어리츠"),
    ],
    "AIHW": [
        ("005930", "삼성전자"),
        ("000660", "SK하이닉스"),
        ("042700", "한미반도체"),
        ("058470", "리노공업"),
    ],
    "DCPW": [
        ("010120", "LS ELECTRIC"),
        ("298040", "효성중공업"),
        ("267260", "HD현대일렉트릭"),
    ],
    "CYBR": [
        ("053800", "안랩"),
        ("136540", "윈스"),
    ],
    "QCMP": [
        ("456010", "아이씨티케이"),
        ("046970", "우리로"),
        ("056360", "코위버"),
        ("356680", "엑스게이트"),
    ],
    "TELC": [
        ("017670", "SK텔레콤"),
        ("030200", "KT"),
        ("032640", "LG유플러스"),
    ],
    "AUTO": [
        ("005380", "현대차"),
        ("000270", "기아"),
        ("012330", "현대모비스"),
        ("204320", "만도"),
    ],
    "ECOM": [
        ("035420", "NAVER"),
        ("035720", "카카오"),
        ("139480", "이마트"),
    ],
    "BANK": [
        ("105560", "KB금융"),
        ("055550", "신한지주"),
        ("086790", "하나금융지주"),
        ("316140", "우리금융지주"),
    ],
    "PAY": [
        ("377300", "카카오페이"),
        ("036800", "나이스정보통신"),
    ],
    "BIOT": [
        ("207940", "삼성바이오로직스"),
        ("068270", "셀트리온"),
        ("196170", "알테오젠"),
    ],
    "DEF": [
        ("012450", "한화에어로스페이스"),
        ("079550", "LIG넥스원"),
        ("047810", "한국항공우주"),
    ],
    "ROBO": [
        ("454910", "두산로보틱스"),
        ("090710", "휴림로봇"),
    ],
    "URAN": [
        ("034020", "두산에너빌리티"),
        ("052690", "한전기술"),
    ],
    "NUKE": [
        ("034020", "두산에너빌리티"),
        ("052690", "한전기술"),
        ("051600", "한전KPS"),
    ],
    "RNEW": [
        ("112610", "씨에스윈드"),
        ("336260", "두산퓨얼셀"),
    ],
    "COPP": [
        ("103590", "일진전기"),
        ("103140", "풍산"),
        ("010130", "고려아연"),
    ],
    "LITH": [
        ("373220", "LG에너지솔루션"),
        ("247540", "에코프로비엠"),
        ("003670", "포스코퓨처엠"),
    ],
    "DCRE": [
        ("395400", "SK리츠"),
    ],
    "INRE": [
        ("365550", "ESR켄달스퀘어리츠"),
    ],
    "AIRL": [
        ("003490", "대한항공"),
        ("020560", "아시아나항공"),
    ],
    "SHIP": [
        ("009540", "HD한국조선해양"),
        ("010140", "삼성중공업"),
        ("042660", "한화오션"),
    ],
}

TOP_SECTOR_LIMIT = 5
STOCKS_PER_SECTOR = 4
MAX_CANDIDATES = 20
MIN_SECTOR_SCORE = 16
ABSTAIN_KEY = "abstain"


def _normalize_code(code: str) -> str:
    symbol = str(code or "").strip().upper()
    if symbol.startswith("A") and symbol[1:].isdigit():
        symbol = symbol[1:]
    if symbol.isdigit():
        return symbol.zfill(6)
    return symbol


def _master_by_code() -> dict[str, str]:
    listings = fetch_stock_master_listings()
    by_code: dict[str, str] = {}
    for row in listings:
        code = _normalize_code(row["short_code"])
        if len(code) == 6 and code.isdigit():
            by_code[code] = row["stock_name"]
    return by_code


def build_kr_candidates(sector_scores: list[dict] | None) -> list[dict]:
    """Return up to MAX_CANDIDATES stocks from the top sectors, deduplicated by ticker code."""
    ranked = list(sector_scores or [])
    ranked.sort(key=lambda item: item.get("macro_score") or 0, reverse=True)

    strong = [
        item for item in ranked
        if item.get("sector_key") in KR_SECTOR_STOCKS
        and (item.get("macro_score") or 0) >= MIN_SECTOR_SCORE
    ]
    if len(strong) < 3:
        strong = [item for item in ranked if item.get("sector_key") in KR_SECTOR_STOCKS]

    picked_sectors = strong[:TOP_SECTOR_LIMIT]
    if not picked_sectors:
        logger.warning("[KrUniverse] 매핑된 섹터 점수가 없어 부모 섹터 기본 후보를 씁니다")
        picked_sectors = [
            {"sector_key": key, "sector": SECTOR_NAMES.get(key, key), "macro_score": None}
            for key in ("XLK", "XLY", "XLF", "XLI", "XLV")
        ]

    master = _master_by_code()
    candidates: list[dict] = []
    seen: set[str] = set()

    for sector in picked_sectors:
        sector_key = sector["sector_key"]
        sector_name = sector.get("sector") or SECTOR_NAMES.get(sector_key) or sector_key
        macro_score = sector.get("macro_score")
        for code, fallback_name in KR_SECTOR_STOCKS.get(sector_key, [])[:STOCKS_PER_SECTOR]:
            symbol = _normalize_code(code)
            if symbol in seen:
                continue
            official = master.get(symbol)
            if not official:
                logger.info("[KrUniverse] STOCK_MASTER에 없음 code=%s name=%s", symbol, fallback_name)
                continue
            seen.add(symbol)
            candidates.append({
                "key": symbol,
                "code": symbol,
                "name": official,
                "sector_key": sector_key,
                "sector": sector_name,
                "macro_score": macro_score,
            })
            if len(candidates) >= MAX_CANDIDATES:
                logger.info(
                    "[KrUniverse] 후보 %s개 섹터=%s",
                    len(candidates),
                    [item["sector_key"] for item in picked_sectors],
                )
                return candidates

    logger.info(
        "[KrUniverse] 후보 %s개 섹터=%s",
        len(candidates),
        [item["sector_key"] for item in picked_sectors],
    )
    return candidates
