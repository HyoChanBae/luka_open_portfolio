<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:if test="${not empty pageContext.servletContext.getResource('/resources/js/charting_library/charting_library.standalone.js')}">
    <c:url var="chartLibraryUrl" value="/resources/js/charting_library/"/>
</c:if>
<div class="card span12">
    <form id="kis-chart-form" class="hrow" style="flex-wrap:wrap;gap:12px">
        <label for="kis-chart-symbol">종목코드</label>
        <input id="kis-chart-symbol" value="NASDAQ:AAPL" placeholder="005930, NASDAQ:AAPL" maxlength="30" autocomplete="off" required>
        <label for="kis-chart-range">조회 기간</label>
        <select id="kis-chart-range">
            <option value="3M">3개월</option><option value="12M" selected>1년</option>
            <option value="60M">5년</option><option value="ALL">전체</option>
        </select>
        <button type="submit" class="btn">조회</button>
    </form>
    <p id="kis-chart-status" class="small" role="status" aria-live="polite">한국투자증권 일별 시세를 불러오는 중입니다.</p>
    <p class="small">더 오래된 시세는 조회 기간에서 5년·전체를 선택해 주세요.</p>
</div>
<div class="card span12 chart-card">
    <div id="tv_chart_container" data-history-url="<c:url value='/api/stock-prices/history'/>" data-library-path="${chartLibraryUrl}"></div>
</div>
