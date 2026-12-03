<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ include file="/WEB-INF/views/layout/header.jsp" %>

<div class="ij" id="ij-app">
    <div class="ij-status">
        <span class="ij-save" id="ij-save" role="status">자동 저장 준비</span>
    </div>

    <div class="ij-cards">
        <div class="ij-card">
            <div class="ij-label"><span id="ij-total-label">장기 투자 총액</span></div>
            <div class="ij-value"><span id="ij-total">0</span><span class="ij-unit">만원</span></div>
            <div class="ij-sub" id="ij-total-sub">선택한 탭의 투자 금액 합계</div>
        </div>
        <div class="ij-card">
            <div class="ij-label">투자 기록</div>
            <div class="ij-value"><span id="ij-count">0</span><span class="ij-unit">건</span></div>
            <div class="ij-sub" id="ij-count-sub">선택한 탭에 기록된 투자 내역</div>
        </div>
        <div class="ij-card">
            <div class="ij-label">최근 구매 날짜</div>
            <div class="ij-value" id="ij-latest">—</div>
            <div class="ij-sub" id="ij-latest-sub">선택한 탭의 구매 날짜 기준</div>
        </div>
    </div>

    <section id="ij-sheetview">
        <div class="ij-sheet">
            <div class="ij-toolbar">
                <div class="ij-sheetheading">
                    <strong>투자 내역 <span class="ij-sheetnote">/ 편집 가능한 시트</span></strong>
                    <div class="ij-filters">
                        <div class="ij-tabs" role="tablist" aria-label="투자 기간">
                            <button type="button" id="ij-tab-long" class="ij-tab" role="tab" aria-selected="true" aria-controls="ij-panel" data-term="long">
                                장기<span class="ij-tabcount" id="ij-count-long"></span>
                            </button>
                            <button type="button" id="ij-tab-medium" class="ij-tab" role="tab" aria-selected="false" aria-controls="ij-panel" data-term="medium" tabindex="-1">
                                중기<span class="ij-tabcount" id="ij-count-medium"></span>
                            </button>
                            <button type="button" id="ij-tab-short" class="ij-tab" role="tab" aria-selected="false" aria-controls="ij-panel" data-term="short" tabindex="-1">
                                단기<span class="ij-tabcount" id="ij-count-short"></span>
                            </button>
                        </div>
                        <span class="ij-filter-divider" aria-hidden="true"></span>
                        <div class="ij-sectorfilter" id="ij-sectorfilter">
                            <button type="button" class="ij-sectorbtn" id="ij-sector-btn" aria-haspopup="listbox" aria-expanded="false" aria-controls="ij-sector-menu">
                                <span id="ij-sector-label">전체 섹터</span>
                            </button>
                            <ul class="ij-sectormenu" id="ij-sector-menu" role="listbox" aria-label="섹터 필터" hidden>
                                <li role="presentation"><button type="button" role="option" data-value="" aria-selected="true">전체</button></li>
                                <li role="presentation"><button type="button" role="option" data-value="로봇">로봇</button></li>
                                <li role="presentation"><button type="button" role="option" data-value="반도체">반도체</button></li>
                                <li role="presentation"><button type="button" role="option" data-value="전력 인프라">전력 인프라</button></li>
                            </ul>
                            <input type="hidden" id="ij-sector" value=""/>
                        </div>
                    </div>
                </div>
                <div class="ij-buttons">
                    <button type="button" class="ij-btn" id="ij-undo" disabled>↶ 실행 취소</button>
                    <button type="button" class="ij-btn" id="ij-del" disabled>선택 삭제</button>
                    <button type="button" class="ij-btn" id="ij-export">현재 탭 CSV</button>
                    <button type="button" class="ij-btn primary" id="ij-add">＋ 행 추가</button>
                </div>
            </div>
            <div class="ij-formula">
                <span class="ij-address" id="ij-address">A1</span>
                <span class="ij-fx">fx</span>
                <input id="ij-formula" aria-label="선택한 셀 값" placeholder="셀을 선택해 내용을 편집하세요"/>
            </div>
            <div class="ij-gridwrap" id="ij-panel" role="tabpanel" aria-labelledby="ij-tab-long">
                <table aria-label="투자 기록 편집 표">
                    <colgroup>
                        <col style="width:28px"/>
                        <col style="width:28px"/>
                        <col style="width:88px"/>
                        <col style="width:84px"/>
                        <col style="width:108px"/>
                        <col style="width:58px"/>
                        <col style="width:86px"/>
                        <col style="width:58px"/>
                        <col style="width:86px"/>
                        <col style="width:120px"/>
                        <col style="width:92px"/>
                        <col style="width:92px"/>
                        <col style="width:86px"/>
                        <col style="width:68px"/>
                        <col style="width:48px"/>
                    </colgroup>
                    <thead>
                    <tr>
                        <th><input type="checkbox" id="ij-all" aria-label="전체 행 선택"/></th>
                        <th>#</th>
                        <th><small>A</small>구매일</th>
                        <th><small>B</small>종목</th>
                        <th>섹터</th>
                        <th><small>C</small>기간</th>
                        <th><small>D</small>매수단가</th>
                        <th><small>E</small>수량</th>
                        <th><small>F</small>현재가</th>
                        <th><small>G</small>메모</th>
                        <th>매수금액<br/><small>자동</small></th>
                        <th>평가금액<br/><small>자동</small></th>
                        <th>평가손익<br/><small>자동</small></th>
                        <th>수익률<br/><small>자동</small></th>
                        <th>레포트</th>
                    </tr>
                    </thead>
                    <tbody id="ij-body"></tbody>
                </table>
            </div>
            <div class="ij-sheetfooter">
                <span id="ij-rows"></span>
                <span>매수금액 합계 <strong id="ij-sum"></strong> 만원</span>
            </div>
        </div>
        <div class="ij-hint">
            <strong>현재가는 수동 입력이며 실시간 시세가 아닙니다.</strong>
            모든 가격은 원화 기준입니다. 수익률 = (현재가 − 매수 단가) ÷ 매수 단가 × 100 (수수료·세금·배당 제외).<br/>
            종목명·매수 단가·주식 수를 입력해 주세요. 단가·수량 미입력 시 기존 투자금액을 합계에 유지합니다.<br/>
            셀 클릭 후 입력 · Tab / Shift+Tab: 좌우 이동 · Enter / Shift+Enter: 아래 / 위 이동<br/>
            엑셀에서 복사한 여러 셀을 붙여넣을 수 있습니다. 날짜: YYYY-MM-DD · 단가·주식 수: 0 이상의 숫자. A~G열은 입력, 회색 컬럼은 자동 계산입니다.<br/>
            이 브라우저에 자동 저장됩니다. 다른 기기로 옮기거나 보관하려면 CSV를 내려받으세요. 최초 2개 행은 가상 거래 예시이며 실제 보유 내역이 아닙니다. 장기·중기·단기 탭별로 독립적으로 관리됩니다.
        </div>
    </section>

    <section class="ij-detail" id="ij-detailview">
        <button type="button" class="ij-btn" id="ij-back">← 투자 기록으로</button>
        <div class="ij-detailgrid">
            <div class="ij-card ij-wide">
                <h2 id="ij-detailtitle"></h2>
                <p id="ij-detailmeta"></p>
            </div>
            <div class="ij-card">
                <h2>섹터 시황 / 투자 근거</h2>
                <p>관찰한 변화와 투자 판단을 기록하세요.</p>
                <textarea id="ij-analysis" aria-label="섹터 시황 및 투자 근거" placeholder="예: 수요 변화, 수급 상황, 투자 가설"></textarea>
            </div>
            <div class="ij-card">
                <h2>관련 레포트 / 체크 포인트</h2>
                <p>참고 자료와 다음에 확인할 내용을 모아두세요.</p>
                <textarea id="ij-report" aria-label="관련 레포트 및 체크 포인트" placeholder="보고서 제목, URL, 확인할 날짜 등을 입력하세요."></textarea>
            </div>
        </div>
    </section>
    <div id="ij-message" role="status"></div>
</div>

<div class="lt" id="lt-app" hidden
     data-summary-url="<c:url value='/api/stock-accounts/summary'/>"
     data-snapshots-url="<c:url value='/api/stock-accounts/snapshots'/>"
     data-long-holdings-url="<c:url value='/api/long-investment'/>"
     data-long-stock-goal-url="<c:url value='/api/long-investment/goals/stock'/>"
     data-long-portfolio-goal-url="<c:url value='/api/long-investment/goals/portfolio'/>"
     data-accounts-url="<c:url value='/all-accounts'/>?div=REAL">
    <div class="lt-linked-toolbar lt-linked-only" hidden>
        <div>
            <strong>투자 기록 · 실제계좌 전체 기준</strong>
            <p id="lt-linked-status" role="status" aria-live="polite">계좌 정보를 불러오는 중입니다.</p>
        </div>
        <button type="button" class="lt-btn" id="lt-linked-refresh">새로고침</button>
    </div>
    <div class="lt-metrics">
        <article class="lt-card">
            <div class="lt-cardhead">
                <div class="lt-kicker"><span class="lt-ico">₩</span> <span id="lt-cash-label">보유 현금</span></div>
                <button type="button" class="lt-history-open lt-linked-only" data-lt-history="cash" aria-label="보유현금 이력" aria-haspopup="dialog" hidden>이력</button>
            </div>
            <label class="lt-figure">
                <input id="lt-cash" inputmode="numeric" aria-label="보유 현금"/>
                <span>원</span>
            </label>
            <p class="lt-note" id="lt-avoided-label">현금으로 피한 예상 손실</p>
            <p class="lt-gain" id="lt-avoided">+0원</p>
            <p class="lt-hint" id="lt-avoided-hint">하락장에서 현금은 줄지 않습니다. 피한 손실을 수익처럼 기록합니다.</p>
            <label class="lt-mini">가정 하락률
                <input id="lt-drawdown" inputmode="decimal" aria-label="가정 하락률"/>%
            </label>
        </article>
        <article class="lt-card">
            <div class="lt-cardhead">
                <div class="lt-kicker"><span class="lt-ico">▣</span> <span id="lt-principal-label">총 투자 원금</span></div>
                <button type="button" class="lt-history-open lt-linked-only" data-lt-history="plan" aria-label="총 투자원금 이력" aria-haspopup="dialog" hidden>이력</button>
            </div>
            <label class="lt-figure">
                <input id="lt-principal" inputmode="numeric" aria-label="실제 투자 총액"/>
                <span>원</span>
            </label>
            <div class="lt-split">
                <div>
                    <p class="lt-note">현재 평가금액</p>
                    <p class="lt-strong" id="lt-market">0원</p>
                </div>
                <div>
                    <p class="lt-note">평가손익</p>
                    <p class="lt-gain" id="lt-profit">0원</p>
                    <p class="lt-gain lt-rate" id="lt-return">0%</p>
                </div>
            </div>
        </article>
        <article class="lt-card lt-center">
            <div class="lt-cardhead">
                <div class="lt-kicker">현금 비중</div>
                <button type="button" class="lt-history-open lt-linked-only" data-lt-history="weight" aria-label="현금 비중 이력" aria-haspopup="dialog" hidden>이력</button>
            </div>
            <div class="lt-donut" id="lt-donut"><span id="lt-weight">0%</span></div>
            <ul class="lt-legend">
                <li><i class="lt-dot cash"></i> 보유 현금 <b id="lt-cash-legend"></b></li>
                <li><i class="lt-dot stock"></i> <span id="lt-stock-label">투자 금액</span> <b id="lt-stock-legend"></b></li>
            </ul>
            <p class="lt-hint lt-linked-only" id="lt-cash-note" hidden></p>
        </article>
        <article class="lt-card">
            <div class="lt-cardhead">
                <div class="lt-kicker"><span class="lt-ico">↗</span> <span id="lt-return-title">누적 수익률 (전체)</span></div>
                <button type="button" class="lt-history-open lt-linked-only" data-lt-history="return" aria-label="누적 수익률 이력" aria-haspopup="dialog" hidden>이력</button>
            </div>
            <p class="lt-hero" id="lt-return-hero">0%</p>
            <svg class="lt-spark" id="lt-spark" viewBox="0 0 220 64" aria-hidden="true"></svg>
            <p class="lt-hint lt-linked-only" id="lt-snapshot-empty" hidden></p>
            <p class="lt-snapshot-dates lt-linked-only" id="lt-snapshot-dates" hidden></p>
            <div class="lt-range">
                <span>최고 <b id="lt-high">—</b></span>
                <span>최저 <b id="lt-low">—</b></span>
            </div>
            <p class="lt-hint lt-linked-only" id="lt-snapshot-note" hidden></p>
        </article>
    </div>

    <div class="lt-history-dialog" id="lt-history-dialog" hidden>
        <section class="lt-history-panel" id="lt-history-panel" role="dialog" aria-modal="true"
                 aria-labelledby="lt-history-title" aria-describedby="lt-history-description" tabindex="-1">
            <div class="lt-history-heading">
                <div>
                    <h2 id="lt-history-title">이력</h2>
                    <p id="lt-history-description">실제계좌 전체 · 스냅샷 저장 시점 기준</p>
                </div>
                <button type="button" class="lt-btn" id="lt-history-close">닫기</button>
            </div>
            <div class="lt-history-statusbar">
                <p id="lt-history-status" role="status" aria-live="polite"></p>
                <button type="button" class="lt-btn" id="lt-history-retry" hidden>다시 시도</button>
            </div>
            <div class="lt-history-layout">
                <section class="lt-history-grid" aria-labelledby="lt-history-grid-title">
                    <div class="lt-history-sectionhead">
                        <h3 id="lt-history-grid-title">날짜별 이력</h3>
                        <span id="lt-history-count"></span>
                    </div>
                    <div class="lt-history-tablewrap" tabindex="0" aria-label="날짜별 이력 표 스크롤">
                        <table class="lt-history-table">
                            <thead><tr>
                                <th scope="col">저장일시 (한국시간)</th>
                                <th scope="col" id="lt-history-value-header">값</th>
                                <th scope="col" id="lt-history-profit-header" hidden>누적 손익금액 (원)</th>
                                <th scope="col" id="lt-history-change-header">직전 대비</th>
                            </tr></thead>
                            <tbody id="lt-history-body"></tbody>
                        </table>
                    </div>
                </section>
                <section class="lt-history-plot" aria-labelledby="lt-history-chart-title">
                    <div class="lt-history-sectionhead">
                        <h3 id="lt-history-chart-title">변화 추이</h3>
                        <div class="lt-history-chart-controls" id="lt-history-chart-controls" role="group" aria-label="차트 표시 항목" hidden>
                            <button type="button" id="lt-history-chart-rate" aria-pressed="true">수익률</button>
                            <button type="button" id="lt-history-chart-profit" aria-pressed="false">누적 손익금액</button>
                        </div>
                    </div>
                    <svg class="lt-history-chart" id="lt-history-chart" viewBox="0 0 640 340" role="img" aria-label="스냅샷 이력 차트"></svg>
                    <p class="lt-history-chart-empty" id="lt-history-chart-empty" hidden></p>
                    <p class="lt-history-point-readout" id="lt-history-point-readout" role="status" aria-live="polite"></p>
                    <p class="lt-history-chart-note" id="lt-history-chart-note"></p>
                </section>
            </div>
        </section>
    </div>

    <div class="lt-tabs" role="tablist">
        <button type="button" class="lt-tab" data-panel="hold" aria-selected="true">보유 종목</button>
        <button type="button" class="lt-tab" data-panel="trades">매수/매도 기록</button>
        <button type="button" class="lt-tab" data-panel="cash">현금 관리</button>
        <button type="button" class="lt-tab" data-panel="goal">목표 설정</button>
        <button type="button" class="lt-tab" data-panel="report">분석 리포트</button>
    </div>

    <section class="lt-panel" data-panel="hold">
        <div class="lt-panelhead">
            <div>
                <h2>보유 종목</h2>
                <p id="lt-holdings-lead">현재 보유 중인 종목의 수량, 평균단가, 수익률을 확인하고 장기 목표를 설정할 수 있습니다.</p>
            </div>
            <div class="lt-tools">
                <select id="lt-sector" aria-label="섹터 필터"></select>
                <button type="button" class="lt-btn" id="lt-focus-price">현재가 업데이트</button>
                <button type="button" class="lt-btn primary" id="lt-add-open">+ 종목 추가</button>
            </div>
        </div>
        <div class="lt-holdings-notice lt-linked-only" hidden>
            <p id="lt-holdings-status" role="status" aria-live="polite"></p>
            <button type="button" class="lt-btn" id="lt-holdings-retry" hidden>다시 불러오기</button>
        </div>
        <div class="lt-tablewrap">
            <table>
                <thead>
                <tr>
                    <th>#</th>
                    <th>종목명</th>
                    <th>현재가</th>
                    <th>보유 수량</th>
                    <th>평균단가</th>
                    <th>평가금액</th>
                    <th>평가손익</th>
                    <th>수익률</th>
                    <th>최대 보유 수량</th>
                    <th>목표 주식 수</th>
                    <th id="lt-years-col">장기 투자 연수</th>
                    <th>메모</th>
                    <th id="lt-action-col"></th>
                </tr>
                </thead>
                <tbody id="lt-holdings"></tbody>
            </table>
        </div>
    </section>

    <section class="lt-panel" data-panel="trades" hidden>
        <div class="lt-panelhead">
            <div>
                <h2>매수/매도 기록</h2>
                <p id="lt-trades-lead">많이 청산한 구간은 매도 이유와 다시 모아갈 계획을 함께 남깁니다.</p>
            </div>
        </div>
        <div id="lt-trades" class="lt-feed"></div>
    </section>

    <section class="lt-panel" data-panel="cash" hidden>
        <div class="lt-panelhead">
            <div>
                <h2>현금 관리</h2>
                <p>보유 현금과 실제 투자 총액을 적어두면, 하락장에서 현금이 지켜 준 금액을 수익처럼 볼 수 있습니다.</p>
            </div>
        </div>
        <div class="lt-cashgrid" id="lt-cash-copy"></div>
    </section>

    <section class="lt-panel" data-panel="goal" hidden>
        <div class="lt-panelhead">
            <div>
                <h2>목표 설정</h2>
                <p id="lt-goal-lead">목표 장기 투자 연수와 목표 장기 주식 수를 정하고, 모아가며 비교합니다.</p>
            </div>
        </div>
        <div class="lt-goalform">
            <label><span id="lt-years-label">목표 장기 투자 연수</span>
                <input id="lt-goal-years" inputmode="numeric" aria-label="목표 장기 투자 연수"/>
                <span id="lt-years-unit">년</span>
            </label>
            <label><span id="lt-shares-label">목표 장기 주식 수 (전체)</span>
                <input id="lt-goal-shares" inputmode="decimal" aria-label="목표 장기 주식 수"/>
                <span>주</span>
            </label>
        </div>
        <div class="lt-goal-actions lt-linked-only" hidden>
            <button type="button" class="lt-btn primary" id="lt-goal-save">목표 저장</button>
            <p id="lt-goal-status" role="status" aria-live="polite"></p>
        </div>
    </section>

    <section class="lt-panel" data-panel="report" hidden>
        <div class="lt-panelhead">
            <div>
                <h2>분석 리포트</h2>
                <p>현금 비중과 보유 수익률로, 하락장에서의 버팀 금액을 다시 읽어 봅니다.</p>
            </div>
        </div>
        <div class="lt-report" id="lt-report"></div>
    </section>

    <div class="lt-bottom">
        <article class="lt-card">
            <div class="lt-cardhead">
                <h3 id="lt-max-title">종목별 최대 보유 수량 기록</h3>
                <button type="button" id="lt-max-open" class="lt-history-open lt-linked-only"
                        aria-label="기록된 최대 보유 수량 전체보기" aria-haspopup="dialog" hidden>전체보기</button>
            </div>
            <p class="lt-hint" id="lt-max-hint">각 종목의 역사적 최대 보유 수량과 시점을 기록합니다.</p>
            <div id="lt-max"></div>
        </article>
        <article class="lt-card">
            <h3 id="lt-sells-title">주요 매도 이력</h3>
            <p class="lt-hint" id="lt-sells-hint">큰 비중의 매도(부분/전량) 내역을 기록합니다.</p>
            <div id="lt-sells"></div>
        </article>
        <article class="lt-card">
            <h3>투자 목표</h3>
            <p class="lt-hint" id="lt-goal-hint">장기적인 투자 목표를 설정하고 진행 상황을 확인합니다.</p>
            <div class="lt-goalstat">
                <div><span id="lt-years-caption">목표 장기 투자 연수</span><b id="lt-years-view">10</b><small id="lt-years-unit-view">년</small></div>
                <div><span id="lt-shares-caption">목표 장기 주식 수 (전체)</span><b id="lt-shares-view">500</b><small>주</small></div>
            </div>
            <div class="lt-bar"><i id="lt-bar"></i></div>
            <p class="lt-hint" id="lt-progress">현재 0주 / 0주</p>
        </article>
    </div>
    <dialog id="lt-max-dialog" class="lt-max-dialog" aria-labelledby="lt-max-dialog-title"
            aria-describedby="lt-max-description">
        <div class="lt-history-heading">
            <div>
                <h2 id="lt-max-dialog-title">기록된 최대 보유 수량 · 전체보기</h2>
                <p id="lt-max-description">장기 보유 내역과 저장된 스냅샷 기준입니다. 평가금액은 입력한 행별 환율로 원화 환산한 금액이며, 높은 순으로 표시합니다.</p>
            </div>
            <button type="button" class="lt-btn" id="lt-max-close" autofocus>닫기</button>
        </div>
        <p class="lt-max-status" id="lt-max-status" role="status" aria-live="polite"></p>
        <div class="lt-max-tablewrap" id="lt-max-scroll" tabindex="0" aria-label="전체 종목 최대 보유 수량 표 스크롤">
            <table class="lt-max-table">
                <thead><tr>
                    <th scope="col">#</th>
                    <th scope="col">종목명</th>
                    <th scope="col">평가금액 (원화 환산)</th>
                    <th scope="col">현재 보유 수량</th>
                    <th scope="col">기록된 최대 수량</th>
                    <th scope="col">최대 수량 기준</th>
                </tr></thead>
                <tbody id="lt-max-body"></tbody>
            </table>
        </div>
    </dialog>
</div>

<div class="lt-dialog" id="lt-add" hidden>
    <form class="lt-dialogbox" id="lt-add-form">
        <h3>종목 추가</h3>
        <label>종목명<input name="name" required placeholder="예: 삼성전자"/></label>
        <label>티커<input name="ticker" required placeholder="예: 005930"/></label>
        <label>시장<input name="market" placeholder="예: 한국"/></label>
        <label>섹터<input name="sector" placeholder="예: 반도체"/></label>
        <label>통화
            <select name="currency"><option value="KRW">KRW</option><option value="USD">USD</option></select>
        </label>
        <label>현재가<input name="price" inputmode="decimal" required/></label>
        <label>평균단가<input name="avg" inputmode="decimal" required/></label>
        <label>보유 수량<input name="qty" inputmode="numeric" required/></label>
        <label>목표 주식 수<input name="targetQty" inputmode="numeric"/></label>
        <label><span id="lt-add-years-label">장기 투자 연수</span><input name="years" inputmode="numeric"/></label>
        <div class="lt-dialogactions">
            <button type="button" class="lt-btn" id="lt-add-cancel">취소</button>
            <button type="submit" class="lt-btn primary">추가</button>
        </div>
    </form>
</div>

<div class="lt-dialog" id="lt-sell" hidden>
    <form class="lt-dialogbox" id="lt-sell-form">
        <h3 id="lt-sell-title">매도 기록</h3>
        <label>매도 수량<input name="qty" inputmode="numeric" required/></label>
        <label>매도 이유<textarea name="reason" required placeholder="왜 팔았는지"></textarea></label>
        <label>다시 모아갈 계획<textarea name="plan" required placeholder="언제, 어떤 조건으로 다시 모을지"></textarea></label>
        <div class="lt-dialogactions">
            <button type="button" class="lt-btn" id="lt-sell-cancel">취소</button>
            <button type="submit" class="lt-btn primary">기록</button>
        </div>
    </form>
</div>

<%@ include file="/WEB-INF/views/layout/footer.jsp" %>
