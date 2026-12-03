<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ include file="/WEB-INF/views/layout/header.jsp" %>

<div id="plan-studio">
    <section class="sector-bar" aria-label="섹터 선택">
        <div class="sector-caption">관심 섹터</div>
        <div class="sector-options">
            <button type="button" data-sector="robot" aria-pressed="true">로봇<small>감속기·구동계 · 센서·제어 · 산업 자동화</small></button>
            <button type="button" data-sector="semi" aria-pressed="false">반도체<small>메모리 · 첨단 패키징 · 장비·소재</small></button>
            <button type="button" data-sector="power" aria-pressed="false">전력 인프라<small>전력 설비 · 전력 공급 · 냉각 설비</small></button>
        </div>
    </section>
    <div class="layout">
        <div class="plan-nav" role="navigation" aria-label="투자 계획">
            <div class="navtitle">SECTOR INVESTMENT PLAN</div>
            <button type="button" class="plan" data-plan="long" aria-pressed="false">장기 · 로봇<small>3–5년 · 큰 방향과 가설</small></button>
            <button type="button" class="plan" data-plan="mid" aria-pressed="false">중기 · 실적 확인<small>6–12개월 · 실행과 검증</small></button>
            <button type="button" class="plan" data-plan="short" aria-pressed="true">단기 · 진입과 청산<small>수일–4주 · 조건과 이벤트</small></button>
            <div class="aside-note">선택한 섹터의 장기 방향 · 중기 검증 · 단기 실행을<br>하나의 가설로 연결합니다.</div>
        </div>
        <div class="plan-body">
            <div class="eyebrow" id="ps-period">로봇 / 단기 · 수일–4주</div>
            <h2 id="ps-title">로봇, 조건이 맞을 때 실행하기</h2>
            <p class="muted" id="ps-desc">섹터 → 투자 계획 → 종목 → 뉴스와 근거</p>
            <section class="overview">
                <div class="overview-top">
                    <h3>이번 단기 전략의 원칙</h3>
                    <span class="tag" id="ps-status">v1 · 합의된 계획</span>
                </div>
                <p id="ps-thesis">상위 투자 가설에 연결된 후보 중, 이벤트와 가격·거래량 조건이 함께 확인되는 경우에만 진입을 검토한다.</p>
                <div class="rules">
                    <div>
                        <strong>계속 확인할 근거</strong>
                        <span id="ps-support">이벤트 원문 · 가격 흐름 · 거래량 · 시장 방향</span>
                    </div>
                    <div>
                        <strong>생각을 바꿀 조건</strong>
                        <span id="ps-break">진입 근거 무효화 · 사전 청산 기준 도달 · 보유 기한 만료</span>
                    </div>
                </div>
            </section>
            <section class="memo-panel" aria-labelledby="ps-memo-title">
                <div class="memo-heading">
                    <h3 id="ps-memo-title">단기 전략 메모</h3>
                    <span class="tag" id="ps-memo-scope">로봇 · 단기</span>
                </div>
                <div class="memo-hint" id="ps-memo-hint">진입 이유, 관심 가격대, 청산 조건, 보유 기한을 기록하세요.</div>
                <label for="ps-memo" class="muted">내 생각 · 판단 근거 · 다음에 확인할 것</label>
                <textarea id="ps-memo" aria-describedby="ps-memo-hint" placeholder="진입 이유: &#10;진입·청산 조건: &#10;보유 기한: &#10;다음 확인: "></textarea>
                <div class="memo-bottom">
                    <span class="muted" id="ps-memo-status" role="status" aria-live="polite">아직 작성한 메모가 없습니다.</span>
                    <button type="button" class="primary" id="ps-memo-save">메모 저장</button>
                </div>
                <div class="memo-hint">메모 저장을 누르면 현재 브라우저에 보관됩니다. 다른 기기와 동기화되지 않습니다.</div>
            </section>
            <div class="tabs" aria-label="계획 검토 항목">
                <button type="button" class="tab" data-tab="news" aria-pressed="false">검토할 뉴스 · 2</button>
                <button type="button" class="tab" data-tab="stocks" aria-pressed="false">연결 종목 · 3</button>
                <button type="button" class="tab" data-tab="roadmap" aria-pressed="true">실행 계획</button>
            </div>
            <div class="content">
                <section id="ps-body" aria-live="polite"></section>
                <div class="ai">
                    <div class="eyebrow">AI와 함께 검토</div>
                    <h3>진입 전에 청산 조건부터 정할까요?</h3>
                    <p>섹터의 장기 전망과 별개로, 이번 거래의 진입 근거와 종료 조건을 확인합니다.</p>
                    <div class="ai-note">
                        <strong>계획 수정 제안</strong><br>진입 근거·청산 기준·보유 기한 사전 확인 항목을 추가합니다.
                    </div>
                    <button type="button" class="primary" id="ps-review">수정안 비교하기</button>
                    <button type="button" class="secondary" id="ps-talk">내 메모 작성하기</button>
                    <div class="muted ps-note">계획 변경은 검토 후 직접 확정합니다.</div>
                </div>
            </div>
            <section class="dialog" id="ps-dialog" hidden aria-live="polite"></section>
            <div class="footer">UI 시안 · 종목 A/B/C와 뉴스는 가상 예시 · 실제 서비스에서는 원문 출처·발행일·분석 시점을 표시</div>
        </div>
    </div>
</div>

<%@ include file="/WEB-INF/views/layout/footer.jsp" %>
