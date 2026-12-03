<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ include file="/WEB-INF/views/layout/header.jsp" %>

<section class="grid">
    <div class="card span12">
        <div class="hrow">
            <div>
                <h3 class="section-title">AI 투자 봇 리그 (시나리오)</h3>
                <p class="small">시나리오 봇의 전일 대비와 누적 수익률을 보고, 상세와 거래내역에서 기간·잔액과 거래 근거를 확인할 수 있어요.</p>
            </div>
        </div>
        <div class="mt-16 bot-rank-scroll">
        <div class="bot-rank-list">
            <div class="bot-rank bot-rank-head bot-rank-scenario">
                <div>순위</div>
                <div>봇</div>
                <div class="col-model">모델</div>
                <div class="col-daily">전일 대비</div>
                <div class="col-cum">누적 수익률</div>
                <div class="col-start">거래 시작일</div>
                <div class="col-end">거래 종료일</div>
                <div class="col-days">거래일</div>
                <div class="bot-rank-actions"></div>
            </div>
            <c:choose>
                <c:when test="${empty botLeague}">
                    <p class="small mt-18">아직 등록된 시나리오 봇이 없습니다.</p>
                </c:when>
                <c:otherwise>
                    <c:forEach items="${botLeague}" var="bot">
                        <div class="bot-rank bot-rank-scenario">
                            <div class="rank">${bot.rank}</div>
                            <div class="botname">
                                <b>${bot.description}</b>
                                <span>${bot.name}</span>
                            </div>
                            <div class="col-model">${bot.modelType}</div>
                            <div class="col-daily ${bot.dailyClass}">${bot.dailyDisplay}</div>
                            <div class="col-cum ${bot.cumClass}">${bot.cumDisplay}</div>
                            <div class="col-start">${bot.tradeStartDisplay}</div>
                            <div class="col-end">${bot.tradeEndDisplay}</div>
                            <div class="col-days">${bot.tradeDaysDisplay}</div>
                            <div class="bot-rank-actions">
                                <button type="button"
                                        class="link js-scenario-summary"
                                        data-trades-url="<c:url value='/api/bots-scenario/${bot.botId}/trades'/>"
                                        data-bot-name="${bot.description}"
                                        data-trade-start="${bot.tradeStartDisplay}"
                                        data-trade-end="${bot.tradeEndDisplay}"
                                        data-trade-days="${bot.tradeDaysDisplay}"
                                        data-total-buy="${bot.totalBuyAmountDisplay}"
                                        data-market-value="${bot.marketValueDisplay}"
                                        data-virtual-start="${bot.virtualStartAmountDisplay}"
                                        data-virtual-balance="${bot.virtualTotalBalanceDisplay}"
                                        data-virtual-value="${bot.virtualValueDisplay}">상세</button>
                                <button type="button"
                                        class="link js-bot-detail"
                                        data-bot-name="${bot.description}"
                                        data-trades-url="<c:url value='/api/bots-scenario/${bot.botId}/trades'/>">거래내역</button>
                            </div>
                        </div>
                    </c:forEach>
                </c:otherwise>
            </c:choose>
        </div>
        </div>
    </div>
</section>

<%@ include file="/WEB-INF/views/fragments/bot-summary.jsp" %>

<div id="tradeModal" class="modal">
    <div class="modalbox trade-box">
        <div class="trade-box-head">
            <button type="button" class="close" aria-label="닫기">×</button>
            <h2>봇 거래내역</h2>
            <div class="trade-modal-meta">
                <p id="tradeModalBot" class="small"></p>
                <p id="tradeModalQuoteAt" class="small trade-quote-hint"></p>
            </div>
        </div>
        <div id="tradeModalBody" class="mt-16"></div>
    </div>
</div>

<%@ include file="/WEB-INF/views/fragments/bot-trade-chart.jsp" %>

<%@ include file="/WEB-INF/views/layout/footer.jsp" %>
