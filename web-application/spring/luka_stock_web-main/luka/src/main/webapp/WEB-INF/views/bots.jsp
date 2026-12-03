<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ include file="/WEB-INF/views/layout/header.jsp" %>

<section class="grid">
    <div class="card span12 bot-connect-workspace"
         data-list-url="<c:url value='/api/bot-connections'/>"
         data-accounts-url="<c:url value='/api/bot-connections/accounts'/>"
         data-connect-url="<c:url value='/api/bot-connections'/>">
        <div class="hrow bot-connect-title">
            <div>
                <span class="workspace-eyebrow">PERSONAL BOT WORKSPACE</span>
                <h3 class="section-title">내 가상계좌와 AI 봇 연결</h3>
                <p class="small">가상계좌와 봇을 선택하고 투자금을 배정해 연결합니다.</p>
            </div>
            <span class="connection-count"><b id="botConnectionCount">0</b>개 연결됨</span>
        </div>

        <div class="bot-connect-layout mt-16">
            <form id="botConnectionForm" class="bot-connect-form">
                <span class="workspace-eyebrow blue">NEW CONNECTION</span>
                <h4>새 봇 연결</h4>

                <label for="botAccountSelect">계좌</label>
                <select id="botAccountSelect" class="input" name="accountId">
                    <option value="">새 가상계좌 만들기</option>
                </select>
                <div id="newAccountNameWrap">
                    <label for="botAccountName">새 계좌 이름</label>
                    <input id="botAccountName" class="input" maxlength="100" placeholder="예: 단기 투자 계좌"/>
                </div>

                <label for="botSelect">AI 봇</label>
                <select id="botSelect" class="input" name="botId" required>
                    <option value="">봇 선택</option>
                    <c:forEach items="${botLeague}" var="bot">
                        <option value="${bot.botId}"><c:out value="${bot.name}"/></option>
                    </c:forEach>
                </select>

                <label for="botAllocatedAmount">배정 투자금</label>
                <div class="money-input">
                    <input id="botAllocatedAmount" class="input" inputmode="numeric" placeholder="예: 10,000,000" required/>
                    <span>원</span>
                </div>
                <p id="accountBalanceHint" class="form-hint">새 계좌의 초기 현금과 봇 배정금이 함께 설정됩니다.</p>

                <button id="botConnectSubmit" type="submit" class="btn primary block">계좌에 봇 연결</button>
                <p id="botConnectionMessage" class="form-message" role="status" aria-live="polite"></p>
            </form>

            <div class="bot-connections-panel">
                <div class="panel-heading">
                    <div>
                        <h4>연결된 봇</h4>
                        <p class="small">연결한 봇과 배정 투자금을 확인하고 관리할 수 있습니다.</p>
                    </div>
                </div>
                <div id="botConnectionsList" class="connection-list">
                    <p class="connection-empty">연결 정보를 불러오는 중입니다.</p>
                </div>
            </div>
        </div>
    </div>

    <div class="card span12">
        <div class="hrow">
            <div>
                <h3 class="section-title">AI 투자 봇 리그</h3>
                <p class="small">전일 대비와 누적 수익률을 함께 보고, 상세정보에서 거래 근거까지 확인할 수 있어요.</p>
            </div>
            <a class="btn primary" href="<c:url value='/scenario'/>">내 봇 만들기</a>
        </div>
        <div class="mt-16">
            <div class="bot-rank bot-rank-head">
                <div>순위</div>
                <div>봇</div>
                <div>모델</div>
                <div>전일 대비</div>
                <div>누적 수익률</div>
                <div></div>
            </div>
            <c:choose>
                <c:when test="${empty botLeague}">
                    <p class="small mt-18">아직 등록된 봇이 없습니다. API로 봇과 성과를 넣으면 여기에 표시됩니다.</p>
                </c:when>
                <c:otherwise>
                    <c:forEach items="${botLeague}" var="bot">
                        <div class="bot-rank">
                            <div class="rank">${bot.rank}</div>
                            <div class="botname">
                                <b>${bot.name}</b>
                                <span>${bot.description}</span>
                            </div>
                            <div>${bot.modelType}</div>
                            <div class="${bot.dailyClass}">${bot.dailyDisplay}</div>
                            <div class="${bot.cumClass}">${bot.cumDisplay}</div>
                            <div>
                                <button type="button"
                                        class="link js-bot-detail"
                                        data-bot-name="${bot.name}"
                                        data-trades-url="<c:url value='/api/bots/${bot.botId}/trades'/>">상세정보</button>
                            </div>
                        </div>
                    </c:forEach>
                </c:otherwise>
            </c:choose>
        </div>
    </div>

    <div class="card span12 bot-describe">
        <img src="<c:url value='/resources/img/bots/luka_bot_describe_korean.png'/>"
             alt="Luka 봇 설명 (한국어)"/>
        <img src="<c:url value='/resources/img/bots/luka_bot_describe_English.png'/>"
             alt="Luka bot description (English)"/>
    </div>
</section>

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
