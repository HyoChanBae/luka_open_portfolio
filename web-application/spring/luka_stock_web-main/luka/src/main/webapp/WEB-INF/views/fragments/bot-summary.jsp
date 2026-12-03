<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<div id="scenarioSummaryModal" class="modal">
    <div class="modalbox summary-box" role="dialog" aria-modal="true" aria-labelledby="scenarioSummaryHeading">
        <button type="button" class="close" aria-label="봇 상세 닫기">×</button>
        <h2 id="scenarioSummaryHeading">봇 상세</h2>
        <p id="scenarioSummaryBot" class="small"></p>
        <div class="bot-summary-layout">
            <dl class="summary-list">
                <dt>거래 시작일</dt><dd data-field="tradeStart"></dd>
                <dt>거래 종료일</dt><dd data-field="tradeEnd"></dd>
                <dt>거래일</dt><dd data-field="tradeDays"></dd>
                <dt>총구매액</dt><dd data-field="totalBuy"></dd>
                <dt>구매평가액</dt><dd data-field="marketValue"></dd>
                <dt>봇 가상 시작액</dt><dd data-field="virtualStart"></dd>
                <dt>가상 잔액</dt><dd data-field="virtualBalance"></dd>
                <dt>봇 가상 가치액</dt><dd data-field="virtualValue"></dd>
            </dl>
            <section class="bot-summary-stocks" aria-label="종목별 누적 매수 내역" aria-live="polite"></section>
        </div>
    </div>
</div>
