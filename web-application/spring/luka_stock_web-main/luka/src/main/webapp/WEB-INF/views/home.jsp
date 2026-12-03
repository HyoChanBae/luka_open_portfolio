<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>
<%@ include file="/WEB-INF/views/layout/header.jsp" %>

<section class="grid">
    <div class="card hero span8" id="dashboard-portfolio" data-snapshots-url="<c:url value='/api/stock-accounts/snapshots'/>">
        <div class="hrow">
            <div>
                <div class="portfolio-heading"><span class="eyebrow" id="portfolio-label">실제 평가금액</span><button type="button" class="btn soft" id="portfolio-toggle" aria-pressed="false">가상</button></div>
                <div class="asset" id="portfolio-amount">—</div>
                <div class="small" id="portfolio-saved-at">스냅샷을 불러오는 중…</div>
            </div>
            <span class="chip blue">스냅샷 전체 기간</span>
        </div>
        <div class="portfolio-chart-unit">(단위:만원)</div>
        <div class="hero-chart portfolio-chart" id="portfolio-chart" aria-live="polite"></div>
        <div class="metrics">
            <div class="metric"><label>스냅샷 수</label><strong id="portfolio-count">—</strong></div>
            <div class="metric"><label>첫 스냅샷 대비 평가금액 변화</label><strong id="portfolio-change">—</strong></div>
            <div class="metric"><label>최근 스냅샷 종목 수</label><strong id="portfolio-holdings">—</strong></div>
        </div>
        <p class="small portfolio-note">저장된 스냅샷의 평가금액 추이입니다. 입출금과 보유 수량 변화가 반영되므로 투자 수익률과는 다를 수 있습니다.</p>
    </div>
    <div class="card span4 status-card">
        <div>
            <div class="hrow">
                <h3 class="section-title">지금 투자 상태</h3>
                <span class="chip warn">주의</span>
            </div>
            <div class="risk">
                <div class="risk-icon">⚡</div>
                <div>
                    <strong>CPI 발표 전이에요</strong>
                    <p class="small">고위험 신규 매수를 줄이고 있어요.</p>
                </div>
            </div>
            <div class="divider"></div>
            <c:forEach items="${riskEvents}" var="event">
                <div class="eventline">
                    <span>${event.label}</span>
                    <span>${event.value}</span>
                </div>
            </c:forEach>
        </div>
        <button type="button" class="btn soft js-open-modal"
                data-title="현재 위험 신호"
                data-text="${riskModalText}">위험 신호 자세히 보기</button>
    </div>

    <div class="card span6">
        <div class="hrow">
            <h3 class="section-title">오늘 AI는 이렇게 판단했어요</h3>
            <a class="link" href="<c:url value='/report'/>">전체 ${fn:length(decisions)}건 보기 ›</a>
        </div>
        <div class="mt-18">
            <c:forEach items="${decisions}" var="decision">
                <div class="decision">
                    <div class="decision-head">
                        <div>
                            <h4>${decision.title}</h4>
                            <p>${decision.description}</p>
                        </div>
                        <span class="chip ${decision.actionClass}">${decision.actionLabel}</span>
                    </div>
                    <c:if test="${not empty decision.reasonLabel}">
                        <c:choose>
                            <c:when test="${not empty decision.reasonTitle}">
                                <div class="reason js-open-modal"
                                     data-title="${decision.reasonTitle}"
                                     data-text="${decision.reasonText}">${decision.reasonLabel}</div>
                            </c:when>
                            <c:otherwise>
                                <div class="reason">${decision.reasonLabel}</div>
                            </c:otherwise>
                        </c:choose>
                    </c:if>
                </div>
            </c:forEach>
        </div>
    </div>

    <div class="card span6 home-league">
        <div class="hrow">
            <h3 class="section-title">이번 달 가장 잘한 AI</h3>
            <a class="link" href="<c:url value='/bots-scenario'/>">전체 랭킹 ›</a>
        </div>
        <c:forEach items="${homeBots}" var="bot" varStatus="status">
            <c:if test="${status.first}">
                <div class="featured-bot">
                    <div class="eyebrow">🥇 ${bot.description}</div>
                    <div class="asset top-bot-return ${bot.cumClass}">${bot.cumDisplay}</div>
                    <div class="small">전일 대비 ${bot.dailyDisplay} · ${bot.modelType}</div>
                </div>
                <div class="bot-rank home-league-head">
                    <div></div>
                    <div></div>
                    <div>모델</div>
                    <div>전일 대비</div>
                    <div>누적 수익률</div>
                </div>
            </c:if>
            <c:if test="${status.index lt 3}">
                <div class="bot-rank">
                    <div class="rank">${bot.rank}</div>
                    <div class="botname">
                        <b>${bot.description}</b>
                        <span>${bot.name}</span>
                    </div>
                    <div>${bot.modelType}</div>
                    <div class="${bot.dailyClass}">${bot.dailyDisplay}</div>
                    <div class="${bot.cumClass}">${bot.cumDisplay}</div>
                    <div></div>
                </div>
            </c:if>
        </c:forEach>
    </div>

    <div class="card span6">
        <div class="hrow">
            <h3 class="section-title">내 포트폴리오</h3>
            <a class="link" href="<c:url value='/scenario'/>">상세 보기 ›</a>
        </div>
        <c:forEach items="${positions}" var="position">
            <div class="position">
                <div class="ticker">
                    <div class="logo">${position.ticker}</div>
                    <div>
                        <b>${position.name}</b>
                        <span>${position.strategy}</span>
                    </div>
                </div>
                <div>${position.weight}</div>
                <div class="${position.returnClass}">${position.returnRate}</div>
                <div><span class="chip">${position.chip}</span></div>
            </div>
        </c:forEach>
    </div>

    <div class="card span6">
        <h3 class="section-title">오늘 꼭 볼 것만 요약했어요</h3>
        <div class="summary-list">
            <c:forEach items="${summaries}" var="item">
                <div class="summary-item">
                    <div class="k">${item.kind}</div>
                    <div class="v">${item.value}</div>
                    <div class="d">${item.detail}</div>
                </div>
            </c:forEach>
        </div>
    </div>
</section>

<script src="<c:url value='/resources/js/page/dashboard-portfolio.js'/>?v=20261103-snapshot-dates"></script>
<%@ include file="/WEB-INF/views/layout/footer.jsp" %>
