import json
import logging

from app.config import settings  # noqa: F401  Load environment variables
from app.chains.report_chain2 import (
    extract_market_facts,
    revise_market_flow,
    write_market_flow,
)
from app.market_flow.packet import collect_market_flow_packet, render_packet
from app.repositories.report_repository import kst_now, save_market_report


logger = logging.getLogger(__name__)

MARKET_FLOW_SYMBOL = "MARKET"


def execute_report_logic(
    market_context: str = "",
    as_of: str | None = None,
):
    created_at = kst_now()
    as_of = as_of or created_at.strftime("%Y-%m-%d %H:%M KST")

    logger.info("[ReportService2] market flow report as_of=%s", as_of)

    packet = collect_market_flow_packet(market_context)
    packet_text = render_packet(packet)
    logger.info(
        "[ReportService2] packet prices=%s news=%s previous=%s",
        len(packet.get("prices") or []),
        len(packet.get("news") or []),
        packet.get("previous_report_id"),
    )

    facts = extract_market_facts(as_of, packet_text)
    facts_json = facts.model_dump_json(ensure_ascii=False, indent=2)
    draft = write_market_flow(as_of, facts_json)
    try:
        revised = (revise_market_flow(as_of, facts_json, draft) or "").strip()
    except Exception:
        logger.warning("[ReportService2] 교정 단계 실패, 초고를 저장합니다", exc_info=True)
        revised = ""
    report_body = revised or draft.strip()
    report_text = f"기준 시각: {as_of}\n\n{report_body}"

    logger.info("[ReportService2] report generated")

    stored_context = json.dumps(
        {
            "note": market_context,
            "previous_report_id": packet.get("previous_report_id"),
            "prices": packet.get("prices") or [],
            "news": packet.get("news") or [],
            "facts": facts.model_dump(),
        },
        ensure_ascii=False,
        default=str,
    )

    report_id = save_market_report(
        symbols=[MARKET_FLOW_SYMBOL],
        report=report_text,
        market_context=stored_context,
        created_at=created_at.replace(tzinfo=None),
    )

    logger.info("[ReportService2] saved to snowflake id=%s", report_id)

    return {
        "id": report_id,
        "symbols": [MARKET_FLOW_SYMBOL],
        "report": report_text,
        "facts": facts.model_dump(),
    }


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    result = execute_report_logic(
        market_context="전체 시장 흐름 리포트 테스트 입력",
    )

    print("\n===== MARKET FLOW REPORT =====\n")
    print(result["report"])
    print("\n===== SNOWFLAKE INSERT =====\n")
    print(result["id"])
