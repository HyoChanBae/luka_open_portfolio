<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1"/>
    <title>Luka — ${pageTitle}</title>
    <link rel="stylesheet" href="<c:url value='/resources/css/base.css'/>"/>
    <link rel="stylesheet" href="<c:url value='/resources/css/layout.css'/>"/>
    <link rel="stylesheet" href="<c:url value='/resources/css/components.css'/>?v=20261105-bot-connect"/>
    <c:if test="${activeNav eq 'daily-report-final'}">
        <link rel="stylesheet" href="<c:url value='/resources/css/report-final.css'/>"/>
    </c:if>
    <c:if test="${activeNav eq 'investment-journal'}">
        <link rel="stylesheet" href="<c:url value='/resources/css/investment-journal.css'/>"/>
        <link rel="stylesheet" href="<c:url value='/resources/css/long-investment.css'/>?v=20261111-max-holdings"/>
    </c:if>
    <c:if test="${activeNav eq 'investment-plan'}">
        <link rel="stylesheet" href="<c:url value='/resources/css/investment-plan.css'/>"/>
    </c:if>
    <c:if test="${activeNav eq 'all-accounts'}">
        <link rel="stylesheet" href="<c:url value='/resources/css/all-accounts.css'/>?v=20261112-grid-currency"/>
        <link rel="stylesheet" href="<c:url value='/resources/css/stock-sale.css'/>?v=20261109-summary-sale"/>
    </c:if>
    <c:if test="${activeNav eq 'calendar'}">
        <link rel="stylesheet" href="<c:url value='/resources/css/calendar.css'/>"/>
    </c:if>
    <script>
        (function () {
            try {
                if (localStorage.getItem("quietalpha-nav-collapsed") === "1") {
                    document.documentElement.classList.add("nav-collapsed");
                }
                if (location.hash === "#long" || location.hash === "#mid" || location.hash === "#short") {
                    document.documentElement.classList.add("lt-boot");
                }
            } catch (e) {}
        })();
        window.LUKA_USER_ID = "${sessionScope.loginUserId}";
        (function () {
            var userId = window.LUKA_USER_ID;
            if (!userId || !window.localStorage) return;
            var prefix = "luka:" + userId + ":";
            var rawGet = Storage.prototype.getItem;
            var rawSet = Storage.prototype.setItem;
            Storage.prototype.getItem = function (key) {
                if (!key || key === "quietalpha-nav-collapsed" || String(key).indexOf("luka:") === 0) {
                    return rawGet.call(this, key);
                }
                var scoped = rawGet.call(this, prefix + key);
                if (scoped != null) return scoped;
                if (userId === "tomset") return rawGet.call(this, key);
                return null;
            };
            Storage.prototype.setItem = function (key, value) {
                if (!key || key === "quietalpha-nav-collapsed" || String(key).indexOf("luka:") === 0) {
                    return rawSet.call(this, key, value);
                }
                return rawSet.call(this, prefix + key, value);
            };
        })();
    </script>
</head>
<body class="${activeNav eq 'daily-report' ? 'page-daily-report' : ''} ${activeNav eq 'chart' or activeNav eq 'daily-trading-report' ? 'page-chart' : ''} ${activeNav eq 'daily-report-final' ? 'page-report-final' : ''} ${activeNav eq 'bots' or activeNav eq 'bots-scenario' ? 'page-bots' : ''} ${activeNav eq 'investment-journal' ? 'page-journal' : ''}">
<div class="app">
    <aside id="app-sidebar">
        <div class="aside-head">
            <a class="brand" href="<c:url value='/dashboard'/>" title="대시보드">
                <span class="brand-text brand-accent">Luka</span>
                <span class="brand-mark" aria-hidden="true">L</span>
            </a>
            <button type="button" class="sidebar-toggle" id="sidebarToggle"
                    aria-controls="app-sidebar" aria-expanded="true" aria-label="사이드바 접기" title="사이드바 접기">
                <span class="sidebar-toggle-icon" aria-hidden="true"></span>
            </button>
        </div>
        <div class="nav-title">MY INVESTMENT</div>
        <nav>
            <a href="<c:url value='/dashboard'/>" class="${activeNav eq 'home' ? 'active' : ''}" title="대시보드">
                <span class="ico">⌂</span><span class="nav-label">대시보드</span>
            </a>
            <a href="<c:url value='/bots-scenario'/>" class="${activeNav eq 'bots-scenario' ? 'active' : ''}" title="봇 랭킹_시나리오">
                <span class="ico">◈</span><span class="nav-label">봇 랭킹_시나리오</span>
            </a>
            <a href="<c:url value='/all-accounts?div=REAL&amp;bot=1'/>" class="${openBot ? 'active' : ''}" title="봇 투자 시나리오">
                <span class="ico">＋</span><span class="nav-label">봇 투자 시나리오</span>
            </a>
            <a href="<c:url value='/daily-report'/>" class="${activeNav eq 'daily-report' ? 'active' : ''}" title="일일 리포트">
                <span class="ico">▤</span><span class="nav-label">일일 리포트</span>
            </a>
            <a href="<c:url value='/daily-trading-report'/>" class="${activeNav eq 'daily-trading-report' ? 'active' : ''}" title="차트">
                <span class="ico">◈</span><span class="nav-label">차트</span>
            </a>
            <a href="<c:url value='/investment-journal'/>" class="${activeNav eq 'investment-journal' ? 'active' : ''}" title="투자 기록">
                <span class="ico">▦</span><span class="nav-label">투자 기록</span>
            </a>
            <a href="<c:url value='/all-accounts?div=REAL'/>" class="nav-sub ${activeNav eq 'all-accounts' and not openBot ? 'active' : ''}" id="nav-all" title="전체 계좌">
                <span class="ico">–</span><span class="nav-label">전체</span>
            </a>
            <a href="<c:url value='/investment-journal#long'/>" class="nav-sub" id="nav-long" title="장기 투자">
                <span class="ico">–</span><span class="nav-label">장기 투자</span>
            </a>
            <a href="<c:url value='/investment-journal#mid'/>" class="nav-sub" id="nav-mid" title="중기 투자">
                <span class="ico">–</span><span class="nav-label">중기 투자</span>
            </a>
            <a href="<c:url value='/investment-journal#short'/>" class="nav-sub" id="nav-short" title="단기 투자">
                <span class="ico">–</span><span class="nav-label">단기 투자</span>
            </a>
            <a href="<c:url value='/daily-report-final'/>" class="${activeNav eq 'daily-report-final' ? 'active' : ''}" title="일일 리포트 최종">
                <span class="ico">▤</span><span class="nav-label">일일 리포트 최종</span>
            </a>
            <a href="<c:url value='/report'/>" class="${activeNav eq 'report' ? 'active' : ''}" title="리포트 알림">
                <span class="ico">▤</span><span class="nav-label">리포트 알림</span>
            </a>
            <a href="<c:url value='/alerts'/>" class="${activeNav eq 'alerts' ? 'active' : ''}" title="알림 전략">
                <span class="ico">◎</span><span class="nav-label">알림 전략</span>
            </a>
            <a href="<c:url value='/investment-plan'/>" class="${activeNav eq 'investment-plan' ? 'active' : ''}" title="투자 플랜">
                <span class="ico">◇</span><span class="nav-label">투자 플랜</span>
            </a>
            <a href="<c:url value='/calendar'/>" class="${activeNav eq 'calendar' ? 'active' : ''}" title="캘린더">
                <span class="ico">▣</span><span class="nav-label">캘린더</span>
            </a>
        </nav>
        <div class="sidebox">
            <b>주식창을 덜 봐도 괜찮아요</b>
            <p>중요한 판단과 위험 신호만 Luka가 정리해드려요.</p>
        </div>
    </aside>
    <main>
        <div class="top">
            <div class="title">
                <h1>${pageTitle}</h1>
                <p>${pageSubtitle}</p>
            </div>
            <div class="top-actions">
                <c:if test="${activeNav eq 'investment-journal'}">
                    <button type="button" class="lt-planbtn" id="lt-open-goal">장기 투자 계획</button>
                </c:if>
                <form class="session-chip" method="post" action="<c:url value='/logout'/>">
                    <span><c:out value="${sessionScope.loginUserId}"/></span>
                    <button type="submit">로그아웃</button>
                </form>
                <div class="mode"><span class="dot"></span>PAPER TRADING</div>
            </div>
        </div>
