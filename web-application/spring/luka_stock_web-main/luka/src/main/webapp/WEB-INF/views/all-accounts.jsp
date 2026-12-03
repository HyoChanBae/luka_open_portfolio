<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ include file="/WEB-INF/views/layout/header.jsp" %>
<c:if test="${not empty pageContext.servletContext.getResource('/resources/js/charting_library/charting_library.standalone.js')}">
    <c:url var="chartLibraryUrl" value="/resources/js/charting_library/"/>
</c:if>

<div class="aa ${empty accountDiv ? 'aa-integrated' : ''}" id="aa-app"
     data-api-url="<c:url value='/api/stock-accounts/holdings'/>"
     data-chart-library-url="${chartLibraryUrl}"
     data-bot-trades-url="<c:url value='/api/bot-connections/trades'/>"
     data-bot-connections-url="<c:url value='/api/bot-connections'/>"
     data-bot-accounts-url="<c:url value='/api/bot-connections/accounts'/>"
     data-account-div="${accountDiv}">
    <section class="card invest-hub" aria-label="내 투자">
        <div class="invest-hub-head">
            <h2 class="section-title">내 투자</h2>
            <a class="invest-hub-all" href="<c:url value='/all-accounts?div=REAL'/>">통합 계좌</a>
        </div>
        <div class="invest-hub-links">
            <a href="<c:url value='/all-accounts?div=REAL'/>">
                <span class="invest-hub-ico" aria-hidden="true">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/></svg>
                </span>
                <span><b>실제 계좌</b><small>내 보유 자산</small></span>
            </a>
            <a href="<c:url value='/all-accounts?div=SCENARIO'/>">
                <span class="invest-hub-ico" aria-hidden="true">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M9 3h6M10 3v5.2L5.5 18.2A3 3 0 0 0 8.1 22h7.8a3 3 0 0 0 2.6-3.8L14 8.2V3"/><path d="M8.2 14h7.6"/></svg>
                </span>
                <span><b>가상 계좌</b><small>전략 테스트</small></span>
            </a>
            <button type="button" id="aa-open-bot" aria-expanded="false" aria-controls="aa-bot">
                <span class="invest-hub-ico" aria-hidden="true">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="6" y="7" width="12" height="10" rx="2"/><path d="M12 7V4M9 4h6M9 12h.01M15 12h.01M10 17v2M14 17v2"/></svg>
                </span>
                <span><b>AI 봇</b><small>자동 투자</small></span>
            </button>
        </div>
    </section>
    <div class="aa-bot" id="aa-bot" hidden>
        <section class="aa-sheet aa-bot-card">
            <div class="aa-bot-card-head">
                <div>
                    <h2>연결된 봇</h2>
                    <p>연결한 봇과 배정 투자금을 확인하고 관리할 수 있습니다.</p>
                </div>
            </div>
            <div id="aa-bot-links" class="connection-list aa-bot-card-body">
                <p class="connection-empty">연결 정보를 불러오는 중입니다.</p>
            </div>
        </section>
        <section class="aa-sheet aa-bot-card">
            <div class="aa-bot-card-head">
                <div>
                    <p class="aa-bot-kicker">PERSONAL BOT WORKSPACE</p>
                    <h2>내 계좌와 AI 봇 연결</h2>
                    <p>봇 템플릿은 공유하고, 실행 설정과 성과는 내 계좌별로 분리됩니다.</p>
                </div>
                <span class="aa-bot-count" id="aa-bot-count">0개 연결됨</span>
            </div>
            <form class="aa-bot-form" id="aa-bot-form">
                <div>
                    <p class="aa-bot-kicker">NEW CONNECTION</p>
                    <h3>새 봇 연결</h3>
                </div>
                <div class="aa-bot-fields">
                    <label class="aa-bot-field"><span>계좌</span><select id="aa-bot-account" aria-label="계좌"><option value="">계좌 없음</option></select></label>
                    <label class="aa-bot-field"><span>AI 봇</span>
                        <select id="aa-bot-pick" aria-label="AI 봇">
                            <c:choose>
                                <c:when test="${empty botLeague}"><option value="">등록된 봇 없음</option></c:when>
                                <c:otherwise>
                                    <c:forEach items="${botLeague}" var="bot">
                                        <option value="${bot.botId}"><c:out value="${bot.description}"/></option>
                                    </c:forEach>
                                </c:otherwise>
                            </c:choose>
                        </select>
                    </label>
                    <label class="aa-bot-field"><span>배정 투자금</span><input id="aa-bot-capital" inputmode="numeric" placeholder="예: 10,000,000" autocomplete="off"></label>
                </div>
                <div class="aa-bot-form-actions">
                    <button type="submit" class="aa-bot-submit">계좌에 봇 연결</button>
                    <p class="aa-bot-msg" id="aa-bot-msg" role="status"></p>
                </div>
                <p class="aa-bot-note">선택한 계좌에 투자금을 배정해 봇을 연결합니다. 연결된 봇의 거래는 가상계좌에 반영됩니다.</p>
            </form>
        </section>
        <section class="aa-sheet aa-bot-card aa-bot-league">
            <div class="aa-bot-card-head">
                <div>
                    <h2>AI 투자 봇 리그 (시나리오)</h2>
                    <p>시나리오 봇의 전일 대비와 누적 수익률을 보고, 상세와 거래내역에서 기간·잔액과 거래 근거를 확인할 수 있어요.</p>
                </div>
            </div>
            <div class="aa-bot-league-body">
                <div class="bot-rank-scroll">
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
    </div>
    <section class="aa-summary" aria-label="계좌 요약">
        <article><span>전체 평가금액</span><strong id="aa-total-value">0원</strong><small id="aa-total-count">등록 종목 0개</small></article>
        <article><span>국내평가금액</span><strong id="aa-domestic-value">0원</strong><small id="aa-domestic-count">0개 종목</small></article>
        <article><span>해외평가금액</span><strong id="aa-overseas-value">0원</strong><small id="aa-overseas-count">0개 종목</small></article>
        <article><span>평가 손익</span><strong id="aa-profit">0원</strong><small id="aa-profit-rate">수익률 0.00%</small></article>
    </section>
    <section class="aa-summary aa-purchase-summary" aria-label="구매금액 및 계획금액">
        <article><span>전체 구매금액</span><strong id="aa-total-cost">0원</strong><small>수량 × 평균단가 · 원화 기준</small></article>
        <article><span>국내구매금액</span><strong id="aa-domestic-cost">0원</strong><small>국내 종목 구매금액 합계</small></article>
        <article><span>해외구매금액</span><strong id="aa-overseas-cost">0원</strong><small>각 행의 환율을 적용한 합계</small></article>
        <article><span>남은 계획금액</span><strong id="aa-remaining-plan">미등록</strong><small id="aa-remaining-plan-note">계획금액 합계 − 전체 구매금액</small></article>
    </section>
    <section class="aa-account-card" aria-label="증권사 정보">
        <div class="aa-account-row">
            <label class="aa-account-field">증권사 <input id="aa-upload-broker" placeholder="증권사 입력" autocomplete="off"></label>
            <label class="aa-account-field">계획금액 <input id="aa-principal" inputmode="decimal" placeholder="증권사별 계획금액 입력" autocomplete="off"></label>
            <button type="button" class="aa-btn" id="aa-account-save" disabled>저장</button>
        </div>
    </section>
    <section class="aa-registered-accounts" id="aa-registered-accounts" aria-labelledby="aa-registered-title">
        <div class="aa-registered-head"><h2 id="aa-registered-title">등록된 증권사</h2><div class="expense-head-actions"><button type="button" class="aa-btn" id="personal-expense-open">개인지출</button><span id="aa-registered-count">0개 증권사</span></div></div>
        <div class="aa-registered-scroll">
            <table class="aa-registered-table" aria-label="등록된 증권사 목록">
                <thead><tr><th scope="col">증권사</th><th scope="col">계획금액</th><th scope="col">최근 등록 일시 (한국시간)</th><th scope="col">관리</th></tr></thead>
                <tbody id="aa-registered-body"><tr><td colspan="4" class="aa-registered-empty">등록된 증권사를 불러오는 중입니다.</td></tr></tbody>
            </table>
        </div>
        <p class="aa-registered-note" id="aa-registered-note" hidden></p>
    </section>
    <section class="aa-import">
        <div><h2>보유 내역 불러오기</h2><p>엑셀(.xlsx, .xls) 또는 CSV 파일을 올리거나 아래 표에 셀 단위로 직접 입력할 수 있습니다. 위에 입력한 증권사명이 업로드한 모든 행에 적용됩니다. 평균단가는 선택한 통화 기준의 1주당 평균 매입금액입니다.</p></div>
        <div class="aa-import-actions">
            <c:if test="${not empty accountDiv}">
                <button type="button" class="aa-btn aa-btn-stack" id="aa-snapshot">스냅샷<br>저장</button>
            </c:if>
            <button type="button" class="aa-btn aa-btn-stack" id="aa-download">양식<br>다운로드</button>
            <label class="aa-btn primary aa-btn-stack" for="aa-file">엑셀<br>업로드</label>
            <input id="aa-file" type="file" accept=".xlsx,.xls,.csv" hidden/>
        </div>
    </section>
    <div class="aa-metrics">
        <strong id="aa-principal-text" class="aa-principal-text"></strong>
        <strong id="aa-value-vs-principal" class="aa-vs-principal"></strong>
        <div class="aa-notice" id="aa-notice" role="status">보유 내역을 수정한 뒤 저장 버튼을 눌러 주세요.</div>
    </div>
    <section class="aa-sheet aa-stock-summary" aria-labelledby="aa-stock-summary-title">
        <div class="aa-stock-summary-head">
            <div><h2 id="aa-stock-summary-title">종목별 보유 요약</h2><p id="aa-stock-summary-description">전체 보유 내역 기준 · 평균단가는 수량 가중평균이며, 금액은 종목 통화 기준입니다.</p></div>
            <span id="aa-stock-summary-count">0개 종목</span>
        </div>
        <div class="aa-stock-summary-toolbar">
            <div class="aa-stock-summary-filters" id="aa-stock-summary-filters" role="group" aria-label="종목별 보유 요약 구분">
                <button type="button" class="active" data-summary-filter="all" aria-pressed="true">전체 <b id="aa-stock-summary-all">0</b></button>
                <button type="button" data-summary-filter="국내" aria-pressed="false">국내 <b id="aa-stock-summary-domestic">0</b></button>
                <button type="button" data-summary-filter="해외" aria-pressed="false">해외 <b id="aa-stock-summary-overseas">0</b></button>
                <button type="button" id="aa-open-sale" class="aa-summary-sale-button" aria-haspopup="dialog" aria-controls="aa-sale-dialog">매도</button>
            </div>
            <div class="aa-stock-summary-currency" id="aa-stock-summary-currency" role="group" aria-label="해외주식 표시 통화">
                <button type="button" data-summary-currency="KRW" aria-pressed="false" aria-controls="aa-stock-summary-body">원</button>
                <button type="button" class="active" data-summary-currency="USD" aria-pressed="true" aria-controls="aa-stock-summary-body">달러</button>
            </div>
        </div>
        <div class="aa-stock-summary-scroll" id="aa-stock-summary-scroll">
            <table class="aa-stock-summary-table" aria-label="종목별 보유 내역 합계">
                <thead><tr><th scope="col">종목명</th><th scope="col">수량 합계</th><th scope="col">평균단가</th><th scope="col">현재가</th><th scope="col">평가금액 합계</th><th scope="col">평가손익 합계 (%)</th></tr></thead>
                <tbody id="aa-stock-summary-body"><tr><td colspan="6" class="aa-stock-summary-empty">보유 내역을 불러오는 중입니다.</td></tr></tbody>
            </table>
        </div>
    </section>
    <section class="aa-sheet">
        <div class="aa-toolbar aa-holdings-toolbar">
            <div class="aa-filters">
                <button type="button" class="active" data-filter="all">전체 <b id="aa-count-all">0</b></button>
                <button type="button" data-filter="국내">국내 <b id="aa-count-domestic">0</b></button>
                <button type="button" data-filter="해외">해외 <b id="aa-count-overseas">0</b></button>
                <select id="aa-term-filter" aria-label="투자 기간 필터"><option value="">모든 기간</option><option>장기</option><option>중기</option><option>단기</option></select>
                <button type="button" class="aa-btn" id="aa-compare">스냅샷 비교</button>
            </div>
            <div class="aa-actions"><button type="button" class="aa-btn" id="aa-clear">전체 비우기</button><button type="button" class="aa-btn" id="aa-add">+ 행 추가</button><button type="button" class="aa-btn primary" id="aa-save">저장</button></div>
            <div class="aa-stock-summary-currency aa-grid-currency" id="aa-grid-currency" role="group" aria-label="보유 내역 해외주식 표시 통화">
                <button type="button" data-grid-currency="KRW" aria-pressed="true" aria-controls="aa-body">원</button>
                <button type="button" data-grid-currency="USD" aria-pressed="false" aria-controls="aa-body">달러</button>
            </div>
            <div class="aa-quote-info"><div class="aa-quote-times"><span id="aa-quote-at" class="aa-quote-at">시세 조회시각: 조회 중…</span><span id="aa-exchange-at" class="aa-quote-at">적용환율 조회시각: 확인 중…</span><strong id="aa-exchange-rate" class="aa-exchange-reference" aria-live="polite">USD/KRW 조회 중…</strong></div><small class="aa-quote-notice">현재가는 지연시간이 있을 수 있으며 참고로 봐주시기 바랍니다</small><small id="aa-grid-currency-note" class="aa-grid-currency-note" aria-live="polite">해외 종목 금액은 선택한 통화로 표시합니다. 평균단가를 누르면 입력 통화로 수정할 수 있습니다.</small></div>
        </div>
        <div class="aa-tablewrap"><table aria-label="전체 계좌 편집 표">
            <thead><tr><th>#</th><th>구분</th><th>투자 기간</th><th>증권사</th><c:if test="${empty accountDiv}"><th>계좌구분</th></c:if><th>종목명</th><th title="보유 내역을 저장하는 통화입니다. 표시 통화 토글과 별개입니다.">입력 통화</th><th>수량</th><th><span class="aa-exchange-heading">환율 <button type="button" id="aa-exchange-info" class="aa-profit-info-trigger" aria-label="환율 안내" aria-describedby="aa-exchange-tooltip">i</button></span><span id="aa-exchange-tooltip" class="aa-exchange-tooltip" role="tooltip" hidden>자동 입력값은 한국투자증권의 USD/KRW 당일 적용환율입니다. 실제 거래 환율과 다를 수 있으므로 필요하면 직접 수정해 주세요.</span></th><c:if test="${accountDiv eq 'REAL'}"><th scope="col" class="aa-chart-cell">차트</th></c:if><th>평균단가</th><th>현재가</th><th>평가금액</th><th>평가손익</th><th title="최초 저장 시각 (한국시간)">등록일시 (한국시간)</th><th>메모</th><th>저장</th><th></th></tr></thead>
            <tbody id="aa-body"></tbody>
        </table></div>
        <footer><span id="aa-visible">0개 행</span><span>셀을 클릭해 수정 후 저장 · 엑셀에서 복사한 여러 셀은 첫 셀에 붙여넣기</span></footer>
    </section>
    <%@ include file="/WEB-INF/views/fragments/stock-sale-dialog.jsp" %>
    <section class="aa-sheet aa-bot-trade-sheet" id="aa-bot-trade-sheet" hidden>
        <div class="aa-bot-trade-head">
            <div>
                <h2>봇 구매 내역</h2>
                <p>내 계좌에 봇을 연결한 시점 이후 발생한 구매만 표시됩니다.</p>
                <p class="aa-bot-allocated">배정 투자금 <strong id="aa-bot-allocated">0원</strong><span class="aa-bot-remaining">배정 투자 남은 금액 <strong id="aa-bot-remaining">0원</strong></span><span class="aa-bot-quote-at" id="aa-bot-quote-at"></span></p>
            </div>
        </div>
        <div class="aa-tablewrap"><table class="aa-bot-trade-table" aria-label="연결된 봇 구매 내역">
            <thead><tr><th>#</th><th>계좌</th><th>AI 봇</th><th>종목코드</th><th>종목명</th><th>수량</th><th>구매단가</th><th>현재가</th><th>구매금액</th><th>평가금액</th><th>평가손익</th><th>구매시각</th><th>구매 근거</th></tr></thead>
            <tbody id="aa-bot-trade-body"><tr><td colspan="13" class="aa-empty">AI 봇 화면을 열면 구매 내역을 불러옵니다.</td></tr></tbody>
        </table></div>
        <footer><span id="aa-bot-trade-visible">0개 구매</span><span>봇 연결 시점 이전 거래는 표시되지 않습니다.</span></footer>
    </section>
    <section class="aa-compare" id="aa-compare-view" hidden>
        <div class="aa-compare-bar">
            <button type="button" class="aa-btn" id="aa-compare-close">← 편집으로</button>
            <div>
                <h2>스냅샷 비교</h2>
                <p>왼쪽은 현재 포트폴리오, 오른쪽은 선택한 스냅샷입니다. 변화는 현재에서 스냅샷을 뺀 값입니다.</p>
            </div>
        </div>
        <div class="aa-delta" id="aa-delta"></div>
        <div class="aa-split-heads">
            <div class="aa-pane-head"><h3>현재 포트폴리오</h3></div>
            <div class="aa-pane-head"><h3>스냅샷 <small>(한국시간)</small></h3><div class="aa-snapshot-picker">
                <select id="aa-snapshot-pick" class="aa-snapshot-native" aria-label="비교할 스냅샷"></select>
                <button type="button" class="aa-btn" id="aa-snapshot-toggle" aria-expanded="false" aria-controls="aa-snapshot-menu">스냅샷 선택 ▾</button>
                <div id="aa-snapshot-menu" class="aa-snapshot-menu" hidden></div>
            </div></div>
        </div>
        <div class="aa-split-cards">
            <div class="aa-pane-cards" id="aa-now-cards"></div>
            <div class="aa-pane-cards" id="aa-snap-cards"></div>
        </div>
        <div class="aa-compare-principals" aria-label="계획금액 비교">
            <div><span>현재 계획금액</span><strong id="aa-current-principal">미등록</strong></div>
            <div><span>스냅샷 계획금액</span><strong id="aa-snapshot-principal">기록 없음</strong></div>
        </div>
        <div class="aa-pairs" id="aa-pairs"></div>
    </section>
    <dialog class="aa-history-dialog" id="aa-history-dialog" aria-labelledby="aa-history-title">
        <div class="aa-history-head"><h3 id="aa-history-title">종목 추이</h3><button type="button" class="aa-btn" id="aa-history-close" aria-label="종목 상세 닫기">닫기</button></div>
        <p class="aa-history-note" id="aa-history-description">가장 오래된 스냅샷부터 오늘까지의 보유 수량과 일별 주식가격을 함께 볼 수 있습니다. 보유 수량은 마지막 스냅샷 기준이며, 가격은 거래소 통화로 표시합니다.</p>
        <nav class="aa-history-tabs" id="aa-history-tabs" aria-label="종목 상세 화면">
            <button type="button" id="aa-history-purchases-view" aria-pressed="false" aria-controls="aa-purchase-history" hidden>구매내역</button>
            <button type="button" id="aa-history-quantity-view" aria-pressed="true" aria-controls="aa-quantity-history">보유 수량</button>
            <button type="button" id="aa-history-chart-view" aria-pressed="false" aria-controls="aa-market-history">차트</button>
        </nav>
        <section id="aa-purchase-history" aria-labelledby="aa-purchase-history-count" hidden>
            <h4 id="aa-purchase-history-count" class="aa-quantity-title">구매내역</h4>
            <div class="aa-purchase-history-scroll" tabindex="0" role="region" aria-label="종목 구매내역 표">
                <table class="aa-purchase-history-table" aria-label="해당 종목의 구매내역">
                    <thead><tr><th scope="col">#</th><th scope="col">증권사</th><th scope="col">투자 기간</th><th scope="col">수량</th><th scope="col">환율</th><th scope="col">평균단가</th><th scope="col">현재가</th><th scope="col">평가금액</th><th scope="col">평가손익 (%)</th><th scope="col">등록일시 (한국시간)</th><th scope="col">메모</th><th scope="col">저장</th></tr></thead>
                    <tbody id="aa-purchase-history-body"></tbody>
                </table>
            </div>
        </section>
        <div class="aa-history-options" id="aa-history-quantity-options"><label><input type="checkbox" id="aa-history-quantity" checked> 보유 주식 수</label><label><input type="checkbox" id="aa-history-price" checked> 주식가격</label></div>
        <section class="aa-market-history" id="aa-market-history" aria-label="주가 · 과거 시세" hidden>
            <div class="aa-market-ranges" id="aa-market-ranges" role="group" aria-label="주가 조회 기간">
                <button type="button" data-range="1M" aria-pressed="false">1개월</button>
                <button type="button" data-range="3M" aria-pressed="false">3개월</button>
                <button type="button" data-range="6M" aria-pressed="false">6개월</button>
                <button type="button" data-range="12M" aria-pressed="true">1년</button>
                <button type="button" data-range="60M" aria-pressed="false">5년</button>
                <button type="button" data-range="ALL" aria-pressed="false">전체</button>
            </div>
            <details class="aa-market-symbol-settings" id="aa-market-symbol-settings">
                <summary>차트 종목코드 변경</summary>
                <form id="aa-market-symbol-form"><label for="aa-market-symbol">시세 종목코드</label><input id="aa-market-symbol" placeholder="예: IONQ, NASDAQ:AAPL, KRX:005930" maxlength="50" autocomplete="off"><button type="submit" class="aa-btn">적용</button></form>
            </details>
            <p class="aa-market-status" id="aa-market-status" role="status"></p>
            <button type="button" class="aa-btn" id="aa-market-retry" hidden>차트 다시 불러오기</button>
            <div id="aa-market-widget" class="aa-market-widget"></div>
            <p class="aa-history-note">더 오래된 시세는 5년·전체를 선택해 주세요. 가격은 거래소 기준 통화로 표시되며, 조회 가능한 기간은 종목별로 다릅니다. <a id="aa-market-external" href="https://www.tradingview.com/chart/" target="_blank" rel="noopener noreferrer">TradingView에서 열기 ↗</a></p>
        </section>
        <section id="aa-quantity-history" aria-labelledby="aa-quantity-title"><h4 class="aa-quantity-title" id="aa-quantity-title">스냅샷 전체 기간 · 보유 수량</h4><p class="aa-history-note" id="aa-history-price-status" role="status"></p><button type="button" class="aa-history-link" id="aa-history-price-retry" hidden>주식가격 다시 불러오기</button><div id="aa-history-content" aria-live="polite"></div></section>
        <p class="aa-history-note" id="aa-history-empty" hidden>보유 주식 수 또는 주식가격을 선택해 주세요.</p>
    </dialog>
    <div class="aa-upload-dialog" id="aa-upload-dialog" hidden>
        <div class="aa-upload-box" id="aa-upload-box" role="dialog" aria-modal="true" aria-labelledby="aa-upload-title" aria-describedby="aa-upload-text" tabindex="-1">
            <div class="aa-upload-spin" id="aa-upload-busy" aria-hidden="true"></div>
            <h2 id="aa-upload-title">업로드 중</h2>
            <p id="aa-upload-text" role="status">엑셀 파일을 저장하고 있습니다.</p>
            <div class="aa-upload-progress" id="aa-upload-progress" hidden>
                <div class="aa-upload-progress-label"><span id="aa-upload-detail">저장 준비 중</span><strong id="aa-upload-percent">0%</strong></div>
                <progress id="aa-upload-meter" max="100" value="0" aria-label="저장 진행률">0%</progress>
            </div>
            <button type="button" class="aa-btn primary" id="aa-upload-ok" hidden>확인</button>
        </div>
    </div>
</div>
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
<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
<%@ include file="/WEB-INF/views/fragments/personal-expenses.jsp" %>
<script src="<c:url value='/resources/js/page/personal-expenses.js'/>?v=20261103"></script>
<%@ include file="/WEB-INF/views/layout/footer.jsp" %>
