<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<div id="tradeChartPopup" class="modal bot-chart-modal" data-price-url="<c:url value='/api/stock-prices/history'/>">
    <section class="bot-chart-dialog" role="dialog" aria-modal="true" aria-labelledby="botChartTitle" tabindex="-1">
        <header class="bot-chart-head">
            <div>
                <h2 id="botChartTitle">주가 · 봇 매수 시점</h2>
                <p class="small bot-chart-subtitle"></p>
            </div>
            <button type="button" class="close" aria-label="차트 닫기">×</button>
        </header>
        <div class="bot-chart-body" aria-live="polite"></div>
    </section>
</div>
