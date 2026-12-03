<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ include file="/WEB-INF/views/layout/header.jsp" %>
<section class="calendar-shell" id="macroCalendar"
         data-api="<c:url value='/api/calendar-events'/>"
         data-series-api="<c:url value='/api/calendar-events/series'/>">
  <div class="calendar-toolbar card">
    <div class="calendar-nav">
      <button type="button" class="calendar-arrow" id="calendarPrev" aria-label="이전 달">‹</button>
      <button type="button" class="calendar-month" id="calendarMonth" title="이번 달로 이동"></button>
      <button type="button" class="calendar-arrow" id="calendarNext" aria-label="다음 달">›</button>
    </div>
    <div class="calendar-filter-select"><label for="importanceFilter">중요도</label>
      <select id="importanceFilter" class="input"><option value="0">전체</option><option value="3">높음 (3)</option><option value="2">보통 이상 (2+)</option><option value="1">낮음 이상 (1+)</option></select>
    </div>
  </div>
  <div class="calendar-layout">
    <div class="calendar-filters card">
      <div class="hrow"><h2 class="section-title">지표 필터</h2><button type="button" class="link" id="categoryToggle">전체 해제</button></div>
      <div id="categoryFilters" class="category-filters"><p class="small">일정을 불러오는 중입니다.</p></div>
      <div class="calendar-legend"><span><i class="importance-dot importance-3"></i>중요</span><span><i class="importance-dot importance-2"></i>보통</span><span><i class="importance-dot importance-1"></i>낮음</span></div>
    </div>
    <div class="calendar-card card">
      <div class="calendar-weekdays" aria-hidden="true"><span>일</span><span>월</span><span>화</span><span>수</span><span>목</span><span>금</span><span>토</span></div>
      <div id="calendarGrid" class="calendar-grid" aria-live="polite"></div>
      <div id="calendarState" class="calendar-state" hidden></div>
      <div class="calendar-agenda" id="calendarAgenda">
        <div class="calendar-agenda-head">
          <h3 id="calendarAgendaTitle">선택한 날짜</h3>
          <span id="calendarAgendaCount"></span>
        </div>
        <div id="calendarAgendaList" class="calendar-agenda-list"></div>
      </div>
    </div>
  </div>
</section>
<div class="modal" id="calendarDetail" aria-hidden="true"><div class="modalbox calendar-detail-box" role="dialog" aria-modal="true" aria-labelledby="calendarDetailTitle">
  <button type="button" class="close" id="calendarDetailClose" aria-label="닫기">×</button><span class="calendar-detail-category" id="calendarDetailCategory"></span>
  <h2 id="calendarDetailTitle"></h2>
  <section class="calendar-series" aria-labelledby="calendarSeriesHeading">
    <div class="calendar-series-head"><h3 id="calendarSeriesHeading">시계열</h3><span id="calendarSeriesLatest"></span></div>
    <div id="calendarSeriesBody"></div>
    <p class="calendar-series-note" id="calendarSeriesNote"></p>
  </section>
  <dl class="calendar-detail-list" id="calendarDetailList"></dl>
  <a class="btn primary" id="calendarDetailLink" target="_blank" rel="noopener noreferrer">원문 보기</a>
</div></div>
<%@ include file="/WEB-INF/views/layout/footer.jsp" %>
