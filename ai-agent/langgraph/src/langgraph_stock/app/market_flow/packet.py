"""Collect prices, news, and the prior assessment for the market flow report without drafting it."""

import html
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus
from xml.etree import ElementTree

import requests

from app.macro.market_client import fetch_close_series
from app.repositories.report_repository import fetch_latest_report_by_symbols


logger = logging.getLogger(__name__)

# Apply the same rule as market_client. Convert yfinance yields reported at 10 times the percentage scale.
def _yield_percent(value: float) -> float:
    return value / 10.0 if value > 20.0 else value


PRICE_SPECS = (
    ("S&P 500", "^GSPC", False),
    ("Nasdaq Composite", "^IXIC", False),
    ("Dow Jones", "^DJI", False),
    ("미국 10년물", "^TNX", True),
    ("미국 5년물", "^FVX", True),
    ("미국 3개월물", "^IRX", True),
    ("달러인덱스", "DX-Y.NYB", False),
    ("WTI", "CL=F", False),
    ("Brent", "BZ=F", False),
    ("금", "GC=F", False),
    ("구리", "HG=F", False),
    ("VIX", "^VIX", False),
)

NEWS_QUERIES = (
    ("전체 시장 흐름", "S&P 500 OR Nasdaq OR Dow stock market", "en-US", "US", "US:en"),
    ("연준과 통화정책", "Federal Reserve interest rate Powell OR Daly OR Williams", "en-US", "US", "US:en"),
    ("미국 국채", "US Treasury 10-year yield", "en-US", "US", "US:en"),
    ("환율", "US dollar euro France bond spread", "en-US", "US", "US:en"),
    ("주요 국가 및 인사", "France OR Spain election ECB fiscal", "en-US", "US", "US:en"),
    ("글로벌 매크로", "US economy inflation AI spending", "en-US", "US", "US:en"),
    ("인플레이션과 원자재", "Brent crude oil diesel Middle East export", "en-US", "US", "US:en"),
    ("고용과 소비", "US payrolls retail sales consumer confidence", "en-US", "US", "US:en"),
    ("금융시장 영향", "KOSPI OR 원달러 OR 반도체 외국인", "ko", "KR", "KR:ko"),
)

LOOKBACK_1M = 21
NEWS_PER_QUERY = 3
NEWS_TIMEOUT_SEC = 8
PREVIOUS_EXCERPT_LIMIT = 3500
_TAG_RE = re.compile(r"<[^>]+>")


def build_price_row(name: str, ticker: str, closes, is_yield: bool) -> dict | None:
    if closes is None or len(closes) == 0:
        return None

    def at(offset: int) -> float | None:
        if len(closes) <= offset:
            return None
        value = float(closes.iloc[-1 - offset])
        return _yield_percent(value) if is_yield else value

    latest = at(0)
    if latest is None:
        return None

    previous = at(1)
    month_ago = at(LOOKBACK_1M)
    daily_diff = None if previous is None else latest - previous
    month_diff = None if month_ago is None else latest - month_ago
    daily_pct = None
    month_pct = None
    if not is_yield and previous:
        daily_pct = latest / previous - 1.0
    if not is_yield and month_ago:
        month_pct = latest / month_ago - 1.0

    as_of = closes.index[-1]
    as_of_text = as_of.date().isoformat() if hasattr(as_of, "date") else str(as_of)

    return {
        "name": name,
        "ticker": ticker,
        "value": round(latest, 4),
        "daily_diff": None if daily_diff is None else round(daily_diff, 4),
        "daily_pct": None if daily_pct is None else round(daily_pct, 6),
        "month_diff": None if month_diff is None else round(month_diff, 4),
        "month_pct": None if month_pct is None else round(month_pct, 6),
        "as_of": as_of_text,
        "unit": "percent" if is_yield else "price",
        "source": f"yfinance {ticker}",
    }


def render_price_line(row: dict) -> str:
    if row["unit"] == "percent":
        value = f"{row['value']:.2f}%"
        daily = _signed_pp(row.get("daily_diff"))
        month = _signed_pp(row.get("month_diff"))
    else:
        value = f"{row['value']:.2f}"
        daily = _signed_pct(row.get("daily_pct"))
        month = _signed_pct(row.get("month_pct"))
    return (
        f"- {row['name']}: {value}, 전일대비 {daily}, 1개월 {month}, "
        f"기준일 {row['as_of']}, 출처 {row['source']}"
    )


def collect_price_rows() -> list[dict]:
    rows = []
    for name, ticker, is_yield in PRICE_SPECS:
        row = build_price_row(name, ticker, fetch_close_series(ticker), is_yield)
        if row:
            rows.append(row)
        else:
            logger.warning("[MarketFlow] 가격 없음 ticker=%s", ticker)
    logger.info("[MarketFlow] 가격 %s/%s", len(rows), len(PRICE_SPECS))
    return rows


def parse_news_rss(xml_text: str, section: str) -> list[dict]:
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError:
        logger.warning("[MarketFlow] RSS 파싱 실패 section=%s", section)
        return []

    items = []
    for node in root.findall(".//item"):
        title = _clean_text(node.findtext("title"))
        if not title:
            continue
        source = _clean_text(node.findtext("source"))
        if not source and " - " in title:
            headline, source = title.rsplit(" - ", 1)
            title = headline.strip()
            source = source.strip()
        items.append({
            "section": section,
            "title": title,
            "source": source or "출처 미상",
            "published": _clean_text(node.findtext("pubDate")),
            "summary": _clean_text(node.findtext("description"))[:300],
            "link": _clean_text(node.findtext("link")),
        })
    return items


def collect_news_items() -> list[dict]:
    items: list[dict] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_fetch_news_query, spec) for spec in NEWS_QUERIES]
        for future in as_completed(futures):
            try:
                items.extend(future.result())
            except Exception:
                logger.warning("[MarketFlow] 뉴스 조회 실패", exc_info=True)

    unique = []
    seen = set()
    for item in items:
        key = item["title"].casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    logger.info("[MarketFlow] 뉴스 %s건", len(unique))
    return unique


def excerpt_report(report: dict | None, limit: int = PREVIOUS_EXCERPT_LIMIT) -> str:
    if not report or not report.get("report"):
        return "없음"
    text = str(report["report"]).strip()
    header = f"id={report.get('id')} created_at={report.get('created_at')}\n"
    if len(text) <= limit:
        return header + text
    head = text[:800]
    tail = text[-(limit - 800):]
    return f"{header}{head}\n...\n{tail}"


def summarize_macro_report(report: dict | None) -> str:
    if not report:
        return "없음"
    raw = report.get("market_context") or ""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        text = str(report.get("report") or "").strip()
        return text[:1500] or "없음"

    regime = data.get("regime") or {}
    lines = [
        f"레짐: {regime.get('name') or '없음'} / {regime.get('summary') or ''}".rstrip(),
        f"매크로 리포트 id={report.get('id')} created_at={report.get('created_at')}",
    ]
    signals = data.get("signals") or {}
    if isinstance(signals, dict):
        for axis in signals.values():
            if not isinstance(axis, dict) or not axis.get("available"):
                continue
            lines.append(
                f"- {axis.get('label')}: {axis.get('level')} / "
                f"{axis.get('direction')} / 1개월 {axis.get('chg_1m')}"
            )
    return "\n".join(lines)


def render_packet(packet: dict) -> str:
    prices = packet.get("prices") or []
    news = packet.get("news") or []
    price_text = "\n".join(render_price_line(row) for row in prices) or "없음"
    news_text = "\n".join(_render_news(item) for item in news) or "없음"
    note = (packet.get("note") or "").strip() or "없음"
    return "\n\n".join([
        "[직접 입력한 참고]",
        note,
        "[가격 — yfinance 종가. 이 숫자만 가격 근거로 사용할 것]",
        price_text,
        "[뉴스 — 제목과 요약. 여기 없는 인명·수치는 쓰지 말 것]",
        news_text,
        "[직전 MARKET 리포트 발췌 — 판단·우선순위·경계선 비교용]",
        packet.get("previous_excerpt") or "없음",
        "[최근 MACRO 정량 스냅샷 — 오늘 시세와 시각이 다를 수 있음]",
        packet.get("macro_snapshot") or "없음",
    ])


def collect_market_flow_packet(note: str = "") -> dict:
    previous = _safe_report("MARKET")
    macro = _safe_report("MACRO")
    return {
        "note": note or "",
        "prices": collect_price_rows(),
        "news": collect_news_items(),
        "previous_report_id": None if not previous else previous.get("id"),
        "previous_excerpt": excerpt_report(previous),
        "macro_snapshot": summarize_macro_report(macro),
    }


def _safe_report(symbols: str) -> dict | None:
    try:
        return fetch_latest_report_by_symbols(symbols)
    except Exception:
        logger.warning("[MarketFlow] %s 리포트 조회 실패", symbols, exc_info=True)
        return None


def _fetch_news_query(spec: tuple[str, str, str, str, str]) -> list[dict]:
    section, query, hl, gl, ceid = spec
    url = (
        "https://news.google.com/rss/search"
        f"?q={quote_plus(query)}&hl={hl}&gl={gl}&ceid={ceid}"
    )
    response = requests.get(
        url,
        timeout=NEWS_TIMEOUT_SEC,
        headers={"User-Agent": "langgraph-stock/market-flow"},
    )
    response.raise_for_status()
    return parse_news_rss(response.text, section)[:NEWS_PER_QUERY]


def _render_news(item: dict) -> str:
    summary = item.get("summary") or ""
    summary_text = f" / {summary}" if summary else ""
    return (
        f"- [{item.get('section')}] {item.get('title')}{summary_text} "
        f"(출처 {item.get('source')}, {item.get('published')})"
    )


def _clean_text(value: str | None) -> str:
    text = html.unescape(_TAG_RE.sub(" ", value or ""))
    return " ".join(text.split())


def _signed_pct(value: float | None) -> str:
    if value is None:
        return "없음"
    return f"{value * 100:+.2f}%"


def _signed_pp(value: float | None) -> str:
    if value is None:
        return "없음"
    return f"{value:+.2f}%p"
